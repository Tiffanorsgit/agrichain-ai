"""Builds the mandi price dataset used for training.

If data/agmarknet_real.csv exists (an export from agmarknet.gov.in / data.gov.in with
columns Market, Commodity, Arrival_Date, Min_Price, Max_Price, Modal_Price and
optionally Arrivals_Tonnes) it is cleaned and used. Otherwise a realistic dataset is
simulated in the same Agmarknet format: yearly seasonality, monsoon supply shocks,
festival demand, random price spikes, market premiums and arrival quantities.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
OUT = DATA / "mandi_prices.csv"
REAL = DATA / "agmarknet_real.csv"

MARKETS = {  # name: (district, lat, lon, price premium)
    "Koyambedu": ("Chennai", 13.069, 80.191, 1.08),
    "Salem": ("Salem", 11.664, 78.146, 0.99),
    "Erode": ("Erode", 11.341, 77.717, 0.98),
    "Coimbatore": ("Coimbatore", 11.017, 76.956, 1.03),
    "Madurai": ("Madurai", 9.925, 78.120, 1.01),
    "Trichy": ("Tiruchirappalli", 10.805, 78.687, 1.00),
    "Oddanchatram": ("Dindigul", 10.487, 77.749, 0.94),
    "Hosur": ("Krishnagiri", 12.740, 77.825, 0.96),
}
# base ₹/quintal, seasonal amplitude, peak day-of-year, volatility, base arrivals (tonnes/day)
CROPS = {
    "Tomato": (1800, 0.35, 200, 0.050, 120),
    "Onion": (2300, 0.25, 290, 0.035, 150),
    "Potato": (1700, 0.15, 330, 0.020, 110),
    "Brinjal": (2100, 0.20, 170, 0.040, 60),
    "Banana": (1600, 0.12, 100, 0.020, 80),
}
START, END = "2022-01-01", "2026-11-30"


def simulate(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(START, END, freq="D")
    doy = dates.dayofyear.values
    n = len(dates)
    rows = []
    for crop, (base, amp, peak, vol, arr_base) in CROPS.items():
        season = 1 + amp * np.cos(2 * np.pi * (doy - peak) / 365)
        monsoon = np.where((doy > 180) & (doy < 270), 1 + 0.10 * rng.random(), 1.0)
        festival = 1 + 0.08 * np.exp(-((doy - 300) ** 2) / 120) + 0.06 * np.exp(-((doy - 14) ** 2) / 40)
        trend = np.linspace(1.0, 1.0 + 0.06 * 5, n)  # ~6% inflation per year
        # AR(1) shared shock + rare spikes (supply crisis)
        shock = np.zeros(n)
        for i in range(1, n):
            shock[i] = 0.93 * shock[i - 1] + rng.normal(0, vol)
        spikes = np.zeros(n)
        for s in rng.choice(n - 60, size=3, replace=False):
            spikes[s:s + 50] += (0.5 if crop == "Tomato" else 0.25) * np.sin(np.linspace(0, np.pi, 50))
        national = base * season * monsoon * festival * trend * np.exp(shock + spikes)
        for mkt, (district, _, _, prem) in MARKETS.items():
            local = np.zeros(n)
            for i in range(1, n):
                local[i] = 0.8 * local[i - 1] + rng.normal(0, vol / 2)
            modal = national * prem * np.exp(local)
            weekday = pd.Series(dates).dt.weekday.values
            arrivals = arr_base * prem * (2 - season) * (1 / np.exp(shock)) * rng.uniform(0.8, 1.2, n)
            arrivals = np.where(weekday == 6, arrivals * 0.4, arrivals)  # Sunday low arrivals
            spread = rng.uniform(0.08, 0.18, n)
            rows.append(pd.DataFrame({
                "State": "Tamil Nadu", "District": district, "Market": mkt, "Commodity": crop,
                "Variety": "Local", "Arrival_Date": dates,
                "Min_Price": (modal * (1 - spread)).round(0), "Max_Price": (modal * (1 + spread)).round(0),
                "Modal_Price": modal.round(0), "Arrivals_Tonnes": arrivals.round(1),
            }))
    return pd.concat(rows, ignore_index=True)


def load_real() -> pd.DataFrame:
    df = pd.read_csv(REAL)
    df.columns = [c.strip().replace(" ", "_") for c in df.columns]
    df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"], dayfirst=True, errors="coerce")
    if "Arrivals_Tonnes" not in df:
        df["Arrivals_Tonnes"] = np.nan
    df = df.dropna(subset=["Arrival_Date", "Modal_Price"])
    return df


def build() -> pd.DataFrame:
    df = load_real() if REAL.exists() else simulate()
    df = df.sort_values(["Commodity", "Market", "Arrival_Date"]).reset_index(drop=True)
    df.to_csv(OUT, index=False)
    src = "real Agmarknet export" if REAL.exists() else "simulated Agmarknet-format data"
    print(f"Saved {len(df):,} rows from {src} -> {OUT}")
    return df


if __name__ == "__main__":
    build()
