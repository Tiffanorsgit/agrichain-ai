"""Agrichain AI web portal: FastAPI backend + static single-page frontend."""
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import ai as AI
from app import services as S

ROOT = Path(__file__).resolve().parent.parent
# AGRICHAIN_DB lets read-only hosts (e.g. Vercel) keep the database in a writable folder such as /tmp
DB_PATH = Path(os.environ.get("AGRICHAIN_DB") or ROOT / "data" / "agrichain.db")
ROLES = ("farmer", "buyer", "seller")
STAGES = {  # stage: roles allowed to log it
    "Farm": ("farmer",), "Collection centre": ("farmer", "buyer"), "Wholesaler": ("buyer",),
    "In transit": ("buyer", "seller"), "Retailer": ("seller",), "Sold to consumer": ("seller",),
}

app = FastAPI(title="Agrichain AI")


@contextmanager
def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, role TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY AUTOINCREMENT, farmer_id TEXT, crop TEXT, qty REAL,
  min_price REAL, market TEXT, suggested REAL, grade TEXT, status TEXT DEFAULT 'open', created TEXT);
CREATE TABLE IF NOT EXISTS bids(id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER, bidder_id TEXT, price REAL,
  status TEXT DEFAULT 'pending', created TEXT);
CREATE TABLE IF NOT EXISTS batches(code TEXT PRIMARY KEY, listing_id INTEGER, farmer_id TEXT, buyer_id TEXT, crop TEXT,
  qty REAL, price REAL, grade TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, batch_code TEXT, seq INTEGER, stage TEXT,
  location TEXT, actor_id TEXT, temp REAL, humidity REAL, note TEXT, ts TEXT, prev_hash TEXT, hash TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, crop TEXT, market TEXT,
  target REAL, direction TEXT, fired INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, msg TEXT, ts TEXT,
  seen INTEGER DEFAULT 0);
