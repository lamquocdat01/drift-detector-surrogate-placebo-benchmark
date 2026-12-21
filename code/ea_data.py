"""E-A extension: build the community streams used in specs/EA_SPEC_EN.md section 2.

Reads the raw UCI files from $H15_EA_DATA/raw (default <repository>/data/streams_EA/raw) and writes
$H15_EA_DATA/prepared/<stream>.npz with
  feats : object array of feature dicts (one per hour, chronological, complete days only)
  y     : int8 class labels
  day   : calendar date (YYYY-MM-DD) of each row
No learner or detector is run here.
"""
import os, sys, json, hashlib
import numpy as np
import pandas as pd

DATA = os.environ.get("H15_EA_DATA", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "streams_EA"))
RAW = os.path.join(DATA, "raw"); OUT = os.path.join(DATA, "prepared")
STREAMS = ("PM25", "BIKE", "METRO")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def _complete(df, daycol, hourcol):
    """Keep days that have exactly the 24 hours 0..23 once each, with a label present."""
    g = df.groupby(daycol)[hourcol].agg(lambda s: sorted(s.tolist()) == list(range(24)))
    keep = set(g[g].index)
    out = df[df[daycol].isin(keep)].sort_values([daycol, hourcol]).reset_index(drop=True)
    return out


def _onehot(name, value, cats):
    """Categorical feature as 0/1 indicators (the native Hoeffding tree of river 0.27 takes numbers only)."""
    return {f"{name}={c}": float(value == c) for c in cats}


def pm25():
    df = pd.read_csv(os.path.join(RAW, "beijing_pm25.csv"))
    df["date"] = pd.to_datetime(df[["year", "month", "day"]]).dt.strftime("%Y-%m-%d")
    df = df[df["pm2.5"].notna()]
    df = _complete(df, "date", "hour")
    y = (df["pm2.5"] > 75).astype(np.int8).to_numpy()
    cols = ["hour", "DEWP", "TEMP", "PRES", "cbwd", "Iws", "Is", "Ir"]
    cats = sorted(df["cbwd"].astype(str).unique())
    feats = [dict({c: float(r[c]) for c in cols if c != "cbwd"}, **_onehot("cbwd", str(r["cbwd"]), cats)) for _, r in df.iterrows()]
    return feats, y, df["date"].to_numpy()


def bike():
    df = pd.read_csv(os.path.join(RAW, "bike_sharing.csv"))
    df = _complete(df, "dteday", "hr")
    thr = float(np.median(pd.read_csv(os.path.join(RAW, "bike_sharing.csv"))["cnt"]))
    y = (df["cnt"] > thr).astype(np.int8).to_numpy()
    cols = ["hr", "holiday", "weekday", "workingday", "weathersit", "temp", "atemp", "hum", "windspeed"]
    feats = [{c: float(r[c]) for c in cols} for _, r in df.iterrows()]
    return feats, y, df["dteday"].to_numpy()


def metro():
    raw = pd.read_csv(os.path.join(RAW, "metro_traffic.csv"))
    raw["dt"] = pd.to_datetime(raw["date_time"])
    df = raw.drop_duplicates("dt", keep="first").copy()
    df["date"] = df["dt"].dt.strftime("%Y-%m-%d"); df["hour"] = df["dt"].dt.hour
    # the holiday label is recorded only on the midnight row of a holiday: spread it to the whole date
    hol = set(df.loc[df["holiday"].notna() & (df["holiday"].astype(str) != "None"), "date"])
    df["is_holiday"] = df["date"].isin(hol).astype(float); df["weekday"] = df["dt"].dt.weekday.astype(float)
    df = _complete(df, "date", "hour")
    thr = float(np.median(raw.drop_duplicates("dt", keep="first")["traffic_volume"]))
    y = (df["traffic_volume"] > thr).astype(np.int8).to_numpy()
    num = ["hour", "is_holiday", "weekday", "temp", "rain_1h", "snow_1h", "clouds_all"]
    cats = sorted(df["weather_main"].astype(str).unique())
    feats = [dict({c: float(r[c]) for c in num}, **_onehot("weather_main", str(r["weather_main"]), cats)) for _, r in df.iterrows()]
    return feats, y, df["date"].to_numpy()


BUILD = {"PM25": pm25, "BIKE": bike, "METRO": metro}
RAWFILE = {"PM25": "beijing_pm25.csv", "BIKE": "bike_sharing.csv", "METRO": "metro_traffic.csv"}


def load(stream):
    z = np.load(os.path.join(OUT, f"{stream}.npz"), allow_pickle=True)
    return list(z["feats"]), z["y"].astype(np.int8), z["day"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    missing = [f for f in RAWFILE.values() if not os.path.exists(os.path.join(RAW, f))]
    if missing:
        sys.exit(f"STOP: raw UCI file(s) not found in {RAW}: {', '.join(missing)}. See the section 'Extension' of README.md for the download addresses.")
    os.makedirs(OUT, exist_ok=True); info = {}
    for s in STREAMS:
        f, y, d = BUILD[s]()
        assert len(f) % 24 == 0 and len(f) == len(y) == len(d)
        np.savez_compressed(os.path.join(OUT, f"{s}.npz"), feats=np.array(f, dtype=object), y=y, day=d)
        info[s] = {"raw_file": RAWFILE[s], "raw_sha256": sha(os.path.join(RAW, RAWFILE[s])), "rows": len(y),
                   "complete_days": len(y) // 24, "first_day": str(d[0]), "last_day": str(d[-1]),
                   "positive_share": round(float(y.mean()), 4)}
        print(s, info[s], flush=True)
    json.dump(info, open(os.path.join(OUT, "prepared_info.json"), "w"), indent=1)
