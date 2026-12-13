"""Builds the mandi price dataset used for training.

Real data (default when present): data/raw/ holds the Tamil Nadu records downloaded by
fetch_real_data.py from the official Agmarknet feed on data.gov.in. prepare_real() cleans them
into data/agmarknet_real.csv: one daily price per crop and market, where each "market" is the
median of all reporting Uzhavar Sandhai / APMC markets in that district.

Fallback: if no real file exists, a realistic dataset is simulated in the same Agmarknet format
(yearly seasonality, monsoon supply shocks, festival demand, price spikes, market premiums).
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
OUT = DATA / "mandi_prices.csv"
REAL = DATA / "agmarknet_real.csv"
RAW = DATA / "raw"

SIM_MARKETS = {  # name: (district, lat, lon, price premium) - used only by the simulator
    "Koyambedu": ("Chennai", 13.069, 80.191, 1.08),
    "Salem": ("Salem", 11.664, 78.146, 0.99),
    "Erode": ("Erode", 11.341, 77.717, 0.98),
    "Coimbatore": ("Coimbatore", 11.017, 76.956, 1.03),
    "Madurai": ("Madurai", 9.925, 78.120, 1.01),
    "Trichy": ("Tiruchirappalli", 10.805, 78.687, 1.00),
    "Oddanchatram": ("Dindigul", 10.487, 77.749, 0.94),
    "Hosur": ("Krishnagiri", 12.740, 77.825, 0.96),
}
# Real markets: district name variants as spelled in the Agmarknet feed -> (district, lat, lon, premium)
REAL_DISTRICTS = {
    "Chengalpattu": (["Chengalpattu", "Chengalpet"], 12.692, 79.977),
    "Coimbatore": (["Coimbatore"], 11.017, 76.956),
    "Dindigul": (["Dindigul"], 10.364, 77.981),
    "Erode": (["Erode"], 11.341, 77.717),
    "Krishnagiri": (["Krishnagiri"], 12.519, 78.214),
    "Madurai": (["Madurai"], 9.925, 78.120),
    "Salem": (["Salem"], 11.664, 78.146),
    "Trichy": (["Thiruchirappalli", "Tiruchirappalli", "Trichy"], 10.805, 78.687),
}
REAL_MARKETS = {m: (d[0], la, lo, 1.0) for m, (d, la, lo) in REAL_DISTRICTS.items()}
MARKETS = REAL_MARKETS if REAL.exists() else SIM_MARKETS
REAL_FROM = "2024-06-18"  # the feed has dense daily Uzhavar Sandhai data from mid-2024 on
CROP_NAMES = {"Tomato": "Tomato", "Onion": "Onion", "Potato": "Potato", "Brinjal": "Brinjal",
              "Banana": "Banana"}  # ripe banana only; "Banana - Green" (plantain) is a different product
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
        for mkt, (district, _, _, prem) in SIM_MARKETS.items():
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


def prepare_real() -> pd.DataFrame:
    """Cleans data/raw/*.csv into one daily price per crop x district market."""
    raw = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(RAW.glob("*.csv"))], ignore_index=True)
    raw["Commodity"] = raw["Commodity"].map(CROP_NAMES)
    raw["Arrival_Date"] = pd.to_datetime(raw["Arrival_Date"], dayfirst=True, errors="coerce")
    for c in ("Min_Price", "Max_Price", "Modal_Price"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw = raw.dropna(subset=["Commodity", "Arrival_Date", "Modal_Price"])
    raw = raw[(raw.Arrival_Date >= REAL_FROM) & (raw.Modal_Price > 0)].drop_duplicates()
    # unit fix: from 18 Jun to 7 Jul 2024 the whole feed reported ₹/kg instead of ₹/quintal (about 100x lower)
    per_kg = raw.Modal_Price < raw.groupby("Commodity")["Modal_Price"].transform("median") / 20
    raw.loc[per_kg, ["Min_Price", "Max_Price", "Modal_Price"]] *= 100
    # drop data-entry errors: prices more than 3x away from that day's state-wide median for the crop
    med = raw.groupby(["Commodity", "Arrival_Date"])["Modal_Price"].transform("median")
    raw = raw[(raw.Modal_Price <= med * 3) & (raw.Modal_Price >= med / 3)]
    to_market = {v: m for m, (names, _, _) in REAL_DISTRICTS.items() for v in names}
    raw["Source_Market"] = raw["Market"]
    raw["Market"] = raw["District"].str.strip().map(to_market)
    raw = raw.dropna(subset=["Market"])
    day = (raw.groupby(["Commodity", "Market", "Arrival_Date"])
              .agg(Min_Price=("Min_Price", "median"), Max_Price=("Max_Price", "median"),
                   Modal_Price=("Modal_Price", "median"), Reporting_Markets=("Source_Market", "nunique"))
              .reset_index())
    last = day.Arrival_Date.max()
    out = []
    for (crop, mkt), g in day.groupby(["Commodity", "Market"]):
        g = g.set_index("Arrival_Date").reindex(pd.date_range(g.Arrival_Date.min(), last, freq="D"))
        g["Filled"] = g["Modal_Price"].isna()  # days with no report are interpolated from neighbours
        for c in ("Min_Price", "Max_Price", "Modal_Price"):
            g[c] = g[c].interpolate(limit_direction="both").round(0)
        g["Reporting_Markets"] = g["Reporting_Markets"].fillna(0).astype(int)
        g["Commodity"], g["Market"] = crop, mkt
        out.append(g.rename_axis("Arrival_Date").reset_index())
    df = pd.concat(out, ignore_index=True)
    df["State"], df["District"] = "Tamil Nadu", df.Market.map(lambda m: REAL_DISTRICTS[m][0][0])
    df["Variety"], df["Arrivals_Tonnes"] = "All", np.nan
    cols = ["State", "District", "Market", "Commodity", "Variety", "Arrival_Date", "Min_Price", "Max_Price",
            "Modal_Price", "Arrivals_Tonnes", "Reporting_Markets", "Filled"]
    df = df[cols].sort_values(["Commodity", "Market", "Arrival_Date"])
    df.to_csv(REAL, index=False, date_format="%Y-%m-%d")
    print(f"Real data: {len(raw):,} raw records -> {len(df):,} daily rows "
          f"({df.Filled.mean():.1%} interpolated), {df.Arrival_Date.min().date()} to {last.date()}")
    return df


def load_real() -> pd.DataFrame:
    df = pd.read_csv(REAL, parse_dates=["Arrival_Date"])
    if "Arrivals_Tonnes" not in df:
        df["Arrivals_Tonnes"] = np.nan
    return df.dropna(subset=["Arrival_Date", "Modal_Price"])


def build() -> pd.DataFrame:
    if RAW.exists() and any(RAW.glob("*.csv")):
        prepare_real()
    df = load_real() if REAL.exists() else simulate()
    df = df.sort_values(["Commodity", "Market", "Arrival_Date"]).reset_index(drop=True)
    df.to_csv(OUT, index=False)
    src = "real Agmarknet data (data.gov.in)" if REAL.exists() else "simulated Agmarknet-format data"
    print(f"Saved {len(df):,} rows from {src} -> {OUT}")
    return df


if __name__ == "__main__":
    build()
