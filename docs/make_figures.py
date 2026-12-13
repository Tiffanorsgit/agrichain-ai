"""Draws every chart and flowchart used in the Agrichain AI report (docs/fig/*.png).
Charts use the project's real dataset, trained models and metrics.json."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent / "agrichain"
OUT = Path(__file__).resolve().parent / "fig"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT))
import os
os.chdir(ROOT)
from app import services as S  # noqa: E402
from ml_core import shelf_life_hours  # noqa: E402

plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9aa0a6", "axes.labelcolor": "#333", "xtick.color": "#555", "ytick.color": "#555",
                     "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.7, "axes.axisbelow": True})
GREEN, MINT, AMBER, PINK, BLUE, GREY, DARK = "#1f7a5c", "#4fb39a", "#e0a325", "#d9617b", "#3d7cc9", "#9aa0a6", "#22313f"
CROP_C = {"Tomato": PINK, "Onion": "#8e5bb5", "Potato": AMBER, "Brinjal": BLUE, "Banana": MINT}
M = json.loads((ROOT / "models/metrics.json").read_text())
DF = pd.read_csv(ROOT / "data/mandi_prices.csv", parse_dates=["Arrival_Date"])


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------- data charts ----------------
def price_history():
    fig, ax = plt.subplots(figsize=(9, 3.8))
    d = DF[DF.Market == "Koyambedu"]
    for c, g in d.groupby("Commodity"):
        s = g.set_index("Arrival_Date")["Modal_Price"].rolling(14).mean()
        ax.plot(s.index, s.values, color=CROP_C[c], lw=1.6, label=c)
    ax.set_ylabel("Modal price (₹ / quintal)")
    ax.set_title("Koyambedu modal prices, 2022–2026 (14-day average)")
    ax.legend(ncol=5, frameon=False, loc="upper left", fontsize=9)
    save(fig, "price_history")


def seasonality():
    fig, ax = plt.subplots(figsize=(9, 3.6))
    d = DF.copy()
    d["m"] = d.Arrival_Date.dt.month
    for c, g in d.groupby("Commodity"):
        idx = g.groupby("m")["Modal_Price"].mean()
        ax.plot(idx.index, idx / idx.mean() * 100, marker="o", ms=4, color=CROP_C[c], lw=1.8, label=c)
    ax.axhline(100, color=GREY, lw=1, ls="--")
    ax.set_xticks(range(1, 13), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_ylabel("Price index (year average = 100)")
    ax.set_title("Seasonality: average price by month, all 8 mandis")
    ax.legend(ncol=5, frameon=False, fontsize=9, loc="upper left")
    save(fig, "seasonality")


def arrivals_vs_price():
    g = DF[(DF.Commodity == "Tomato") & (DF.Market == "Koyambedu")].set_index("Arrival_Date")
    mo = g.resample("MS").agg({"Arrivals_Tonnes": "sum", "Modal_Price": "mean"}).iloc[-36:]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.bar(mo.index, mo.Arrivals_Tonnes, width=20, color=MINT, alpha=.75, label="Arrivals (tonnes / month)")
    ax.set_ylabel("Arrivals (tonnes)")
    ax2 = ax.twinx()
    ax2.plot(mo.index, mo.Modal_Price, color=PINK, lw=2, marker="o", ms=3, label="Modal price")
    ax2.set_ylabel("₹ / quintal")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set_title("Tomato at Koyambedu: supply and price move in opposite directions")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=9)
    save(fig, "arrivals_vs_price")


def distribution():
    fig, ax = plt.subplots(figsize=(9, 3.4))
    crops = sorted(DF.Commodity.unique())
    data = [DF[DF.Commodity == c].Modal_Price.values for c in crops]
    b = ax.boxplot(data, vert=False, patch_artist=True, widths=.55, showfliers=False)
    for patch, c in zip(b["boxes"], crops):
        patch.set_facecolor(CROP_C[c]); patch.set_alpha(.55); patch.set_edgecolor(DARK)
    for med in b["medians"]:
        med.set_color(DARK)
    ax.set_yticks(range(1, len(crops) + 1), crops)
    ax.set_xlabel("Modal price (₹ / quintal)")
    ax.set_title("Price spread per crop (5th to 95th percentile whiskers off; box = middle 50%)")
    save(fig, "distribution")


def model_compare():
    r = M["price"]["results"]
    names = list(r)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
    for ax, h in zip(axes, ["1-day", "7-day"]):
        v = [r[n][h]["MAPE"] for n in names]
        cols = [GREEN if n == M["price"]["best"] else "#b9c4cc" for n in names]
        bars = ax.barh(names, v, color=cols)
        ax.invert_yaxis()
        for b_, x in zip(bars, v):
            ax.text(x + .05, b_.get_y() + b_.get_height() / 2, f"{x:.2f}%", va="center", fontsize=9)
        ax.set_xlim(0, max(v) * 1.2)
        ax.set_title(f"{h} ahead: MAPE (lower is better)", fontsize=11)
        ax.grid(axis="y", visible=False)
    axes[1].set_yticklabels([])
    fig.tight_layout()
    save(fig, "model_compare")


def mae_rmse():
    r = M["price"]["results"]
    names = list(r)
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.bar(x - .2, [r[n]["7-day"]["MAE"] for n in names], .38, color=MINT, label="MAE")
    ax.bar(x + .2, [r[n]["7-day"]["RMSE"] for n in names], .38, color=DARK, label="RMSE")
    ax.set_xticks(x, [n.replace(" (", "\n(") for n in names], fontsize=9)
    ax.set_ylabel("₹ / quintal")
    ax.set_title("7-day forecast error in rupees (120-day hold-out test)")
    ax.legend(frameon=False)
    save(fig, "mae_rmse")


def forecast_example():
    crop, mkt = "Tomato", "Koyambedu"
    f = S.forecast(crop, mkt, 14)
    g = S.SERIES[(crop, mkt)].sort_values("Arrival_Date").iloc[-60:]
    dates = pd.to_datetime(f["forecast"]["dates"])
    p = np.array(f["forecast"]["prices"])
    lo, hi = np.array(f["forecast"]["lower"]), np.array(f["forecast"]["upper"])
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(g.Arrival_Date, g.Modal_Price, color=DARK, lw=1.6, label="Actual (last 60 days)")
    ax.fill_between(dates, lo, hi, color=MINT, alpha=.3, label="Confidence band")
    ax.plot(dates, p, color=GREEN, lw=2.2, marker="o", ms=3, label="14-day forecast")
    ax.axvline(S.TODAY, color=AMBER, ls="--", lw=1.2)
    ax.text(S.TODAY, ax.get_ylim()[1], " today", color=AMBER, va="top", fontsize=9)
    ax.set_ylabel("₹ / quintal")
    ax.set_title(f"Live forecast from the app: {crop} at {mkt} (advice: {f['advice']['action']})")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    save(fig, "forecast_example")
    return f


def horizon_error():
    """Error grows with horizon: recursive GB forecast on the last 120 days, scored per step."""
    import joblib
    from ml_core import forecast_many
    model = joblib.load(ROOT / "models/price_model.joblib")
    model = model["model"] if isinstance(model, dict) else model
    cut = DF.Arrival_Date.max() - pd.Timedelta(days=120)
    errs = {h: [] for h in range(1, 15)}
    starts = pd.date_range(cut, DF.Arrival_Date.max() - pd.Timedelta(days=14), freq="10D")
    for (c, m), g in DF.groupby(["Commodity", "Market"]):
        g = g.set_index("Arrival_Date").Modal_Price
        for st in starts:
            hist = g[g.index < st].values[-60:]
            act = g[(g.index >= st)].values[:14]
            try:
                pred = forecast_many(model, [hist], [st], 14, [S.CROP_CODES[c]], [S.MARKET_CODES[m]])[0]
            except Exception:
                return None
            for h in range(14):
                errs[h + 1].append(abs(pred[h] - act[h]) / act[h] * 100)
    fig, ax = plt.subplots(figsize=(9, 3.2))
    hs = list(errs)
    v = [np.mean(errs[h]) for h in hs]
    ax.plot(hs, v, color=GREEN, marker="o", lw=2)
    ax.fill_between(hs, 0, v, color=MINT, alpha=.25)
    ax.set_xlabel("Days ahead")
    ax.set_ylabel("MAPE (%)")
    ax.set_xticks(hs)
    ax.set_title("How accuracy changes with the forecast horizon (Gradient Boosting, test period)")
    save(fig, "horizon_error")
    return v


def mandi_rank():
    rows = S.best_mandis("Tomato", "Oddanchatram")
    rows = sorted(rows, key=lambda r: r["net_per_qtl"])
    fig, ax = plt.subplots(figsize=(9, 3.6))
    names = [r["market"] for r in rows]
    net = [r["net_per_qtl"] for r in rows]
    cost = [r["transport_per_qtl"] for r in rows]
    ax.barh(names, net, color=GREEN, label="Net to farmer")
    ax.barh(names, cost, left=net, color=AMBER, alpha=.8, label="Transport + loading")
    for i, r in enumerate(rows):
        ax.text(r["expected_price"] + 15, i, f"₹{r['net_per_qtl']} net  ·  {r['distance_km']:.0f} km", va="center", fontsize=8.5)
    ax.set_xlim(0, max(r["expected_price"] for r in rows) * 1.35)
    ax.set_xlabel("₹ / quintal")
    ax.set_title("Best-mandi ranking from the app: Tomato from Oddanchatram")
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    ax.grid(axis="y", visible=False)
    save(fig, "mandi_rank")
    return rows


def hold_curve():
    fig, ax = plt.subplots(figsize=(9, 3.2))
    d = np.arange(0, 15)
    for c in ["Tomato", "Brinjal", "Banana", "Onion"]:
        ax.plot(d, (1 - S.HOLD_LOSS[c] * d) * 100, color=CROP_C[c], lw=2, label=f"{c} ({S.HOLD_LOSS[c]*100:.1f}%/day)")
    ax.set_xlabel("Days held")
    ax.set_ylabel("Sellable value left (%)")
    ax.set_title("Storage loss used by the sell / hold advisor")
    ax.legend(frameon=False, fontsize=9)
    save(fig, "hold_curve")


def shelf_curve():
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4))
    t = np.arange(5, 41)
    for c in ["Tomato", "Brinjal", "Banana", "Onion", "Potato"]:
        axes[0].plot(t, [shelf_life_hours(c, x, 75) / 24 for x in t], color=CROP_C[c], lw=2, label=c)
    axes[0].set_yscale("log")
    axes[0].set_xlabel("Temperature (°C), RH 75%")
    axes[0].set_ylabel("Shelf life (days, log scale)")
    axes[0].set_title("Q10 shelf-life rule", fontsize=11)
    axes[0].legend(frameon=False, fontsize=8)
    hrs = np.arange(0, 121, 4)
    for temp, col in [(12, BLUE), (25, AMBER), (35, PINK)]:
        axes[1].plot(hrs, [S.spoilage("Tomato", temp, 70, h)["risk"] for h in hrs], color=col, lw=2, label=f"{temp}°C")
    axes[1].set_xlabel("Hours since harvest")
    axes[1].set_ylabel("Spoilage risk (%)")
    axes[1].set_title("Classifier output: Tomato, RH 70%", fontsize=11)
    axes[1].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    save(fig, "shelf_curve")


def demand_chart():
    d = S.demand_outlook("Onion")
    fig, ax = plt.subplots(figsize=(9, 3.4))
    names = [r["market"] for r in d["markets"]]
    v = [r["vs_last_year_pct"] for r in d["markets"]]
    ax.bar(names, v, color=[GREEN if x >= 0 else PINK for x in v])
    ax.axhline(0, color=DARK, lw=.8)
    ax.set_ylabel("Arrivals vs last year (%)")
    ax.set_title(f"Demand outlook from the app: Onion, next 3 months ({d['signal'].split(':')[0]})")
    ax.tick_params(axis="x", labelsize=9)
    save(fig, "demand_chart")
    return d


def spoil_metrics():
    r = M["spoilage"]["results"]["Gradient Boosting"]
    dm = M["demand"]["results"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.2))
    k = ["Accuracy", "F1", "ROC_AUC"]
    axes[0].bar(k, [r[x] for x in k], color=[GREEN, MINT, BLUE])
    for i, x in enumerate(k):
        axes[0].text(i, r[x] + .01, f"{r[x]:.3f}", ha="center", fontsize=9)
    axes[0].set_ylim(0.8, 1.02)
    axes[0].set_title("Spoilage classifier (20,000 samples)", fontsize=11)
    names = list(dm)
    axes[1].bar(["Seasonal naive", "Gradient Boosting"], [dm[n]["MAPE"] for n in names], color=["#b9c4cc", GREEN])
    for i, n in enumerate(names):
        axes[1].text(i, dm[n]["MAPE"] + .05, f"{dm[n]['MAPE']:.2f}%", ha="center", fontsize=9)
    axes[1].set_title("Demand model, MAPE (6 test months)", fontsize=11)
    axes[1].set_ylim(0, 8)
    fig.tight_layout()
    save(fig, "spoil_metrics")


# ---------------- market charts (published figures, rounded) ----------------
def consumer_rupee():
    crops = ["Tomato", "Onion", "Potato"]
    farmer = [33, 36, 37]  # RBI working paper (2024), farmer share of consumer rupee
    fig, ax = plt.subplots(figsize=(9, 2.6))
    ax.barh(crops, farmer, color=GREEN, label="Farmer")
    ax.barh(crops, [100 - f for f in farmer], left=farmer, color="#c9d3da", label="Traders, wholesalers, retailers")
    for i, f in enumerate(farmer):
        ax.text(f / 2, i, f"{f}%", color="white", ha="center", va="center", fontweight="bold")
        ax.text(f + (100 - f) / 2, i, f"{100-f}%", color=DARK, ha="center", va="center")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of every ₹100 the consumer pays")
    ax.set_title("Where the consumer's rupee goes (approx., RBI study 2024)")
    ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(.5, -.55), fontsize=9)
    ax.grid(axis="y", visible=False)
    save(fig, "consumer_rupee")


def market_funnel():
    fig, ax = plt.subplots(figsize=(9, 3.4))
    labels = ["Indian farm households (~14.6 cr holdings)", "Small and marginal (~86%)", "Grow fruit / vegetables (target crops)",
              "Smartphone users in that group", "Year-5 target (Tamil Nadu + 3 states)"]
    vals = [100, 86, 30, 18, 0.6]
    cols = [DARK, "#2f5e57", GREEN, MINT, AMBER]
    for i, (l, v, c) in enumerate(zip(labels, vals, cols)):
        w = max(v, 3)
        ax.barh(i, w, left=(100 - w) / 2, color=c, height=.75)
        if v > 60:
            ax.text(50, i, l, ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        else:
            ax.text((100 + w) / 2 + 1.5, i, l, ha="left", va="center", color=DARK, fontsize=9, fontweight="bold")
    ax.invert_yaxis()
    ax.axis("off")
    ax.set_title("Market funnel (approx. share of holdings, illustrative sizing)")
    save(fig, "market_funnel")


def revenue_projection():
    years = ["Y1", "Y2", "Y3", "Y4", "Y5"]
    farmers = [2, 15, 60, 150, 300]  # thousand active farmers
    rev = [0.15, 1.4, 6.5, 18, 42]  # ₹ crore
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.bar(years, farmers, color=MINT, label="Active farmers (thousand)")
    ax.set_ylabel("Active farmers (thousand)")
    ax2 = ax.twinx()
    ax2.plot(years, rev, color=GREEN, lw=2.4, marker="o", label="Revenue (₹ crore)")
    for x, y in zip(years, rev):
        ax2.text(x, y + 1.5, f"₹{y} cr", ha="center", fontsize=9, color=GREEN)
    ax2.set_ylabel("Revenue (₹ crore)")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set_title("Five-year plan (assumptions, not a forecast)")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=9)
    save(fig, "revenue_projection")


def revenue_mix():
    fig, ax = plt.subplots(figsize=(6.4, 4))
    parts = {"Marketplace commission": 45, "Buyer/retailer SaaS": 20, "Logistics margin": 15,
             "Data & credit partners": 12, "Traceability certificates": 8}
    ax.pie(parts.values(), labels=parts.keys(), colors=[GREEN, MINT, AMBER, BLUE, PINK], startangle=90,
           wedgeprops={"width": .42, "edgecolor": "white"}, textprops={"fontsize": 8.5}, autopct="%d%%", pctdistance=.79)
    ax.set_title("Target revenue mix by Year 5", fontsize=11)
    save(fig, "revenue_mix")


def roadmap():
    tasks = [("Pilot: 3 mandis, 500 farmers, real Agmarknet feed", 0, 6, GREEN),
             ("Auth (OTP), PostgreSQL, payments escrow", 2, 5, BLUE),
             ("Tamil Nadu: all 8 mandis + FPO partnerships", 6, 6, GREEN),
             ("CNN grading, weather + satellite features", 6, 8, MINT),
             ("IoT cold-chain sensors, transport booking", 10, 8, AMBER),
             ("Karnataka, Andhra, Kerala rollout", 14, 10, GREEN),
             ("Credit + insurance partners using sales history", 16, 8, PINK),
             ("National: e-NAM integration, 50+ crops", 22, 14, DARK)]
    fig, ax = plt.subplots(figsize=(9.5, 3.8))
    for i, (t, s, d, c) in enumerate(tasks):
        ax.barh(i, d, left=s, color=c, height=.6)
        if s + d > 26:
            ax.text(s + .3, i, t, va="center", fontsize=8.5, color="white")
        else:
            ax.text(s + d + .3, i, t, va="center", fontsize=8.5, color=DARK)
    ax.invert_yaxis()
    ax.set_yticks([])
    ax.set_xticks(range(0, 37, 6), [f"M{m}" for m in range(0, 37, 6)])
    ax.set_xlim(0, 36)
    ax.set_title("36-month roadmap")
    save(fig, "roadmap")


# ---------------- flowcharts ----------------
def box(ax, x, y, w, h, text, fc="#eef6f3", ec=GREEN, fs=8.5, bold=False, tc=DARK, r=0.02):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.004,rounding_size={r}", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            fontweight="bold" if bold else "normal", wrap=True, linespacing=1.25)


def arrow(ax, a, b, c=DARK, style="-|>", ls="-", rad=0.0, lw=1.2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11, color=c, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


def layer(ax, y, h, label, fc):
    ax.add_patch(FancyBboxPatch((0.0, y), 1, h, boxstyle="round,pad=0,rounding_size=0.015", fc=fc, ec="none"))
    ax.text(0.988, y + h - 0.012, label, fontsize=7.5, color="#5d6b75", fontweight="bold", va="top", ha="right")


def architecture():
    fig, ax = canvas(10, 7)
    layer(ax, 0.80, 0.19, "USERS", "#f4f6f8")
    layer(ax, 0.60, 0.18, "FRONTEND  (single-page PWA)", "#eef6f3")
    layer(ax, 0.29, 0.29, "BACKEND  (FastAPI on Uvicorn)", "#fdf6e7")
    layer(ax, 0.01, 0.26, "DATA, MODELS AND EXTERNAL SERVICES", "#eef2f9")
    for i, t in enumerate(["Farmer", "Buyer / wholesaler", "Seller / retailer", "Consumer\n(scans QR)"]):
        box(ax, 0.06 + i * 0.235, 0.83, 0.18, 0.1, t, fc="white", ec=DARK, bold=True)
    box(ax, 0.05, 0.63, 0.42, 0.1, "index.html + app.js + style.css\nrole-based views · Chart.js · qrcodejs", fc="white")
    box(ax, 0.53, 0.63, 0.42, 0.1, "manifest.json + service worker\ninstallable on iOS / Android, offline shell", fc="white")
    mods = ["Auth & roles\n/api/login", "Forecast &\nadvice", "Best mandi\nranking", "Marketplace\nlistings · bids",
            "Traceability\nhash chain", "Spoilage &\nquality", "Demand\noutlook", "Alerts &\nnotifications", "AI chat\n(ai.py)"]
    for i, t in enumerate(mods):
        box(ax, 0.03 + i * 0.107, 0.43, 0.095, 0.1, t, fc="white", ec=AMBER, fs=7.4)
    box(ax, 0.03, 0.32, 0.94, 0.07, "services.py: loads models once at start-up, caches forecasts (lru_cache), applies business rules",
        fc="white", ec=AMBER, fs=8)
    box(ax, 0.03, 0.05, 0.2, 0.15, "SQLite\nusers · listings · bids\nbatches · events\nalerts · notifications", fc="white", ec=BLUE, fs=7.6)
    box(ax, 0.26, 0.05, 0.2, 0.15, "models/*.joblib\nprice (HistGB)\ndemand (HistGB)\nspoilage (GB classifier)", fc="white", ec=BLUE, fs=7.6)
    box(ax, 0.49, 0.05, 0.2, 0.15, "data/mandi_prices.csv\n71,800 rows\nAgmarknet format\n5 crops × 8 mandis", fc="white", ec=BLUE, fs=7.6)
    box(ax, 0.72, 0.05, 0.25, 0.15, "Google Gemini API\n(OpenRouter backup,\nrule-based fallback)", fc="white", ec=PINK, fs=7.8)
    for x in [0.15, 0.385, 0.62, 0.855]:
        arrow(ax, (x, 0.83), (x if x < 0.5 else x, 0.73))
    arrow(ax, (0.5, 0.63), (0.5, 0.53), c=GREEN)
    ax.text(0.51, 0.58, "HTTPS · JSON · X-User-Id header", fontsize=7.5, color=GREEN)
    for x in [0.13, 0.36, 0.59]:
        arrow(ax, (x, 0.32), (x, 0.2), c=BLUE)
    arrow(ax, (0.88, 0.43), (0.85, 0.2), c=PINK)
    save(fig, "architecture")


def ml_pipeline():
    fig, ax = canvas(10, 3.6)
    steps = [("Raw data", "Agmarknet CSV\nor simulator\n(data_gen.py)", BLUE), ("Clean", "sort by date\nfill gaps\nper crop × mandi", BLUE),
             ("Features", "lags 2,3,7,14,30\nrolling means 7/30\nday-of-year sin/cos\nweekday, crop, mandi", AMBER),
             ("Target", "log(price today)\n– log(price yesterday)", AMBER),
             ("Time split", "train: up to\nday –120\ntest: last 120 days", PINK),
             ("Train 5 models", "Naive · MA7 · LR\nRandom Forest\nGradient Boosting", GREEN),
             ("Evaluate", "MAE · RMSE · MAPE\nat 1 and 7 days\n(recursive)", GREEN), ("Save best", "joblib +\nmetrics.json\n→ web app", DARK)]
    w = 0.112
    for i, (t, d, c) in enumerate(steps):
        x = 0.005 + i * 0.125
        box(ax, x, 0.62, w, 0.22, t, fc=c, ec=c, tc="white", bold=True, fs=9)
        box(ax, x, 0.1, w, 0.45, d, fc="white", ec=c, fs=7.5)
        if i:
            arrow(ax, (x - 0.013, 0.73), (x, 0.73))
    save(fig, "ml_pipeline")


def recursive():
    fig, ax = canvas(10, 2.6)
    for i in range(7):
        x = 0.02 + i * 0.1
        box(ax, x, 0.55, 0.08, 0.25, f"day –{7-i}" if i < 7 else "", fc="#e9edf0", ec=GREY, fs=8)
    for k in range(3):
        x = 0.74 + k * 0.085
        box(ax, x, 0.55, 0.075, 0.25, f"pred\nday +{k+1}", fc="#dff1ea", ec=GREEN, fs=8, bold=True)
    box(ax, 0.3, 0.05, 0.4, 0.25, "Model predicts the change for the next day.\nThe prediction is appended to history and the window slides.",
        fc="white", ec=AMBER, fs=8)
    arrow(ax, (0.5, 0.55), (0.5, 0.3), c=AMBER)
    arrow(ax, (0.7, 0.18), (0.775, 0.55), c=GREEN, rad=.3)
    arrow(ax, (0.78, 0.82), (0.86, 0.82), c=GREEN, rad=-.5)
    ax.text(0.02, 0.9, "Recursive multi-step forecasting (repeated 14 times for a 14-day forecast)", fontsize=9.5, fontweight="bold", color=DARK)
    save(fig, "recursive")


def chat_flow():
    fig, ax = canvas(10, 4.6)
    box(ax, 0.01, 0.4, 0.13, 0.2, "User asks\n(English, Tamil\nor Hindi)", fc="white", ec=DARK, bold=True)
    box(ax, 0.18, 0.4, 0.15, 0.2, "Detect crop, mandi\n(also from last\n3 user turns)", fc="white", ec=AMBER)
    box(ax, 0.37, 0.4, 0.16, 0.2, "build_context()\nlive forecast · advice\nbest mandis · supply", fc="#fdf6e7", ec=AMBER)
    box(ax, 0.57, 0.4, 0.15, 0.2, "System prompt\n+ DATA block\n+ 6 turns history", fc="white", ec=AMBER)
    box(ax, 0.77, 0.7, 0.21, 0.18, "1. Google Gemini\n3.5 Flash → 3.1 Lite →\n3.8 Flash → flash-latest", fc="#fbe9ee", ec=PINK, fs=8)
    box(ax, 0.77, 0.42, 0.21, 0.16, "2. OpenRouter free\nmodels (if key set)", fc="white", ec=PINK, fs=8)
    box(ax, 0.77, 0.12, 0.21, 0.18, "3. Rule-based bot\n(always works,\nno internet needed)", fc="white", ec=GREY, fs=8)
    for a, b in [((0.14, 0.5), (0.18, 0.5)), ((0.33, 0.5), (0.37, 0.5)), ((0.53, 0.5), (0.57, 0.5))]:
        arrow(ax, a, b)
    arrow(ax, (0.72, 0.55), (0.77, 0.79), c=PINK)
    arrow(ax, (0.875, 0.7), (0.875, 0.58), c=PINK, ls="--")
    arrow(ax, (0.875, 0.42), (0.875, 0.3), c=GREY, ls="--")
    ax.text(0.885, 0.635, "busy / 429 / empty", fontsize=7, color=PINK)
    ax.text(0.885, 0.355, "all failed", fontsize=7, color=GREY)
    box(ax, 0.37, 0.05, 0.35, 0.18, "Reply shown with its source label\n(\"AI · gemini-3.5-flash\" or \"rule-based\")", fc="#eef6f3", ec=GREEN)
    arrow(ax, (0.775, 0.72), (0.68, 0.23), c=GREEN)
    save(fig, "chat_flow")


def marketplace_flow():
    fig, ax = canvas(10, 4.8)
    lanes = [("Farmer", 0.72), ("Platform", 0.42), ("Buyer / seller", 0.12)]
    for n, y in lanes:
        ax.add_patch(FancyBboxPatch((0, y), 1, 0.26, boxstyle="round,pad=0,rounding_size=0.01", fc="#f6f8f9", ec="#dde3e7"))
        ax.text(0.01, y + 0.13, n, rotation=90, va="center", fontsize=9, fontweight="bold", color="#5d6b75")
    box(ax, 0.06, 0.77, 0.14, 0.16, "Choose crop,\nqty, mandi", fc="white")
    box(ax, 0.06, 0.47, 0.14, 0.16, "AI suggests price\n(7-day forecast\n+ advice)", fc="#fdf6e7", ec=AMBER)
    box(ax, 0.25, 0.77, 0.14, 0.16, "Post listing\n(optional grade\nfrom photo)", fc="white")
    box(ax, 0.25, 0.17, 0.14, 0.16, "Browse open\nlistings, place bid", fc="white", ec=BLUE)
    box(ax, 0.44, 0.47, 0.14, 0.16, "Notify farmer\nof new bid", fc="#fdf6e7", ec=AMBER)
    box(ax, 0.63, 0.77, 0.14, 0.16, "Compare bids,\naccept best", fc="white")
    box(ax, 0.63, 0.47, 0.16, 0.16, "Create batch\nTOM-xxxx, QR code,\nfirst hash event", fc="#fdf6e7", ec=AMBER)
    box(ax, 0.83, 0.47, 0.15, 0.16, "Close listing,\nreject other bids,\nnotify all", fc="#fdf6e7", ec=AMBER)
    box(ax, 0.83, 0.17, 0.15, 0.16, "Log handoffs:\ntransit, retailer,\nsold (hash-chained)", fc="white", ec=BLUE)
    for a, b in [((0.13, 0.77), (0.13, 0.63)), ((0.2, 0.55), (0.25, 0.8)), ((0.32, 0.77), (0.32, 0.33)),
                 ((0.39, 0.25), (0.47, 0.47)), ((0.58, 0.55), (0.66, 0.77)), ((0.7, 0.77), (0.71, 0.63)),
                 ((0.79, 0.55), (0.83, 0.55)), ((0.905, 0.47), (0.905, 0.33))]:
        arrow(ax, a, b)
    save(fig, "marketplace_flow")


def hash_chain():
    fig, ax = canvas(10, 2.8)
    stages = ["Farm", "Collection\ncentre", "Wholesaler", "In transit", "Retailer"]
    for i, s in enumerate(stages):
        x = 0.01 + i * 0.2
        box(ax, x, 0.2, 0.17, 0.62, "", fc="white", ec=GREEN)
        ax.text(x + 0.085, 0.73, s.replace("\n", " "), ha="center", fontsize=9, fontweight="bold", color=GREEN)
        ax.text(x + 0.012, 0.6, f"seq: {i+1}\nactor, place, time\ntemp, humidity\nprev: {'0000…' if i == 0 else 'a3f9…' if i == 1 else '7c21…' if i == 2 else 'e04b…' if i == 3 else '19dd…'}",
                fontsize=7.3, va="top", color=DARK, linespacing=1.4)
        h = ["a3f9…", "7c21…", "e04b…", "19dd…", "b85e…"][i]
        ax.text(x + 0.012, 0.27, f"hash: {h}", fontsize=7.5, color=PINK, fontweight="bold")
        if i < 4:
            arrow(ax, (x + 0.17, 0.3), (x + 0.2, 0.4), c=PINK)
    ax.text(0.01, 0.93, "hash = SHA-256(prev_hash + stage + location + actor + time + readings). Editing any old event breaks every hash after it.",
            fontsize=8.5, color=DARK)
    save(fig, "hash_chain")


def er_diagram():
    fig, ax = canvas(10, 4.6)
    tables = {
        "users": (0.02, 0.55, ["id (PK)", "role", "created"]),
        "listings": (0.27, 0.55, ["id (PK)", "farmer_id → users", "crop, qty, market", "ask_price, grade", "status, created"]),
        "bids": (0.52, 0.55, ["id (PK)", "listing_id → listings", "bidder_id → users", "price, status"]),
        "batches": (0.27, 0.03, ["code (PK)", "listing_id → listings", "farmer_id, buyer_id", "crop, qty, created"]),
        "events": (0.52, 0.03, ["id (PK)", "batch_code → batches", "seq, stage, location", "actor, temp, humidity", "prev_hash, hash"]),
        "alerts": (0.77, 0.55, ["id (PK)", "user_id → users", "crop, market", "direction, target"]),
        "notifications": (0.77, 0.03, ["id (PK)", "user_id → users", "msg, ts, seen"]),
    }
    for n, (x, y, cols) in tables.items():
        h = 0.08 + 0.055 * len(cols)
        ax.add_patch(FancyBboxPatch((x, y), 0.21, h, boxstyle="round,pad=0,rounding_size=0.01", fc="white", ec=BLUE, lw=1.2))
        ax.add_patch(FancyBboxPatch((x, y + h - 0.075), 0.21, 0.075, boxstyle="round,pad=0,rounding_size=0.01", fc=BLUE, ec=BLUE))
        ax.text(x + 0.105, y + h - 0.0375, n, ha="center", va="center", color="white", fontweight="bold", fontsize=9)
        for k, c in enumerate(cols):
            ax.text(x + 0.01, y + h - 0.11 - k * 0.055, c, fontsize=7.6, color=DARK, va="center")
    for a, b in [((0.23, 0.7), (0.27, 0.7)), ((0.48, 0.7), (0.52, 0.7)), ((0.375, 0.55), (0.375, 0.33)),
                 ((0.48, 0.15), (0.52, 0.15)), ((0.73, 0.7), (0.77, 0.7))]:
        arrow(ax, a, b, c=BLUE, style="-")
    save(fig, "er_diagram")


def scale_arch():
    fig, ax = canvas(10, 5.4)
    box(ax, 0.01, 0.78, 0.18, 0.16, "Android / iOS PWA\nWhatsApp bot\nIVR voice (Tamil)", fc="white", ec=DARK, fs=8)
    box(ax, 0.24, 0.78, 0.16, 0.16, "CDN + WAF\n(static assets)", fc="white", ec=GREY, fs=8)
    box(ax, 0.45, 0.78, 0.18, 0.16, "API gateway\nOTP auth · rate limits", fc="white", ec=GREY, fs=8)
    for i, t in enumerate(["Market service", "Forecast service", "Trace service", "AI chat service", "Payments / escrow"]):
        box(ax, 0.02 + i * 0.196, 0.52, 0.17, 0.13, t + "\n(container, autoscaled)", fc="#fdf6e7", ec=AMBER, fs=7.8)
    box(ax, 0.02, 0.27, 0.22, 0.14, "PostgreSQL + PostGIS\n(read replicas)", fc="white", ec=BLUE, fs=8)
    box(ax, 0.27, 0.27, 0.17, 0.14, "Redis cache\nforecasts, sessions", fc="white", ec=BLUE, fs=8)
    box(ax, 0.47, 0.27, 0.17, 0.14, "Kafka / PubSub\nevent stream", fc="white", ec=BLUE, fs=8)
    box(ax, 0.67, 0.27, 0.15, 0.14, "Object store\nphotos, QR", fc="white", ec=BLUE, fs=8)
    box(ax, 0.85, 0.27, 0.14, 0.14, "Permissioned\nledger anchor\n(daily root hash)", fc="white", ec=BLUE, fs=7.5)
    box(ax, 0.02, 0.03, 0.3, 0.15, "Nightly ingestion: Agmarknet / e-NAM API,\nIMD weather, satellite NDVI", fc="#eef2f9", ec=BLUE, fs=7.8)
    box(ax, 0.36, 0.03, 0.3, 0.15, "ML platform: feature store, retrain weekly,\nmodel registry, drift monitoring", fc="#eef2f9", ec=GREEN, fs=7.8)
    box(ax, 0.7, 0.03, 0.29, 0.15, "Observability: logs, metrics, alerts,\nper-model accuracy dashboard", fc="#eef2f9", ec=GREY, fs=7.8)
    arrow(ax, (0.19, 0.86), (0.24, 0.86)); arrow(ax, (0.4, 0.86), (0.45, 0.86))
    for i in range(5):
        arrow(ax, (0.54, 0.78), (0.105 + i * 0.196, 0.65), c=GREY)
    arrow(ax, (0.3, 0.52), (0.3, 0.41), c=BLUE); arrow(ax, (0.5, 0.52), (0.55, 0.41), c=BLUE)
    arrow(ax, (0.51, 0.18), (0.5, 0.27), c=GREEN); arrow(ax, (0.17, 0.18), (0.13, 0.27), c=BLUE)
    save(fig, "scale_arch")


def user_journey():
    fig, ax = canvas(10, 2.5)
    steps = ["Harvest\nready", "Check forecast\n& advice", "Pick best\nmandi", "List with\nAI price", "Accept\nbest bid",
             "Batch + QR\ncreated", "Track to\nretailer", "Consumer\nscans QR"]
    for i, s in enumerate(steps):
        x = 0.005 + i * 0.125
        c = [GREEN, AMBER, AMBER, BLUE, BLUE, PINK, PINK, DARK][i]
        ax.add_patch(plt.Circle((x + 0.055, 0.68), 0.06, color=c, transform=ax.transData))
        ax.text(x + 0.055, 0.68, str(i + 1), ha="center", va="center", color="white", fontweight="bold", fontsize=11)
        ax.text(x + 0.055, 0.3, s, ha="center", va="center", fontsize=8.5, color=DARK)
        if i:
            arrow(ax, (x - 0.06, 0.68), (x - 0.005, 0.68), c=GREY)
    ax.set_aspect("auto")
    save(fig, "user_journey")


def problem_tree():
    fig, ax = canvas(10, 3.6)
    box(ax, 0.33, 0.78, 0.34, 0.17, "Farmers earn a small share of\nwhat consumers pay, and lose produce", fc=PINK, ec=PINK, tc="white", bold=True, fs=9)
    causes = [("No price visibility", "sell on the day of\nharvest at any price"),
              ("Many middlemen", "4–6 hands between\nfarm and shop"),
              ("Poor logistics", "nearest mandi, not\nthe best-paying one"),
              ("Post-harvest loss", "no cold chain, no\nspoilage warnings"),
              ("No trust / trace", "buyers can't verify\norigin or quality")]
    for i, (t, d) in enumerate(causes):
        x = 0.01 + i * 0.2
        box(ax, x, 0.42, 0.18, 0.15, t, fc="white", ec=PINK, bold=True, fs=8.5)
        box(ax, x, 0.08, 0.18, 0.24, d, fc="#fbe9ee", ec="none", fs=8)
        arrow(ax, (x + 0.09, 0.57), (0.5, 0.78), c=PINK)
        arrow(ax, (x + 0.09, 0.32), (x + 0.09, 0.42), c=GREY, style="-")
    save(fig, "problem_tree")


if __name__ == "__main__":
    for fn in [price_history, seasonality, arrivals_vs_price, distribution, model_compare, mae_rmse, forecast_example,
               mandi_rank, hold_curve, shelf_curve, demand_chart, spoil_metrics, consumer_rupee, market_funnel,
               revenue_projection, revenue_mix, roadmap, architecture, ml_pipeline, recursive, chat_flow, marketplace_flow,
               hash_chain, er_diagram, scale_arch, user_journey, problem_tree, horizon_error]:
        try:
            fn()
            print("ok", fn.__name__)
        except Exception as e:
            print("FAIL", fn.__name__, repr(e))
