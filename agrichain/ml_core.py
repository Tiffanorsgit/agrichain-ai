"""Feature engineering + forecasting helpers shared by train.py and the web app."""
import numpy as np
import pandas as pd

LAGS = [2, 3, 7, 14, 30]
PRICE_FEATURES = [f"l{k}" for k in LAGS] + ["rm7", "rm30", "doy_sin", "doy_cos", "weekday", "crop", "market"]

# shelf life in hours at 25°C / 65% RH (used for the spoilage label + remaining-life estimate)
SHELF_HOURS = {"Tomato": 120, "Onion": 720, "Potato": 900, "Brinjal": 96, "Banana": 96}


def _row(hist: np.ndarray, date: pd.Timestamp, crop: int, market: int) -> list:
    """Features for predicting the price on `date` given past prices `hist` (oldest→newest)."""
    lh = np.log(hist)
    last = lh[-1]
    doy = date.dayofyear
    return [lh[-k] - last for k in LAGS] + [
        np.log(hist[-7:].mean()) - last,
        np.log(hist[-30:].mean()) - last,
        np.sin(2 * np.pi * doy / 365.25),
        np.cos(2 * np.pi * doy / 365.25),
        date.weekday(), crop, market,
    ]


def price_training_frame(df: pd.DataFrame, crop_codes: dict, market_codes: dict) -> pd.DataFrame:
    """One row per (series, day): features + target = log(price_t) - log(price_{t-1})."""
    out = []
    for (crop, mkt), g in df.groupby(["Commodity", "Market"]):
        g = g.sort_values("Arrival_Date")
        p = g["Modal_Price"].astype(float).values
        lp = np.log(p)
        d = pd.to_datetime(g["Arrival_Date"]).reset_index(drop=True)
        f = pd.DataFrame({"date": d, "Commodity": crop, "Market": mkt, "price": p})
        prev = pd.Series(lp).shift(1)
        for k in LAGS:
            f[f"l{k}"] = pd.Series(lp).shift(k) - prev
        f["rm7"] = np.log(pd.Series(p).shift(1).rolling(7).mean()) - prev
        f["rm30"] = np.log(pd.Series(p).shift(1).rolling(30).mean()) - prev
        f["doy_sin"] = np.sin(2 * np.pi * d.dt.dayofyear / 365.25)
        f["doy_cos"] = np.cos(2 * np.pi * d.dt.dayofyear / 365.25)
        f["weekday"] = d.dt.weekday
        f["crop"] = crop_codes[crop]
        f["market"] = market_codes[mkt]
        f["target"] = lp - prev
        f["prev_price"] = np.exp(prev)
        out.append(f.dropna())
    return pd.concat(out, ignore_index=True)


def forecast_many(model, hists, start_dates, days, crops, markets):
    """Recursive multi-step forecast for many series at once. Returns array (n_series, days)."""
    hists = [np.asarray(h, dtype=float).copy() for h in hists]
    preds = np.zeros((len(hists), days))
    for step in range(days):
        dates = [s + pd.Timedelta(days=step) for s in start_dates]
        X = np.array([_row(h, dt, c, m) for h, dt, c, m in zip(hists, dates, crops, markets)])
        if model == "naive":
            delta = np.zeros(len(hists))
        elif model == "ma7":
            delta = X[:, 5]  # rm7 feature
        else:
            delta = model.predict(pd.DataFrame(X, columns=PRICE_FEATURES))
        nxt = np.array([h[-1] for h in hists]) * np.exp(delta)
        preds[:, step] = nxt
        hists = [np.append(h, v) for h, v in zip(hists, nxt)]
    return preds


def spoilage_features(crop_code: int, temp: float, humidity: float, hours: float) -> list:
    return [crop_code, temp, humidity, hours]


def shelf_life_hours(crop: str, temp: float, humidity: float) -> float:
    """Q10 rule: every +10°C halves shelf life; humidity far from 85-95% shortens it."""
    base = SHELF_HOURS.get(crop, 120)
    hum_factor = 1 - min(abs(humidity - 90), 50) / 100
    return base * 2 ** ((25 - temp) / 10) * hum_factor


def seasonal_ratios(s: pd.Series, origin: pd.Timestamp, horizon: int = 3, years=(1, 2)) -> list:
    """Expected price ratio for each of the next `horizon` months vs the last 30 days.

    For each past year y the ratio is (mean price in month m+k, y years ago) / (mean price in the
    30 days before origin, y years ago); the ratios of the available years are averaged. 1.0 when
    there is no history. `s` is a daily price series indexed by date.
    """
    months = s.index.to_period("M")
    out = []
    for k in range(1, horizon + 1):
        rs = []
        for y in years:
            then = origin - pd.DateOffset(years=y)
            base = s[(s.index >= then - pd.Timedelta(days=30)) & (s.index < then)]
            tgt = s[months == (then + pd.DateOffset(months=k)).to_period("M")]
            if len(base) >= 25 and len(tgt) >= 25:  # only years with (nearly) full data in both windows
                rs.append(tgt.mean() / base.mean())
        out.append(float(np.mean(rs)) if rs else 1.0)
    return out
