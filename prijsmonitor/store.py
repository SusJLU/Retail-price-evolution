"""Opslag van de weekdata: data/weekly/<jaar>-W<week>.csv.gz, één regel per winkel per SKU per week."""
import pathlib

import pandas as pd

from prijsmonitor.common import RAW_FIELDS

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEEKLY = ROOT / "data" / "weekly"


def write_week(week, rows, source_note=None):
    WEEKLY.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    for c in RAW_FIELDS:
        if c not in df.columns:
            df[c] = None
    df["week"] = week
    df = df[RAW_FIELDS]
    df = df.drop_duplicates(subset=["store", "sku"], keep="first")
    path = WEEKLY / f"{week}.csv.gz"
    if path.exists():  # winkels die al in het bestand stonden en nu niet zijn aangeleverd: behouden
        old = pd.read_csv(path, dtype={"sku": str})
        old = old[~old["store"].isin(df["store"].unique())]
        df = pd.concat([old, df], ignore_index=True)
    df.sort_values(["store", "sku"]).to_csv(path, index=False, compression="gzip")
    return path, df.groupby("store").size().to_dict()


def read_all():
    frames = []
    for p in sorted(WEEKLY.glob("*.csv.gz")):
        frames.append(pd.read_csv(p, dtype={"sku": str, "week": str}))
    if not frames:
        return pd.DataFrame(columns=RAW_FIELDS)
    return pd.concat(frames, ignore_index=True)


def weeks():
    return sorted(p.name.split(".")[0] for p in WEEKLY.glob("*.csv.gz"))
