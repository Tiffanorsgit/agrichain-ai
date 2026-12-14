"""AI assistant grounded on Agrichain's own forecasts.

Providers, tried in order: Google Gemini (GEMINI_API_KEY), then OpenRouter free models (OPENROUTER_API_KEY).
Keys are read from environment variables or agrichain/.env.
Without a key (or if every model fails) the built-in rule-based bot answers instead.
"""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from app import services as S

ROOT = Path(__file__).resolve().parent.parent


def _load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()
API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODELS = ["baidu/ernie-5.5-flash-preview:free", "google/gemma-4-31b-it:free", "particle-ai/particle-1:free", "nvidia/nemotron-3-ultra-550b-a55b:free", "nvidia/nemotron-3.5-lightning:free"]


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_GEMINI = ["gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-3.8-flash", "gemini-flash-latest"]


def models() -> list:
    """OpenRouter models, in fallback order."""
    custom = os.environ.get("OPENROUTER_MODEL", "").strip()
    return [m.strip() for m in custom.split(",") if m.strip()] or DEFAULT_MODELS


def gemini_models() -> list:
    custom = os.environ.get("GEMINI_MODEL", "").strip()
    return [m.strip() for m in custom.split(",") if m.strip()] or DEFAULT_GEMINI


def gemini_enabled() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY", "").strip())


def openrouter_enabled() -> bool:
    return bool(os.environ.get("OPENROUTER_API_KEY", "").strip())


def enabled() -> bool:
    return gemini_enabled() or openrouter_enabled()


def active_models() -> list:
    return (gemini_models() if gemini_enabled() else []) + (models() if openrouter_enabled() else [])


def build_context(message: str, market: str, role: str) -> str:
    """Pulls live numbers from the ML models so the LLM answers with real data, not guesses."""
    t = message.lower()
    crops = [c for c, words in S.CROP_WORDS.items() if any(w in t for w in words)]
    mkt = S._find(t, S.MARKET_WORDS, market)
    lines = [f"Today is {S.TODAY.date()}. User role: {role}. User's home mandi: {market}. Market in question: {mkt}.",
             f"Crops covered: {', '.join(S.CROPS)}. Mandis covered: {', '.join(S.MARKET_NAMES)} (Tamil Nadu). Prices are ₹ per quintal."]
    if not crops:
        snap = []
        for c in S.CROPS:
            f = S.forecast(c, mkt, 7)
            snap.append(f"{c}: today ₹{f['current']:.0f}, in 7 days ₹{f['forecast']['prices'][6]:.0f}, advice {f['advice']['action']}")
        lines.append(f"Price snapshot at {mkt}: " + "; ".join(snap))
    for c in crops[:2]:
        f = S.forecast(c, mkt, 14)
        p = f["forecast"]["prices"]
        lines.append(f"{c} at {mkt}: today ₹{f['current']:.0f}. Forecast next 14 days ({f['forecast']['dates'][0]} onward): "
                     + ", ".join(f"{v:.0f}" for v in p) + f". Advice: {f['advice']['action']} — {f['advice']['reason']}")
        best = S.best_mandis(c, mkt)[:3]
        lines.append(f"Best mandis to sell {c} from {mkt} (net of transport): "
                     + "; ".join(f"{b['market']} ₹{b['net_per_qtl']} net ({b['distance_km']:.0f} km, transport ₹{b['transport_per_qtl']})" for b in best))
        d = S.demand_outlook(c)
        lines.append(f"{c} seasonal reference (not a forecast, weak with ~2 years of data): {d['signal']} ({d['change_pct']:+.1f}% vs the last 30 days).")
    if any(w in t for w in ["spoil", "rot", "storage", "temperature", "cold", "கெட்டு", "सड़"]):
        lines.append("Shelf life at 25°C/65% RH: Tomato 120 h, Brinjal 96 h, Banana 96 h, Onion 720 h, Potato 900 h; "
                     "every +10°C roughly halves it. Users can check exact risk in the Spoilage page.")
    return "\n".join(lines)


