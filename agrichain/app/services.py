"""ML + domain services: forecasting, advice, mandi ranking, demand, spoilage, quality, chatbot."""
import io
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from PIL import Image

from data_gen import MARKETS, REAL
from ml_core import forecast_many, seasonal_ratios, shelf_life_hours, spoilage_features

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"

META = json.loads((MODELS / "meta.json").read_text())
CROP_CODES, MARKET_CODES = META["crops"], META["markets"]
METRICS = json.loads((MODELS / "metrics.json").read_text())
PRICE_MODEL = joblib.load(MODELS / "price_model.joblib")
SPOIL_MODEL = joblib.load(MODELS / "spoilage_model.joblib")

DF = pd.read_csv(ROOT / "data" / "mandi_prices.csv", parse_dates=["Arrival_Date"])
SERIES = {k: g.sort_values("Arrival_Date").reset_index(drop=True) for k, g in DF.groupby(["Commodity", "Market"])}
LAST_DATE = DF["Arrival_Date"].max()
TODAY = LAST_DATE + pd.Timedelta(days=1)  # forecasts start the day after the last data point
CROPS, MARKET_NAMES = sorted(CROP_CODES), sorted(MARKET_CODES)
S_LAST_IS_MONTH_END = bool(LAST_DATE.is_month_end)

HOLD_LOSS = {"Tomato": 0.02, "Brinjal": 0.018, "Banana": 0.015, "Onion": 0.002, "Potato": 0.002}  # per day
TRANSPORT_PER_QTL_KM, LOADING_PER_QTL = 0.45, 30


def check(crop: str, market: str | None = None):
    if crop not in CROP_CODES:
        raise ValueError(f"Unknown crop {crop}")
    if market is not None and market not in MARKET_CODES:
        raise ValueError(f"Unknown market {market}")


@lru_cache(maxsize=256)
def _forecast(crop: str, market: str, days: int) -> tuple:
    hist = SERIES[(crop, market)]["Modal_Price"].values[-60:]
    pred = forecast_many(PRICE_MODEL, [hist], [TODAY], days, [CROP_CODES[crop]], [MARKET_CODES[market]])[0]
    return tuple(np.round(pred, 0))


def forecast(crop: str, market: str, days: int = 14) -> dict:
    check(crop, market)
    s = SERIES[(crop, market)].tail(60)
    pred = list(_forecast(crop, market, days))
    dates = [(TODAY + pd.Timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]
    current = float(s["Modal_Price"].iloc[-1])
    rmse = METRICS["price"]["results"][METRICS["price"]["best"]]["7-day"]["RMSE"]
    return {
        "crop": crop, "market": market, "current": current,
        "history": {"dates": s["Arrival_Date"].dt.strftime("%Y-%m-%d").tolist(), "prices": s["Modal_Price"].tolist()},
        "forecast": {"dates": dates, "prices": pred,
                     "lower": [round(p - rmse * math.sqrt((i + 1) / 7)) for i, p in enumerate(pred)],
                     "upper": [round(p + rmse * math.sqrt((i + 1) / 7)) for i, p in enumerate(pred)]},
        "advice": advice(crop, current, pred),
        "model": METRICS["price"]["best"],
    }


def advice(crop: str, current: float, pred: list) -> dict:
    loss = HOLD_LOSS.get(crop, 0.01)
    net = [current] + [p * (1 - loss * (i + 1)) for i, p in enumerate(pred)]
    best = int(np.argmax(net))
    gain = (net[best] - current) / current * 100
    if best == 0 or gain < 1:
        return {"action": "Sell now", "days": 0, "gain_pct": 0.0,
                "reason": "Prices are not expected to rise enough to cover storage losses."}
    return {"action": f"Hold {best} day{'s' if best > 1 else ''}", "days": best, "gain_pct": round(gain, 1),
            "reason": f"Expected ₹{round(pred[best - 1])}/qtl on day {best}, about {gain:.1f}% more after storage losses."}


def distance_km(a: str, b: str) -> float:
    (_, la1, lo1, _), (_, la2, lo2, _) = MARKETS[a], MARKETS[b]
    p1, p2, dl = math.radians(la1), math.radians(la2), math.radians(lo2 - lo1)
    d = 6371 * math.acos(min(1, math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)))
    return round(d * 1.25, 0)  # road factor


