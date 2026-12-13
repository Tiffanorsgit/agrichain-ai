---
title: Agrichain AI
emoji: 🌾
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
---

# Agrichain AI: Intelligent Farm-to-Market Supply Chain Management and Price Forecasting

A single web portal for **farmers**, **buyers** (wholesalers/traders) and **sellers** (retailers).
Log in with any ID and pick a role. There are no passwords in this prototype.
Demo IDs: `farmer1`, `buyer1`, `seller1`.

## Modules

| Module | What it does | How |
|---|---|---|
| Price forecasting | 14-day mandi price forecast with a confidence band and sell/hold advice | Gradient Boosting (best of 5 compared models), recursive forecast |
| Best mandi / logistics | Ranks mandis by forecast price minus transport cost | Haversine road distance × ₹/qtl/km cost model |
| Direct marketplace | Farmers list produce with an AI-suggested price; buyers and sellers bid; farmer accepts | FastAPI + SQLite |
| Traceability | Each sold lot becomes a batch with a QR code; every handoff (farm → collection → wholesaler → transit → retailer) is SHA-256 hash-chained and verified | Hash chain (tamper-evident ledger) |
| Spoilage alerts | Risk % and remaining shelf life from temperature, humidity and hours | Gradient Boosting classifier + Q10 shelf-life rule |
| Demand forecasting | Next 3 months of arrivals per mandi and a supply/demand signal | Gradient Boosting on monthly arrivals |
| Quality grading | Photo → grade A/B/C | Colour-match and defect-area image analysis |
| Price alerts | Alerts when today's price or the 7-day forecast crosses your target | In-app notifications |
| Agri AI chatbot | Answers any farming or market question in English, தமிழ் or हिंदी, using live forecast data | OpenRouter free LLM + grounding on our models; rule-based fallback |
| Model performance | MAE / RMSE / MAPE comparison for the report and viva | `models/metrics.json` |

## Run locally

```powershell
cd agrichain
pip install -r requirements.txt
python train.py          # optional: regenerates data and retrains (about 7 min)
python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000.

## AI chatbot (Google Gemini, with OpenRouter as backup)

**Gemini (used first):** create a free key at https://aistudio.google.com/apikey and put it in `.env` as `GEMINI_API_KEY=...`.
Models tried in order: `gemini-3.5-flash`, `gemini-3.1-flash-lite`, `gemini-3.8-flash`, `gemini-flash-latest` (change with `GEMINI_MODEL`).
Thinking is set to "minimal" because the facts are already in the prompt, so replies come back in a few seconds.

**OpenRouter (optional backup):**

1. Create a key at https://openrouter.ai/keys. Free models cost nothing, but OpenRouter limits how many requests you can make per day.
2. Copy `.env.example` to `.env` and paste the key after `OPENROUTER_API_KEY=`. On Hugging Face or Render, add it as a secret or environment variable with the same name instead.
3. Restart the app. The Agri AI page then shows the model it is using.

Default free models, tried in order (busy ones are skipped): `baidu/ernie-5.5-flash-preview:free`, `google/gemma-4-31b-it:free`, `particle-ai/particle-1:free`, `nvidia/nemotron-3-ultra-550b-a55b:free`, `nvidia/nemotron-3.5-lightning:free`.
To use different ones, set `OPENROUTER_MODEL` to a comma-separated list.
Before each answer, the bot looks up the live forecast, the best mandis and the supply outlook from Agrichain's own models, so it quotes real numbers.
If there's no key or the AI service fails, the built-in rule-based bot answers instead.

## Install on iPhone / Android

Open the site in Safari, tap **Share → Add to Home Screen**. On Android Chrome, tap **Install app**.
It runs full-screen like a native app, with a bottom tab bar, safe-area support and an offline app shell.

## Using real Agmarknet data

Download daily prices from agmarknet.gov.in or data.gov.in ("Variety-wise Daily Market Prices") for
the crops and Tamil Nadu markets in `data_gen.py`. Save the file as `data/agmarknet_real.csv` with the columns
`Market, Commodity, Arrival_Date, Min_Price, Max_Price, Modal_Price` (and `Arrivals_Tonnes` if available),
then run `python train.py`. Without that file, a simulated dataset in the same format is used
(seasonality, monsoon shocks, festival demand, price spikes, 2022–2026, 5 crops × 8 mandis).

## Free hosting

**Hugging Face Spaces (recommended, free, always on while in use)**
1. Create an account at huggingface.co and click **New Space**. Choose the **Docker** SDK and the **Blank** template.
2. Upload everything inside this `agrichain` folder (including `models/` and `data/mandi_prices.csv`), or push it with git.
3. The Space builds and runs automatically at `https://huggingface.co/spaces/<you>/<space>`.

**Render.com (free web service, sleeps after 15 min idle)**
1. Push this folder to a GitHub repo.
2. On Render, click **New → Web Service**, pick the repo, and choose the Docker runtime. No other settings are needed.

Note: on free tiers the SQLite database resets when the app restarts. It reseeds demo data automatically.

## Project structure

```
agrichain/
  data_gen.py      dataset builder (real Agmarknet CSV or simulated)
  ml_core.py       feature engineering + recursive forecasting
  train.py         trains and evaluates all models → models/
  app/main.py      FastAPI: login, marketplace, traceability, alerts, APIs
  app/services.py  forecasting, mandi ranking, demand, spoilage, quality, chatbot
  static/          single-page web portal (HTML/CSS/JS, Chart.js, QR code)
```