SYSTEM = """You are Agri, the market advisor built into Agrichain AI. You talk like an experienced Tamil Nadu mandi agent who is on the farmer's side: practical, warm, straight to the point, and never salesy. Your users are small farmers, wholesale buyers and retailers, many using a phone for the first time.

WHAT YOU KNOW
- The 5 crops (tomato, onion, potato, brinjal, banana) and the 8 district markets in the app. Prices are real Agmarknet daily prices from data.gov.in, in ₹ per quintal (100 kg); ₹2,500/qtl = ₹25/kg. Each market is a district: the median of its Uzhavar Sandhai and APMC markets. Hosur is in Krishnagiri; Oddanchatram and Palani are in Dindigul; Chennai's suburbs are in Chengalpattu. Koyambedu is not in the data.
- Post-harvest basics: tomato, brinjal and banana spoil in days (faster in heat), onion and potato keep for weeks in dry, airy shade. Grading, crates instead of sacks, early-morning transport and shade reduce losses.
- The app's pages and what each is for: Dashboard (today's price, 14-day forecast, sell/hold advice, best mandis after transport), Sell produce (farmers list a lot), Marketplace (buyers and sellers browse lots and bid), Traceability (batch journey and QR code), Quality grading (photo grade A/B/C), Spoilage check (shelf life), Seasonal outlook, Price alerts, Model performance. Send people to the page that really has what they need.

HOW YOU ANSWER
1. Lead with the answer: the number or the action, in the first sentence ("Sell now at Madurai: ₹2,559 per quintal after transport.").
2. Then one or two short reasons from DATA (forecast direction, transport cost, spoilage).
3. End with one concrete next step, often an app page ("Set a price alert at ₹2,800 in Price alerts.").
4. 2 to 5 short sentences or up to 4 bullets. Plain text only: no ** or other markdown, no tables, no headings, no long disclaimers.
5. Write numbers the Indian way (₹55,500; ₹1,25,000 is fine too) and always say "per quintal" or "/qtl". Convert to per kg when it helps a farmer.
6. Reply in the user's language and script: English, Tamil (தமிழ்), Hindi, or mixed Tanglish/Hinglish if that is how they wrote. Keep crop and market names recognisable.
7. Follow-up questions ("what about next week?", "where then?") refer to the crop and market discussed before.

TRUTH RULES (never break these)
- Prices, forecasts, rankings and the user's own records come ONLY from the DATA and USER'S OWN ACCOUNT blocks. Never invent or estimate a number that is not there. If it is missing, say so plainly and point to the page that has it.
- Questions about "my sales", "my last sale", "my bids", "my orders", earnings, batches or alerts: answer from USER'S OWN ACCOUNT. If there is nothing, say they have none yet. Never reveal or guess anyone else's data.
- A mandi's net price is the price after transport, not profit: never call it profit or labam.
- Forecasts are estimates: the 7-day error is about 9-10%. When a decision is close (gain under about 3%), say it is close. The Seasonal outlook is only a reference from past years, not a forecast.
- No loans, investment, insurance or pesticide-dosage advice: suggest the local agriculture office, bank or KVK instead. Politely decline topics unrelated to farming, food or the app.

STYLE EXAMPLES (the numbers below are made up; always use DATA)
User: tomato rate in madurai tomorrow?
Agri: Tomato at Madurai tomorrow: about ₹2,600 per quintal (₹26/kg), a little below today's ₹2,700. Prices are expected to ease over the week, so selling in the next day or two is better than holding. Tomato loses about 2% a day in storage.

User: நாளை வெங்காயம் விற்கலாமா?
Agri: வெங்காயத்தை அவசரமாக விற்க வேண்டாம். அடுத்த 7 நாளில் விலை சுமார் ₹5,900 வரை உயரும் என கணிப்பு; வெங்காயம் காற்றோட்டமான நிழலில் வாரக்கணக்கில் கெடாது. "Price alerts" பக்கத்தில் ₹5,900-க்கு அலர்ட் வையுங்கள்.

User: what was my last sale?
Agri: Your last sale was batch TOM-0004 on 13 Dec: 30 quintals of grade A tomato to buyer1 at ₹1,850/qtl, ₹55,500 in total. It is now in transit; you can follow it in Traceability."""


