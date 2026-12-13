"""Trains and evaluates every Agrichain model, saving them to models/.

  1. Price forecasting  - Naive vs Moving avg vs Linear Regression vs Random Forest vs
                          Gradient Boosting; best model by 7-day RMSE is saved.
  2. Demand forecasting - monthly arrivals, Seasonal naive vs Gradient Boosting.
  3. Spoilage risk      - Gradient Boosting classifier on transit sensor readings.
"""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (GradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestRegressor)
from sklearn.linear_model import LinearRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

import data_gen
from ml_core import (PRICE_FEATURES, forecast_many, price_training_frame, shelf_life_hours,
                     spoilage_features)

ROOT = Path(__file__).parent
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)
TEST_DAYS = 120


def scores(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return {"MAE": round(float(np.mean(np.abs(y - p))), 1),
            "RMSE": round(float(np.sqrt(np.mean((y - p) ** 2))), 1),
            "MAPE": round(float(np.mean(np.abs(y - p) / y) * 100), 2)}


def train_price(df, crop_codes, market_codes):
    print("\n== Price forecasting ==")
    feats = price_training_frame(df, crop_codes, market_codes)
    cutoff = feats["date"].max() - pd.Timedelta(days=TEST_DAYS)
    tr, te = feats[feats.date <= cutoff], feats[feats.date > cutoff]
    candidates = {
        "Naive (yesterday)": "naive",
        "Moving average (7d)": "ma7",
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=120, max_depth=14, min_samples_leaf=5,
                                               n_jobs=-1, random_state=0),
        "Gradient Boosting": HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05,
                                                           random_state=0),
    }
    # series histories for 7-day recursive evaluation, origins every 7 days in the test window
    series = {k: g.sort_values("Arrival_Date") for k, g in df.groupby(["Commodity", "Market"])}
    origins = pd.date_range(cutoff + pd.Timedelta(days=1), feats.date.max() - pd.Timedelta(days=7), freq="7D")
    results, best, best_rmse = {}, None, 1e18
    for name, m in candidates.items():
        if not isinstance(m, str):
            m.fit(tr[PRICE_FEATURES], tr["target"])
            one = te["prev_price"] * np.exp(m.predict(te[PRICE_FEATURES]))
        elif m == "naive":
            one = te["prev_price"]
        else:
            one = te["prev_price"] * np.exp(te["rm7"])
        ys, ps = [], []
        for o in origins:
            hists, crops, mkts, actual = [], [], [], []
            for (crop, mkt), g in series.items():
                past = g[g.Arrival_Date < o]["Modal_Price"].values[-60:]
                fut = g[(g.Arrival_Date >= o) & (g.Arrival_Date < o + pd.Timedelta(days=7))]["Modal_Price"].values
                if len(past) >= 30 and len(fut) == 7:
                    hists.append(past); crops.append(crop_codes[crop]); mkts.append(market_codes[mkt]); actual.append(fut)
            pred = forecast_many(m, hists, [o] * len(hists), 7, crops, mkts)
            ys.append(np.array(actual).ravel()); ps.append(pred.ravel())
        r = {"1-day": scores(te["price"], one), "7-day": scores(np.concatenate(ys), np.concatenate(ps))}
        results[name] = r
        print(f"{name:22s} 1-day {r['1-day']}  7-day {r['7-day']}")
        if not isinstance(m, str) and r["7-day"]["RMSE"] < best_rmse:
            best, best_rmse, best_name = m, r["7-day"]["RMSE"], name
    # refit best model on all data before saving
    best.fit(feats[PRICE_FEATURES], feats["target"])
    joblib.dump(best, MODELS / "price_model.joblib")
    print(f"Saved best price model: {best_name}")
    return {"results": results, "best": best_name, "test_days": TEST_DAYS,
            "train_rows": int(len(tr)), "test_rows": int(len(te))}


