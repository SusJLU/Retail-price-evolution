"""Eenmalig: vult eerdere weken aan uit de git-historie van de Checkjebon-dataset.

- Lidl, Spar, Vomar: alle weken van <van-week> t/m de week vóór de eerste eigen run.
- Jumbo: alleen weken waarvoor geen eigen Jumbo-scrape bestaat (prijs komt dan uit Checkjebon; bij een
  steekproef in 2026-W51 kwam 95% exact overeen met jumbo.com).
Per week de eerste dataset-versie vanaf maandag (anders de laatste ervóór).

Gebruik: python3 scripts/backfill_checkjebon.py /pad/naar/checkjebon-clone 2026-W01 2026-W50
"""
import datetime
import subprocess
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import pandas as pd  # noqa: E402

from prijsmonitor.common import monday_of, parse_weight_g  # noqa: E402
from prijsmonitor.scrapers.checkjebon import extract, load_from_git  # noqa: E402
from prijsmonitor.store import WEEKLY, write_week  # noqa: E402
from prijsmonitor.taxonomy import classify  # noqa: E402

repo, start, end = sys.argv[1], sys.argv[2], sys.argv[3]


def commits():
    out = subprocess.run(["git", "-C", repo, "log", "--format=%H %cs", "origin/main", "--", "data/supermarkets.json"],
                         capture_output=True, text=True, check=True).stdout.split("\n")
    return sorted((datetime.date.fromisoformat(l.split()[1]), l.split()[0]) for l in out if l.strip())


def pick(cs, monday):
    after = [c for c in cs if monday <= c[0] < monday + datetime.timedelta(days=7)]
    if after:
        return after[0]
    before = [c for c in cs if c[0] < monday]
    return before[-1] if before else None


def jumbo_rows(data, week):
    rows = []
    for s in data:
        if s.get("n") != "jumbo":
            continue
        for p in s.get("d") or []:
            link = (p.get("l") or "").rstrip("/")
            sku = link.split("-")[-1].upper() if link else None
            if not sku:
                continue
            w = parse_weight_g(p.get("s"), p.get("n"))
            r = {"store": "Jumbo", "sku": sku, "name": p.get("n") or "", "brand": "", "size": p.get("s") or "",
                 "weight_g": w, "price": p.get("p"), "promo_price": None, "promo_text": "",
                 "unit_price": round(p["p"] / w * 1000, 2) if p.get("p") and w else None, "logos": "",
                 "source_category": "", "url": s.get("u", "") + link, "source": "checkjebon"}
            if classify(r).get("scope"):
                rows.append(r)
    return rows


def main():
    cs = commits()
    y, w = map(int, start.split("-W"))
    d = datetime.date.fromisocalendar(y, w, 1)
    last = monday_of(end)
    while d <= last:
        week = f"{d.isocalendar()[0]}-W{d.isocalendar()[1]:02d}"
        c = pick(cs, d)
        if not c:
            d += datetime.timedelta(days=7)
            continue
        data = load_from_git(repo, c[1])
        rows = [r for r in extract(data) if classify(r).get("scope")]
        path = WEEKLY / f"{week}.csv.gz"
        has_jumbo = path.exists() and (pd.read_csv(path, usecols=["store"])["store"] == "Jumbo").any()
        if not has_jumbo:
            rows += jumbo_rows(data, week)
        for r in rows:
            r["week"], r["date"] = week, c[0].isoformat()
        _, counts = write_week(week, rows)
        print(week, c[0], counts, flush=True)
        d += datetime.timedelta(days=7)


if __name__ == "__main__":
    main()