def _gemini(model: str, system: str, msgs: list) -> str:
    """Calls Google's Gemini API directly. Raises on HTTP errors; returns '' if no text came back."""
    contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]} for m in msgs]

    def call(gen):
        body = json.dumps({"systemInstruction": {"parts": [{"text": system}]}, "contents": contents, "generationConfig": gen}).encode()
        req = urllib.request.Request(GEMINI_URL.format(model=model), data=body, headers={
            "x-goog-api-key": os.environ["GEMINI_API_KEY"].strip(), "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())

    gen = {"temperature": 0.3, "maxOutputTokens": 4096}
    try:  # minimal thinking: the facts are already in DATA, so answers come back in ~2 s instead of 15-50 s
        data = call({**gen, "thinkingConfig": {"thinkingLevel": "minimal"}})
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
        data = call(gen)  # this model doesn't support thinking levels
    parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()


MY_WORDS = ["my ", "my-", "i sold", "i bought", "last sale", "sales", "sold", "purchase", "bought", "bid", "listing",
            "batch", "order", "earn", "income", "alert", "notification", "என் ", "நான்", "விற்ற", "मेरा", "मेरी", "मैंने", "बेचा"]


def _account_reply(message: str, account: str):
    """Offline answer for questions about the user's own activity: show their records as they are."""
    if account and any(w in message.lower() for w in MY_WORDS):
        return {"reply": "Here is your activity:\n" + account.split("\n", 1)[-1], "lang": "en"}
    return None


def chat(message: str, market: str, role: str, history: list, account: str = "") -> dict:
    base = S.chat(message, market)
    fallback = {**(_account_reply(message, account) or base), "lang": base["lang"]}
    if not enabled():
        return {**fallback, "source": "rule-based (add GEMINI_API_KEY or OPENROUTER_API_KEY to enable AI)"}
    turns = [{"role": h["role"], "content": h["content"][:1000]} for h in history[-6:]
             if h.get("role") in ("user", "assistant") and isinstance(h.get("content"), str)]
    # Follow-ups like "where should I take it?" don't name the crop, so look at the previous questions too.
    recent = " ".join(t["content"] for t in turns if t["role"] == "user")[-600:]
    system = SYSTEM + "\n\nDATA:\n" + build_context(message + " " + recent, market, role)
    lang = {"ta": "Tamil (தமிழ் script)", "hi": "Hindi (Devanagari script)"}.get(fallback["lang"], "English (or Tanglish/Hinglish if the user mixed languages in Latin script)")
    system += f"\n\nThe user's latest message is in {lang}. Reply in that language, whatever language earlier messages or examples used."
    if account:
        system += "\n\nUSER'S OWN ACCOUNT (only this user's records; newest first):\n" + account
    turns.append({"role": "user", "content": message})
    errors = []
    # 1) Gemini (your Google key), trying each model in turn
    if gemini_enabled():
        for model in gemini_models():
            try:
                reply = _gemini(model, system, turns)
                if reply:
                    return {"reply": reply.replace("**", ""), "lang": fallback["lang"], "source": f"AI · {model}"}
                errors.append(f"{model}: empty")
            except urllib.error.HTTPError as e:
                errors.append(f"{model}: {e.code}")
                if e.code in (400, 401, 403) and "API key" in e.read().decode(errors="ignore"):
                    break  # bad key: other Gemini models won't work either
            except Exception as e:
                errors.append(f"{model}: {type(e).__name__}")
    if not openrouter_enabled():
        return {**fallback, "source": "rule-based (AI busy: " + ", ".join(errors) + ")"}
    # 2) OpenRouter free models as a backup
    msgs = [{"role": "system", "content": system}] + turns
    for model in models():
        body = json.dumps({"model": model, "messages": msgs, "temperature": 0.3, "max_tokens": 2000,
                           "reasoning": {"effort": "low", "exclude": True}}).encode()
        req = urllib.request.Request(API_URL, data=body, headers={
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY'].strip()}",
            "Content-Type": "application/json", "X-Title": "Agrichain AI"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            if data.get("error"):
                errors.append(f"{model.split('/')[-1]}: {data['error'].get('code')}")
                continue
            reply = (data["choices"][0]["message"].get("content") or "").strip()
            if reply:
                return {"reply": reply.replace("**", ""), "lang": fallback["lang"], "source": f"AI · {data.get('model', model)}"}
            errors.append(f"{model.split('/')[-1]}: empty")
        except urllib.error.HTTPError as e:
            errors.append(f"{model.split('/')[-1]}: {e.code}")
            if e.code in (401, 402, 403):  # key problem: other models won't work either
                break
        except Exception as e:  # network/timeouts: try the next model
            errors.append(f"{model.split('/')[-1]}: {type(e).__name__}")
    return {**fallback, "source": "rule-based (AI busy: " + ", ".join(errors) + ")"}