def demand_frame(df, crop_codes, market_codes):
    m = (df.assign(month=pd.to_datetime(df.Arrival_Date).dt.to_period("M"))
           .groupby(["Commodity", "Market", "month"])["Arrivals_Tonnes"].sum().reset_index())
    m = m.sort_values(["Commodity", "Market", "month"])
    g = m.groupby(["Commodity", "Market"])["Arrivals_Tonnes"]
    for k in (1, 2, 3, 12):
        m[f"a{k}"] = np.log1p(g.shift(k))
    mo = m["month"].dt.month
    m["m_sin"], m["m_cos"] = np.sin(2 * np.pi * mo / 12), np.cos(2 * np.pi * mo / 12)
    m["crop"] = m.Commodity.map(crop_codes)
    m["market"] = m.Market.map(market_codes)
    m["target"] = np.log1p(m["Arrivals_Tonnes"])
    return m


DEMAND_FEATURES = ["a1", "a2", "a3", "a12", "m_sin", "m_cos", "crop", "market"]


def train_demand(df, crop_codes, market_codes):
    print("\n== Demand (arrivals) forecasting ==")
    m = demand_frame(df, crop_codes, market_codes)
    m = m[m["month"] < m["month"].max()].dropna()  # drop incomplete last month
    cut = m["month"].max() - 6
    tr, te = m[m.month <= cut], m[m.month > cut]
    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)
    model.fit(tr[DEMAND_FEATURES], tr["target"])
    res = {"Seasonal naive (last year)": scores(te.Arrivals_Tonnes, np.expm1(te.a12)),
           "Gradient Boosting": scores(te.Arrivals_Tonnes, np.expm1(model.predict(te[DEMAND_FEATURES])))}
    for k, v in res.items():
        print(f"{k:28s} {v}")
    model.fit(m[DEMAND_FEATURES], m["target"])
    joblib.dump(model, MODELS / "demand_model.joblib")
    return {"results": res, "best": "Gradient Boosting", "test_months": 6}


def train_spoilage(crop_codes):
    print("\n== Spoilage risk ==")
    rng = np.random.default_rng(1)
    n = 20000
    crops = rng.choice(list(crop_codes), n)
    temp = rng.uniform(5, 42, n)
    hum = rng.uniform(30, 100, n)
    hours = rng.uniform(0, 300, n)
    life = np.array([shelf_life_hours(c, t, h) for c, t, h in zip(crops, temp, hum)])
    label = (hours > life * rng.lognormal(0, 0.25, n)).astype(int)  # biological variability
    X = np.array([spoilage_features(crop_codes[c], t, h, hr) for c, t, h, hr in zip(crops, temp, hum, hours)])
    Xtr, Xte, ytr, yte = train_test_split(X, label, test_size=0.2, random_state=0, stratify=label)
    model = GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=0).fit(Xtr, ytr)
    p = model.predict_proba(Xte)[:, 1]
    res = {"Accuracy": round(accuracy_score(yte, p > 0.5), 3), "F1": round(f1_score(yte, p > 0.5), 3),
           "ROC_AUC": round(roc_auc_score(yte, p), 3)}
    print(res)
    joblib.dump(model, MODELS / "spoilage_model.joblib")
    return {"results": {"Gradient Boosting": res}, "samples": n}


def main():
    df = data_gen.build()
    df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"])
    crop_codes = {c: i for i, c in enumerate(sorted(df.Commodity.unique()))}
    market_codes = {m: i for i, m in enumerate(sorted(df.Market.unique()))}
    metrics = {
        "data": {"rows": int(len(df)), "from": str(df.Arrival_Date.min().date()),
                 "to": str(df.Arrival_Date.max().date()), "crops": len(crop_codes), "markets": len(market_codes),
                 "source": "real Agmarknet" if data_gen.REAL.exists() else "simulated (Agmarknet format)"},
        "price": train_price(df, crop_codes, market_codes),
        "demand": train_demand(df, crop_codes, market_codes),
        "spoilage": train_spoilage(crop_codes),
    }
    (MODELS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (MODELS / "meta.json").write_text(json.dumps({"crops": crop_codes, "markets": market_codes}, indent=2))
    print("\nAll models saved to", MODELS)


if __name__ == "__main__":
    main()