def best_mandis(crop: str, origin: str, qty_qtl: float = 10) -> list:
    check(crop, origin)
    out = []
    for m in MARKET_NAMES:
        km = 0 if m == origin else distance_km(origin, m)
        travel_days = min(int(km // 350) + 1, 3)
        price = _forecast(crop, m, 3)[travel_days - 1]
        cost = 0 if km == 0 else LOADING_PER_QTL + TRANSPORT_PER_QTL_KM * km
        out.append({"market": m, "distance_km": km, "expected_price": price, "transport_per_qtl": round(cost),
                    "net_per_qtl": round(price - cost), "net_total": round((price - cost) * qty_qtl),
                    "eta_hours": round(km / 40, 1), "lat": MARKETS[m][1], "lon": MARKETS[m][2]})
    return sorted(out, key=lambda r: -r["net_per_qtl"])


def demand_outlook(crop: str) -> dict:
    """3-month seasonal price outlook per mandi, from how prices moved in the same months of past years."""
    check(crop)
    rows = []
    for m in MARKET_NAMES:
        g = SERIES[(crop, m)]
        s = g.set_index("Arrival_Date")["Modal_Price"]
        cur = float(s[s.index > LAST_DATE - pd.Timedelta(days=30)].mean())
        ratios = seasonal_ratios(s, TODAY)
        months = [str((TODAY + pd.DateOffset(months=k)).to_period("M")) for k in range(1, 4)]
        prices = [round(cur * r) for r in ratios]
        rows.append({"market": m, "months": months, "prices": prices, "current": round(cur),
                     "vs_now_pct": round((np.mean(ratios) - 1) * 100, 1)})
    change = float(np.mean([r["vs_now_pct"] for r in rows]))
    if change > 5:
        signal = "In past years prices rose over the next 3 months"
    elif change < -5:
        signal = "In past years prices fell over the next 3 months"
    else:
        signal = "In past years prices stayed fairly steady over the next 3 months"
    return {"crop": crop, "markets": rows, "change_pct": round(change, 1), "signal": signal,
            "basis": "Reference only: how prices moved in the same months of past years (real Agmarknet data). "
                     "With about two years of history this pattern has not beaten a no-change estimate, "
                     "so use the 14-day forecast for selling decisions." if REAL.exists() else
                     "Reference only: how prices moved in the same months of past years."}


def spoilage(crop: str, temp: float, humidity: float, hours: float) -> dict:
    check(crop)
    p = float(SPOIL_MODEL.predict_proba([spoilage_features(CROP_CODES[crop], temp, humidity, hours)])[0, 1])
    life = shelf_life_hours(crop, temp, humidity)
    level = "High" if p > 0.6 else "Medium" if p > 0.3 else "Low"
    tip = {"High": "Sell at the nearest mandi or move to cold storage now.",
           "Medium": "Reduce temperature and prioritise this batch.",
           "Low": "Conditions are fine."}[level]
    return {"risk": round(p * 100, 1), "level": level, "shelf_life_hours": round(life),
            "remaining_hours": max(0, round(life - hours)), "tip": tip}


# ---------- image quality grading (colour + defect analysis) ----------
TARGET_HUE = {"Tomato": [(0, 20), (340, 360)], "Banana": [(40, 70)], "Brinjal": [(250, 330)],
              "Onion": [(300, 360), (0, 30)], "Potato": [(20, 50)]}


def grade_image(data: bytes, crop: str) -> dict:
    check(crop)
    img = Image.open(io.BytesIO(data)).convert("RGB").resize((160, 160))
    hsv = np.asarray(img.convert("HSV"), dtype=float)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    obj = (s > 0.2) & (v > 0.15)
    if obj.mean() < 0.05:
        return {"grade": "Unknown", "score": 0, "detail": "Couldn't find the produce in this photo. Try a closer, well-lit picture."}
    hh, ss, vv = h[obj], s[obj], v[obj]
    colour_ok = np.zeros_like(hh, dtype=bool)
    for lo, hi in TARGET_HUE[crop]:
        colour_ok |= (hh >= lo) & (hh <= hi)
    colour = colour_ok.mean()
    defects = ((vv < 0.3) | ((hh > 15) & (hh < 45) & (vv < 0.45) & (crop != "Potato"))).mean()
    uniform = 1 - min(np.std(vv) / 0.3, 1)
    score = round(100 * (0.5 * colour + 0.3 * (1 - min(defects * 4, 1)) + 0.2 * uniform))
    grade = "A" if score >= 70 else "B" if score >= 50 else "C"
    return {"grade": grade, "score": score, "colour_match": round(colour * 100), "defect_pct": round(defects * 100, 1),
            "detail": {"A": "Premium: uniform colour, minimal blemishes.", "B": "Standard: some colour variation or blemishes.",
                       "C": "Low: significant defects or off-colour. Sell quickly or for processing."}[grade]}


# ---------- multilingual chatbot (English / Tamil / Hindi) ----------
CROP_WORDS = {
    "Tomato": ["tomato", "thakkali", "தக்காளி", "टमाटर", "tamatar"],
    "Onion": ["onion", "vengayam", "வெங்காயம்", "प्याज", "pyaz", "pyaaz"],
    "Potato": ["potato", "urulai", "உருளை", "आलू", "aloo"],
    "Brinjal": ["brinjal", "eggplant", "kathirikai", "கத்தரி", "बैंगन", "baingan"],
    "Banana": ["banana", "vazhai", "வாழை", "केला", "kela"],
}
MARKET_WORDS = {
    "Chengalpattu": ["chengalpattu", "chengalpet", "chennai", "செங்கல்பட்டு", "சென்னை", "चेन्नई"],
    "Krishnagiri": ["krishnagiri", "hosur", "கிருஷ்ணகிரி", "ஓசூர்", "होसुर"],
    "Dindigul": ["dindigul", "oddanchatram", "palani", "திண்டுக்கல்", "ஒட்டன்சத்திரம்"],
    "Koyambedu": ["koyambedu", "கோயம்பேடு"], "Oddanchatram": [], "Hosur": [],
    "Salem": ["salem", "சேலம்", "सेलम"],
    "Erode": ["erode", "ஈரோடு"], "Coimbatore": ["coimbatore", "kovai", "கோவை", "கோயம்புத்தூர்", "कोयंबटूर"],
    "Madurai": ["madurai", "மதுரை", "मदुरै"], "Trichy": ["trichy", "tiruchirappalli", "திருச்சி"],
}
MARKET_WORDS = {k: v for k, v in MARKET_WORDS.items() if k in MARKETS}  # only markets present in the data
DAY_WORDS = [(7, ["next week", "week", "அடுத்த வாரம்", "வாரம்", "अगले हफ्ते", "हफ्ते"]),
             (1, ["tomorrow", "நாளை", "कल", "kal", "naalai"]), (0, ["today", "now", "இன்று", "आज", "aaj"])]
BEST_WORDS = ["best", "where", "which market", "எங்கே", "எந்த", "कहाँ", "कहां", "kahan", "sell", "விற்க", "बेच"]
CROP_LOCAL = {"ta": {"Tomato": "தக்காளி", "Onion": "வெங்காயம்", "Potato": "உருளைக்கிழங்கு", "Brinjal": "கத்தரிக்காய்", "Banana": "வாழைப்பழம்"},
              "hi": {"Tomato": "टमाटर", "Onion": "प्याज", "Potato": "आलू", "Brinjal": "बैंगन", "Banana": "केला"}}


def _find(text, table, default=None):
    for key, words in table.items():
        if any(w in text for w in words):
            return key
    return default


def chat(message: str, default_market: str = "Salem") -> dict:
    t = message.lower()
    lang = "ta" if re.search("[஀-௿]", t) else "hi" if re.search("[ऀ-ॿ]", t) else "en"
    crop = _find(t, CROP_WORDS)
    market = _find(t, MARKET_WORDS, default_market)
    day = next((d for d, words in DAY_WORDS if any(w in t for w in words)), 1)
    if not crop:
        return {"lang": lang, "reply": {
            "en": "Ask me about tomato, onion, potato, brinjal or banana prices. Example: tomato price in Madurai tomorrow?",
            "ta": "தக்காளி, வெங்காயம், உருளை, கத்தரி, வாழை விலை பற்றி கேளுங்கள். உதா: நாளை மதுரை தக்காளி விலை?",
            "hi": "टमाटर, प्याज, आलू, बैंगन या केले के भाव पूछें। जैसे: कल मदुरै में टमाटर का भाव?"}[lang]}
    name = CROP_LOCAL.get(lang, {}).get(crop, crop.lower())
    if any(w in t for w in BEST_WORDS):
        top = best_mandis(crop, market)[0]
        reply = {"en": f"Best market for {name} from {market}: {top['market']} (₹{top['net_per_qtl']}/qtl after ₹{top['transport_per_qtl']} transport, {top['distance_km']:.0f} km).",
                 "ta": f"{market}-இலிருந்து {name} விற்க சிறந்த சந்தை: {top['market']} (போக்குவரத்து கழித்து ₹{top['net_per_qtl']}/குவிண்டால், {top['distance_km']:.0f} கி.மீ).",
                 "hi": f"{market} से {name} बेचने के लिए सबसे अच्छी मंडी: {top['market']} (भाड़ा घटाकर ₹{top['net_per_qtl']}/क्विंटल, {top['distance_km']:.0f} किमी)।"}[lang]
        return {"lang": lang, "reply": reply, "crop": crop, "market": top["market"]}
    f = forecast(crop, market, 14)
    price = f["current"] if day == 0 else f["forecast"]["prices"][day - 1]
    when = {0: {"en": "today", "ta": "இன்று", "hi": "आज"}, 1: {"en": "tomorrow", "ta": "நாளை", "hi": "कल"},
            7: {"en": "next week", "ta": "அடுத்த வாரம்", "hi": "अगले हफ्ते"}}[day][lang]
    adv = f["advice"]
    act = {"en": adv["action"], "ta": "இப்போதே விற்கவும்" if adv["days"] == 0 else f"{adv['days']} நாள் காத்திருக்கவும்",
           "hi": "अभी बेचें" if adv["days"] == 0 else f"{adv['days']} दिन रुकें"}[lang]
    reply = {"en": f"{crop} in {market} {when}: about ₹{price:.0f}/quintal (today ₹{f['current']:.0f}). Advice: {act}.",
             "ta": f"{market} {name} விலை {when}: சுமார் ₹{price:.0f}/குவிண்டால் (இன்று ₹{f['current']:.0f}). ஆலோசனை: {act}.",
             "hi": f"{market} में {name} का भाव {when}: लगभग ₹{price:.0f}/क्विंटल (आज ₹{f['current']:.0f})। सलाह: {act}।"}[lang]
    return {"lang": lang, "reply": reply, "crop": crop, "market": market}