"""


def notify(con, user_id, msg):
    con.execute("INSERT INTO notifications(user_id,msg,ts) VALUES(?,?,?)", (user_id, msg, now()))


def _num(v):
    """One canonical form for readings before hashing: SQLite returns 24 as 24.0, so whole numbers hash as ints."""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _payload(prev, code, seq, stage, location, actor, temp, humidity, note, ts):
    return json.dumps([prev, code, seq, stage, location, actor, _num(temp), _num(humidity), note, ts])


def add_event(con, code, stage, location, actor, temp=None, humidity=None, note=""):
    last = con.execute("SELECT seq, hash FROM events WHERE batch_code=? ORDER BY seq DESC LIMIT 1", (code,)).fetchone()
    seq, prev = (last["seq"] + 1, last["hash"]) if last else (1, "0" * 64)
    ts = now()
    payload = _payload(prev, code, seq, stage, location, actor, temp, humidity, note, ts)
    h = hashlib.sha256(payload.encode()).hexdigest()
    con.execute("INSERT INTO events(batch_code,seq,stage,location,actor_id,temp,humidity,note,ts,prev_hash,hash)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?)", (code, seq, stage, location, actor, temp, humidity, note, ts, prev, h))
    return h


def verify_chain(events):
    prev = "0" * 64
    for e in events:
        payload = _payload(prev, e["batch_code"], e["seq"], e["stage"], e["location"], e["actor_id"],
                           e["temp"], e["humidity"], e["note"], e["ts"])
        ok = e["prev_hash"] == prev and hashlib.sha256(payload.encode()).hexdigest() == e["hash"]
        e["valid"] = ok
        if not ok:
            return False
        prev = e["hash"]
    return True


def create_batch(con, listing, bid):
    code = f"{listing['crop'][:3].upper()}-{listing['id']:04d}"
    con.execute("INSERT INTO batches VALUES(?,?,?,?,?,?,?,?,?)", (code, listing["id"], listing["farmer_id"],
                bid["bidder_id"], listing["crop"], listing["qty"], bid["price"], listing["grade"], now()))
    add_event(con, code, "Farm", listing["market"], listing["farmer_id"], note=f"Harvested, grade {listing['grade'] or '-'}")
    return code


def seed():
    with db() as con:
        con.executescript(SCHEMA)
        if con.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            return
        for uid, role in (("farmer1", "farmer"), ("buyer1", "buyer"), ("seller1", "seller")):
            con.execute("INSERT INTO users VALUES(?,?,?)", (uid, role, now()))
        f = S.forecast("Tomato", "Salem", 3)
        for crop, mkt, qty, grade in (("Tomato", "Salem", 40, "A"), ("Onion", "Erode", 80, "B"), ("Banana", "Trichy", 25, "A")):
            cur = S.forecast(crop, mkt, 3)["current"]
            con.execute("INSERT INTO listings(farmer_id,crop,qty,min_price,market,suggested,grade,created) VALUES(?,?,?,?,?,?,?,?)",
                        ("farmer1", crop, qty, round(cur * 0.95), mkt, cur, grade, now()))
        con.execute("INSERT INTO bids(listing_id,bidder_id,price,created) VALUES(1,'buyer1',?,?)", (round(f["current"]), now()))
        # a completed sample batch to demo traceability
        con.execute("INSERT INTO listings(farmer_id,crop,qty,min_price,market,suggested,grade,status,created) VALUES(?,?,?,?,?,?,?,?,?)",
                    ("farmer1", "Tomato", 30, 1700, "Salem", 1800, "A", "sold", now()))
        lid = con.execute("SELECT MAX(id) FROM listings").fetchone()[0]
        listing = dict(con.execute("SELECT * FROM listings WHERE id=?", (lid,)).fetchone())
        con.execute("INSERT INTO bids(listing_id,bidder_id,price,status,created) VALUES(?,?,?,?,?)", (lid, "buyer1", 1850, "accepted", now()))
        code = create_batch(con, listing, {"bidder_id": "buyer1", "price": 1850})
        add_event(con, code, "Collection centre", "Salem", "buyer1", 24, 85, "Weighed 30 qtl")
        add_event(con, code, "In transit", "NH44 to Chennai", "buyer1", 33, 60, "Reefer truck TN-30-AB-1234")
        notify(con, "farmer1", "Welcome to Agrichain AI. buyer1 placed a bid on your tomato listing.")


seed()


# ---------------- auth (ID only, no password, by design for the prototype) ----------------
def user(x_user_id: str | None):
    if not x_user_id:
        raise HTTPException(401, "Log in first")
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE id=?", (x_user_id,)).fetchone()
    if not u:
        raise HTTPException(401, "Unknown user, log in again")
    return dict(u)


def need(u, *roles):
    if u["role"] not in roles:
        raise HTTPException(403, f"Only {' / '.join(roles)} accounts can do this")


class Login(BaseModel):
    user_id: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_.-]+$")
    role: str


@app.post("/api/login")
def login(body: Login):
    if body.role not in ROLES:
        raise HTTPException(400, "Pick farmer, buyer or seller")
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE id=?", (body.user_id,)).fetchone()
        if u and u["role"] != body.role:
            raise HTTPException(409, f"ID '{body.user_id}' is already registered as a {u['role']}. Pick that role or another ID.")
        if not u:
            con.execute("INSERT INTO users VALUES(?,?,?)", (body.user_id, body.role, now()))
    return {"id": body.user_id, "role": body.role, "new": u is None}


# ---------------- insights ----------------
@app.exception_handler(ValueError)
async def value_error(_, exc):
    return JSONResponse({"detail": str(exc)}, 400)


@app.get("/api/meta")
def meta():
    return {"crops": S.CROPS, "markets": S.MARKET_NAMES, "today": str(S.TODAY.date()), "stages": STAGES}


@app.get("/api/forecast")
def forecast(crop: str, market: str, days: int = 14):
    return S.forecast(crop, market, max(1, min(days, 30)))


@app.get("/api/best-mandis")
def best(crop: str, origin: str, qty: float = 10):
    return S.best_mandis(crop, origin, qty)


@app.get("/api/history")
def history(crop: str, market: str, days: int = 120):
    S.check(crop, market)
    s = S.SERIES[(crop, market)].tail(max(30, min(days, 400)))
    return {"dates": s["Arrival_Date"].dt.strftime("%Y-%m-%d").tolist(), "prices": s["Modal_Price"].tolist(),
            "min": s["Min_Price"].tolist(), "max": s["Max_Price"].tolist(),
            "arrivals": s["Arrivals_Tonnes"].fillna(0).tolist()}


@app.get("/api/demand")
def demand(crop: str):
    return S.demand_outlook(crop)


@app.get("/api/metrics")
def metrics():
    return S.METRICS


@app.get("/api/prices/today")
def today_prices():
    out = []
    for crop in S.CROPS:
        for m in S.MARKET_NAMES:
            s = S.SERIES[(crop, m)]["Modal_Price"].values
            out.append({"crop": crop, "market": m, "price": float(s[-1]), "change_pct": round((s[-1] / s[-8] - 1) * 100, 1)})
    return out


class Spoil(BaseModel):
    crop: str
    temp: float = Field(ge=-5, le=55)
    humidity: float = Field(ge=0, le=100)
    hours: float = Field(ge=0, le=2000)


@app.post("/api/spoilage")
def spoil(body: Spoil):
    return S.spoilage(body.crop, body.temp, body.humidity, body.hours)


@app.post("/api/quality")
async def quality(crop: str = Form(...), image: UploadFile = File(...)):
    data = await image.read()
    if len(data) > 8_000_000:
        raise HTTPException(413, "Image too large (max 8 MB)")
    try:
        return S.grade_image(data, crop)
    except ValueError:
        raise
    except Exception:
        raise HTTPException(400, "Couldn't read that image. Upload a JPG or PNG.")


class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    market: str = "Salem"
    history: list[dict] = []


def account_summary(con, uid: str, role: str) -> str:
    """The signed-in user's own records (never anyone else's), so the assistant can answer 'what was my last sale?'."""
    rs = lambda r: f"₹{r:,.0f}"
    out = [f"Account: {uid} ({role})."]
    if role == "farmer":
        sales = rows(con.execute("SELECT * FROM batches WHERE farmer_id=? ORDER BY created DESC", (uid,)))
        if sales:
            total = sum(b["qty"] * b["price"] for b in sales)
            out.append(f"Sales: {len(sales)} completed, {sum(b['qty'] for b in sales):g} qtl, {rs(total)} in total.")
            out += [f"- Sale {b['code']} on {b['created'][:10]}: {b['qty']:g} qtl {b['crop']} grade {b['grade']} to {b['buyer_id']} "
                    f"at {rs(b['price'])}/qtl = {rs(b['qty'] * b['price'])}" for b in sales[:8]]
        else:
            out.append("Sales: none yet.")
        lst = rows(con.execute("""SELECT l.*, COUNT(b.id) AS nbids, MAX(b.price) AS top FROM listings l
            LEFT JOIN bids b ON b.listing_id=l.id AND b.status='pending' WHERE l.farmer_id=? AND l.status='open'
            GROUP BY l.id ORDER BY l.created DESC""", (uid,)))
        out.append(f"Open listings: {len(lst)}." if lst else "Open listings: none.")
        out += [f"- Listing #{l['id']} {l['qty']:g} qtl {l['crop']} at {l['market']}, min {rs(l['min_price'])}/qtl, "
                f"{l['nbids']} pending bid(s)" + (f", best bid {rs(l['top'])}/qtl" if l["top"] else "") for l in lst[:8]]
    else:
        buys = rows(con.execute("SELECT * FROM batches WHERE buyer_id=? ORDER BY created DESC", (uid,)))
        if buys:
            out.append(f"Purchases: {len(buys)}, {rs(sum(b['qty'] * b['price'] for b in buys))} in total.")
            out += [f"- Purchase {b['code']} on {b['created'][:10]}: {b['qty']:g} qtl {b['crop']} grade {b['grade']} from "
                    f"{b['farmer_id']} at {rs(b['price'])}/qtl = {rs(b['qty'] * b['price'])}" for b in buys[:8]]
        else:
            out.append("Purchases: none yet.")
        bids = rows(con.execute("""SELECT b.*, l.crop, l.qty, l.market FROM bids b JOIN listings l ON l.id=b.listing_id
            WHERE b.bidder_id=? ORDER BY b.created DESC LIMIT 8""", (uid,)))
        out += [f"- Bid #{b['id']} {rs(b['price'])}/qtl on {b['qty']:g} qtl {b['crop']} at {b['market']}: {b['status']}" for b in bids]
    for b in rows(con.execute("SELECT code FROM batches WHERE farmer_id=? OR buyer_id=? ORDER BY created DESC LIMIT 5", (uid, uid))):
        e = con.execute("SELECT stage, location, ts FROM events WHERE batch_code=? ORDER BY seq DESC LIMIT 1", (b["code"],)).fetchone()
        if e:
            out.append(f"Batch {b['code']} latest stage: {e['stage']} at {e['location']} ({e['ts'][:16]}).")
    al = rows(con.execute("SELECT * FROM alerts WHERE user_id=? ORDER BY created DESC LIMIT 5", (uid,)))
    out += [f"Price alert: {a['crop']} at {a['market']} {a['direction']} {rs(a['target'])}" + (" (triggered)" if a["fired"] else "")
            for a in al]
    nt = rows(con.execute("SELECT msg, ts FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 5", (uid,)))
    out += [f"Notification {n['ts'][:16]}: {n['msg']}" for n in nt]
    return "\n".join(out)


@app.post("/api/chat")
def chat(body: Chat, x_user_id: str | None = Header(None)):
    role, account = "guest", ""
    if x_user_id:
        with db() as con:
            u = con.execute("SELECT role FROM users WHERE id=?", (x_user_id,)).fetchone()
            if u:
                role, account = u["role"], account_summary(con, x_user_id, u["role"])
    market = body.market if body.market in S.MARKET_CODES else S.MARKET_NAMES[0]
    return AI.chat(body.message, market, role, body.history, account)


@app.get("/api/ai-status")
def ai_status():
    return {"enabled": AI.enabled(), "models": AI.active_models() or AI.models()}


# ---------------- marketplace ----------------
class NewListing(BaseModel):
    crop: str
    qty: float = Field(gt=0, le=10000)
    min_price: float = Field(gt=0)
    market: str
    grade: str = ""


@app.post("/api/listings")
def create_listing(body: NewListing, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    need(u, "farmer")
    f = S.forecast(body.crop, body.market, 7)
    suggested = round(max(f["forecast"]["prices"][:3]))
    with db() as con:
        cur = con.execute("INSERT INTO listings(farmer_id,crop,qty,min_price,market,suggested,grade,created) VALUES(?,?,?,?,?,?,?,?)",
                          (u["id"], body.crop, body.qty, body.min_price, body.market, suggested, body.grade, now()))
        return {"id": cur.lastrowid, "suggested": suggested}


@app.get("/api/listings")
def list_listings(mine: bool = False, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    q = ("SELECT l.*, (SELECT MAX(price) FROM bids b WHERE b.listing_id=l.id) AS top_bid,"
         " (SELECT COUNT(*) FROM bids b WHERE b.listing_id=l.id) AS bid_count FROM listings l")
    with db() as con:
        if mine:
            res = rows(con.execute(q + " WHERE farmer_id=? ORDER BY id DESC", (u["id"],)))
            for r in res:
                r["bids"] = rows(con.execute("SELECT * FROM bids WHERE listing_id=? ORDER BY price DESC", (r["id"],)))
            return res
        res = rows(con.execute(q + " WHERE status='open' ORDER BY id DESC"))
        for r in res:
            mb = con.execute("SELECT price,status FROM bids WHERE listing_id=? AND bidder_id=? ORDER BY id DESC LIMIT 1",
                             (r["id"], u["id"])).fetchone()
            r["my_bid"] = dict(mb) if mb else None
        return res


class NewBid(BaseModel):
    price: float = Field(gt=0)


@app.post("/api/listings/{lid}/bids")
def bid(lid: int, body: NewBid, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    need(u, "buyer", "seller")
    with db() as con:
        l = con.execute("SELECT * FROM listings WHERE id=?", (lid,)).fetchone()
        if not l or l["status"] != "open":
            raise HTTPException(404, "Listing isn't open")
        if body.price < l["min_price"]:
            raise HTTPException(400, f"Bid must be at least the farmer's minimum ₹{l['min_price']:.0f}/qtl")
        con.execute("INSERT INTO bids(listing_id,bidder_id,price,created) VALUES(?,?,?,?)", (lid, u["id"], body.price, now()))
        notify(con, l["farmer_id"], f"{u['id']} bid ₹{body.price:.0f}/qtl on your {l['crop']} ({l['qty']:.0f} qtl)")
    return {"ok": True}


@app.post("/api/bids/{bid_id}/accept")
def accept(bid_id: int, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    need(u, "farmer")
    with db() as con:
        b = con.execute("SELECT * FROM bids WHERE id=?", (bid_id,)).fetchone()
        l = b and con.execute("SELECT * FROM listings WHERE id=?", (b["listing_id"],)).fetchone()
        if not b or l["farmer_id"] != u["id"] or l["status"] != "open":
            raise HTTPException(404, "Bid not found")
        con.execute("UPDATE bids SET status=CASE WHEN id=? THEN 'accepted' ELSE 'rejected' END WHERE listing_id=?", (bid_id, l["id"]))
        con.execute("UPDATE listings SET status='sold' WHERE id=?", (l["id"],))
        code = create_batch(con, dict(l), dict(b))
        notify(con, b["bidder_id"], f"Your bid on {l['crop']} was accepted. Batch {code} created.")
    return {"batch": code}


# ---------------- traceability ----------------
@app.get("/api/batches")
def my_batches(x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    with db() as con:
        if u["role"] == "seller":
            q = ("SELECT * FROM batches WHERE buyer_id=? OR code IN (SELECT batch_code FROM events WHERE actor_id=?) ORDER BY created DESC")
            res = rows(con.execute(q, (u["id"], u["id"])))
        else:
            res = rows(con.execute("SELECT * FROM batches WHERE farmer_id=? OR buyer_id=? ORDER BY created DESC", (u["id"], u["id"])))
        for r in res:
            last = con.execute("SELECT stage FROM events WHERE batch_code=? ORDER BY seq DESC LIMIT 1", (r["code"],)).fetchone()
            r["stage"] = last["stage"] if last else "-"
    return res


@app.get("/api/trace/{code}")
def trace(code: str):
    with db() as con:
        b = con.execute("SELECT * FROM batches WHERE code=?", (code.upper(),)).fetchone()
        if not b:
            raise HTTPException(404, "No batch with that code")
        ev = rows(con.execute("SELECT * FROM events WHERE batch_code=? ORDER BY seq", (b["code"],)))
    ok = verify_chain(ev)
    hours = 0
    if ev:
        hours = (datetime.now() - datetime.strptime(ev[0]["ts"], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
    reading = next((e for e in reversed(ev) if e["temp"] is not None), None)
    risk = S.spoilage(b["crop"], reading["temp"], reading["humidity"] or 70, hours) if reading else None
    return {"batch": dict(b), "events": ev, "chain_valid": ok, "hours_since_harvest": round(hours, 1), "spoilage": risk}


class NewEvent(BaseModel):
    stage: str
    location: str = Field(min_length=1, max_length=80)
    temp: float | None = Field(None, ge=-5, le=55)
    humidity: float | None = Field(None, ge=0, le=100)
    note: str = Field("", max_length=200)


@app.post("/api/trace/{code}/events")
def log_event(code: str, body: NewEvent, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    if body.stage not in STAGES:
        raise HTTPException(400, "Unknown stage")
    need(u, *STAGES[body.stage])
    with db() as con:
        b = con.execute("SELECT * FROM batches WHERE code=?", (code.upper(),)).fetchone()
        if not b:
            raise HTTPException(404, "No batch with that code")
        if u["role"] != "seller" and u["id"] not in (b["farmer_id"], b["buyer_id"]):
            raise HTTPException(403, "You're not part of this batch")
        h = add_event(con, b["code"], body.stage, body.location, u["id"], body.temp, body.humidity, body.note)
        if body.temp is not None:
            first = con.execute("SELECT ts FROM events WHERE batch_code=? ORDER BY seq LIMIT 1", (b["code"],)).fetchone()
            hrs = (datetime.now() - datetime.strptime(first["ts"], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
            r = S.spoilage(b["crop"], body.temp, body.humidity or 70, hrs)
            if r["level"] != "Low":
                for uid in {b["farmer_id"], b["buyer_id"], u["id"]}:
                    notify(con, uid, f"Spoilage risk {r['level']} ({r['risk']}%) for batch {b['code']} at {body.temp}°C. {r['tip']}")
    return {"hash": h}


# ---------------- price alerts + notifications ----------------
class NewAlert(BaseModel):
    crop: str
    market: str
    target: float = Field(gt=0)
    direction: str = Field(pattern="^(above|below)$")


@app.post("/api/alerts")
def create_alert(body: NewAlert, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    S.check(body.crop, body.market)
    with db() as con:
        con.execute("INSERT INTO alerts(user_id,crop,market,target,direction,created) VALUES(?,?,?,?,?,?)",
                    (u["id"], body.crop, body.market, body.target, body.direction, now()))
    return {"ok": True}


@app.delete("/api/alerts/{aid}")
def delete_alert(aid: int, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    with db() as con:
        con.execute("DELETE FROM alerts WHERE id=? AND user_id=?", (aid, u["id"]))
    return {"ok": True}


@app.get("/api/alerts")
def get_alerts(x_user_id: str | None = Header(None)):
    """Checks each alert against today's price and the 7-day forecast; fires a notification once."""
    u = user(x_user_id)
    with db() as con:
        res = rows(con.execute("SELECT * FROM alerts WHERE user_id=? ORDER BY id DESC", (u["id"],)))
        for a in res:
            f = S.forecast(a["crop"], a["market"], 7)
            prices = [f["current"]] + f["forecast"]["prices"]
            hit = next((i for i, p in enumerate(prices) if (p >= a["target"] if a["direction"] == "above" else p <= a["target"])), None)
            a["current"], a["hit_day"] = f["current"], hit
            a["status"] = "Triggered now" if hit == 0 else f"Expected in {hit} day(s)" if hit else "Waiting"
            if hit is not None and not a["fired"]:
                when = "now" if hit == 0 else f"in about {hit} day(s)"
                notify(con, u["id"], f"Price alert: {a['crop']} at {a['market']} {a['direction']} ₹{a['target']:.0f} {when}")
                con.execute("UPDATE alerts SET fired=1 WHERE id=?", (a["id"],))
    return res


@app.get("/api/notifications")
def notifications(peek: bool = False, x_user_id: str | None = Header(None)):
    u = user(x_user_id)
    with db() as con:
        res = rows(con.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 30", (u["id"],)))
        if not peek:
            con.execute("UPDATE notifications SET seen=1 WHERE user_id=?", (u["id"],))
    return res


app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="static")
