"""Haalt de prijzen van deze week op bij alle bronnen en schrijft per winkel een ruwe snapshot:
data/raw/<jaar>-W<week>/<winkel>.json

Gebruik: python3 -m prijsmonitor.scrape [--only jumbo,aldi,dirk,plus,checkjebon]
"""
import argparse
import datetime
import json
import pathlib
import traceback

from prijsmonitor.common import iso_week, log
from prijsmonitor.scrapers import aldi, checkjebon, dirk, jumbo, plus

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = {"jumbo": jumbo.scrape, "aldi": aldi.scrape, "dirk": dirk.scrape, "dekamarkt": dirk.scrape_dekamarkt,
           "plus": plus.scrape,
           "checkjebon": checkjebon.scrape}


def write_snapshot(week, date, rows, meta, source_name):
    by_store = {}
    for r in rows:
        r.setdefault("week", week)
        r.setdefault("date", date)
        by_store.setdefault(r["store"], []).append(r)
    folder = ROOT / "data" / "raw" / week
    folder.mkdir(parents=True, exist_ok=True)
    for store, rs in by_store.items():
        fn = folder / (store.lower().replace(" ", "-") + ".json")
        fn.write_text(json.dumps({"week": week, "date": date, "store": store, "source": source_name,
                                  "meta": meta, "products": rs}, ensure_ascii=False, indent=0))
    return {s: len(v) for s, v in by_store.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(SOURCES))
    args = ap.parse_args()
    today = datetime.date.today()
    week = iso_week(today)
    status = {}
    for name in args.only.split(","):
        try:
            rows, meta = SOURCES[name]()
            status[name] = {"ok": bool(rows), "counts": write_snapshot(week, today.isoformat(), rows, meta, name)}
        except Exception as e:  # één bron mag de rest niet tegenhouden
            traceback.print_exc()
            status[name] = {"ok": False, "error": str(e)}
    runlog = ROOT / "data" / "raw" / week / "_run.json"
    runlog.parent.mkdir(parents=True, exist_ok=True)
    runlog.write_text(json.dumps({"week": week, "date": today.isoformat(), "sources": status}, indent=1))
    log(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
