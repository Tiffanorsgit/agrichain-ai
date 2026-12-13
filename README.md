# Agrichain AI: Intelligent Farm-to-Market Supply Chain Management and Price Forecasting

Mini Project (CDS 421), Sai University. Tiffano R S (230200045).

| Folder | What it holds |
|---|---|
| [`agrichain/`](agrichain) | The web app: FastAPI back end, scikit-learn models, SQLite, installable PWA front end. See its [README](agrichain/README.md) to run it. |
| [`presentation/`](presentation) | The 3D slide deck. Open `presentation/index.html` in a browser. |
| [`docs/`](docs) | Project report (Word and PDF), the detailed product report, figures and the scripts that build them. |

## Run the app

```bash
cd agrichain
pip install -r requirements.txt
cp .env.example .env   # optional: add GEMINI_API_KEY for the AI assistant
uvicorn app.main:app --port 8000
```

Then open http://127.0.0.1:8000 and log in as `farmer1`, `buyer1` or `seller1`.

Price data is simulated in the Agmarknet format.
