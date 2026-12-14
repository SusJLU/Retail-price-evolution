"""Zet de ruwe snapshots van een week (data/raw/<week>/*.json) om naar data/weekly/<week>.csv.gz.
Van Checkjebon-ketens (volledig assortiment) bewaren we alleen wat als vlees in scope valt; van de eigen
scrapers (vleesafdelingen) alles, zodat een latere verruiming van de scope met terugwerkende kracht kan.

Gebruik: python3 -m prijsmonitor.ingest [<week>]
"""
import json
import pathlib
import sys

from prijsmonitor.common import iso_week, log
from prijsmonitor.store import write_week
from prijsmonitor.taxonomy import classify

ROOT = pathlib.Path(__file__).resolve().parent.parent


def keep(row):
    return row.get("source") != "checkjebon" or bool(classify(row).get("scope"))


def ingest(week):
    folder = ROOT / "data" / "raw" / week
    rows = []
    for f in sorted(folder.glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text())
        rows += [r for r in d["products"] if keep(r) and r.get("price") is not None]
    path, counts = write_week(week, rows)
    log(f"{path.name}: {counts}")
    return counts


if __name__ == "__main__":
    ingest(sys.argv[1] if len(sys.argv) > 1 else iso_week())
