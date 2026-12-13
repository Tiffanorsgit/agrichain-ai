"""Downloads real daily mandi prices (Agmarknet, via the official data.gov.in OGD API).

Dataset: "Variety-wise Daily Market Prices Data of Commodity" (resource 35985678-0d79-46b4-9ed6-6f13308a1d24),
filtered to Tamil Nadu and the project's five crops. Needs a free personal API key from data.gov.in
(My Account -> API key), read from the DATA_GOV_IN_API_KEY environment variable or agrichain/.env.

Usage:  python fetch_real_data.py            (resumable: re-run to continue after an interruption)
Writes data/raw/<crop>.csv with every record; data_gen.py then cleans them into data/agmarknet_real.csv.
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
RESOURCE = "35985678-0d79-46b4-9ed6-6f13308a1d24"
URL = f"https://api.data.gov.in/resource/{RESOURCE}"
CROPS = {"Tomato": ["Tomato"], "Onion": ["Onion"], "Potato": ["Potato"], "Brinjal": ["Brinjal"],
         "Banana": ["Banana"]}  # "Banana - Green" is raw plantain, a different product
FIELDS = ["Arrival_Date", "State", "District", "Market", "Commodity", "Variety", "Grade",
          "Min_Price", "Max_Price", "Modal_Price"]
LIMIT = int(os.environ.get("DATA_GOV_IN_LIMIT", "1000"))


def api_key():
    key = os.environ.get("DATA_GOV_IN_API_KEY", "").strip().strip("<>")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DATA_GOV_IN_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'").strip("<>").strip()
    if not key:
        sys.exit("Add DATA_GOV_IN_API_KEY=<your key> to agrichain/.env (free key: data.gov.in -> My Account).")
    return key


def get(params, tries=6):
    q = urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            req = urllib.request.Request(f"{URL}?{q}", headers={"User-Agent": "agrichain-student-project"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            wait = 30 * (i + 1) if e.code == 429 else 5 * (i + 1)
            print(f"    HTTP {e.code}, retrying in {wait}s", flush=True)
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"    {type(e).__name__}, retrying", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError("data.gov.in did not answer after several tries")


def fetch(crop, name, key):
    out = RAW / f"{crop}__{name.replace(' ', '_')}.csv"
    state = RAW / f"{out.stem}.offset"
    offset = int(state.read_text()) if state.exists() else 0
    base = {"api-key": key, "format": "json", "limit": LIMIT,
            "filters[State]": "Tamil Nadu", "filters[Commodity]": name}
    total = get({**base, "limit": 1, "offset": 0}).get("total", 0)
    print(f"{name}: {total:,} records (starting at {offset:,})", flush=True)
    mode = "a" if offset else "w"
    with out.open(mode, newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if not offset:
            w.writeheader()
        while offset < total:
            recs = get({**base, "offset": offset}).get("records", [])
            if not recs:
                break
            w.writerows(recs)
            f.flush()
            offset += len(recs)
            state.write_text(str(offset))
            print(f"  {offset:,}/{total:,}", flush=True)
            time.sleep(0.4)
    return out


if __name__ == "__main__":
    k = api_key()
    probe = get({"api-key": k, "format": "json", "limit": LIMIT, "offset": 0,
                 "filters[State]": "Tamil Nadu", "filters[Commodity]": "Tomato"})
    if len(probe.get("records", [])) < min(LIMIT, 50):
        sys.exit("This key returns only a few records per request (the public test key does that). "
                 "Use your own key from data.gov.in -> My Account.")
    for crop, names in CROPS.items():
        for n in names:
            fetch(crop, n, k)
    print("done ->", RAW)
