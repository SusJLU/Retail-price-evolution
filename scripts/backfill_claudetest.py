"""Eenmalig: zet de losse weekruns van de oude taak 'Weekly price check' (repo SusJLU/CLAUDETEST, branches
claude/magical-bardeen-*) om naar data/weekly/<week>.csv.gz. Elke run had een eigen formaat.

Gebruik: python3 scripts/backfill_claudetest.py /pad/naar/claudetest-clone
(de branches moeten gefetcht zijn als origin/claude/magical-bardeen-*)
"""
import csv
import io
import json
import re
import subprocess
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from prijsmonitor.common import monday_of, num, parse_weight_g  # noqa: E402
from prijsmonitor.store import write_week  # noqa: E402

REPO = sys.argv[1] if len(sys.argv) > 1 else "/home/user/claudetest"


def show(branch, path):
    return subprocess.run(["git", "-C", REPO, "show", f"origin/claude/magical-bardeen-{branch}:{path}"],
                          capture_output=True, check=True).stdout.decode("utf-8")


def store_name(s):
    return {"ALDI": "Aldi", "aldi": "Aldi", "jumbo": "Jumbo"}.get(s, s)


def jumbo_sku(url):
    m = re.search(r"-([0-9]+[A-Z]+)$", url or "")
    return m.group(1) if m else None


def row(week, store, sku, name, size, weight, price, promo=None, promo_text="", unit_price=None, cat="", url="",
        brand=""):
    price, promo = num(price), num(promo)
    if promo and price and promo >= price:
        promo = None
    w = num(weight)
    return {"week": week, "date": monday_of(week).isoformat(), "store": store, "sku": str(sku), "name": name,
            "brand": brand or "", "size": size or "", "weight_g": round(w) if w else parse_weight_g(size, name),
            "weight_est": None, "price": price, "promo_price": promo, "promo_text": promo_text or "",
            "unit_price": num(unit_price), "logos": "", "source_category": cat or "", "url": url or "",
            "source": "weekrun-claudetest"}


def w44():
    rows = []
    aldi_ref = {}
    w48 = json.loads(show("lacbaa", "prijsmonitor/data/2026-W48.json"))
    for p in w48["winkels"]["Aldi"]["producten"]:
        aldi_ref[(p["naam"].lower(), p.get("gewicht_g"))] = p["sku"]
    for store, f in (("Aldi", "aldi_2026-W44.csv"), ("Jumbo", "jumbo_2026-W44.csv")):
        for r in csv.DictReader(io.StringIO(show("ye64c6", f"prijzen/input/{f}")), delimiter=";"):
            w = parse_weight_g(r["gewicht"], r["naam"])
            if store == "Jumbo":
                sku = jumbo_sku(r["url"])
            else:
                sku = aldi_ref.get((r["naam"].lower(), w)) or ("naam:" + r["naam"] + "|" + (r["gewicht"] or ""))
            cat = r["url"].rsplit("/", 1)[-1].replace(".html", "") if store == "Aldi" else ""
            rows.append(row("2026-W44", store, sku, r["naam"], r["gewicht"], w, r["prijs"], cat=cat,
                            url=r["url"] if store == "Jumbo" else ""))
    return "2026-W44", rows


def w46():
    rows = []
    for r in csv.DictReader(io.StringIO(show("lht98v", "price-tracker/history.csv"))):
        rows.append(row(r["week"], store_name(r["store"]), r["sku"], r["name"], r["size_text"], r["weight_g"],
                        r["price"], unit_price=r["price_per_kg"], cat=r["category"], url=r["url"]))
    return "2026-W46", rows


def w47():
    rows = []
    for r in csv.DictReader(io.StringIO(show("9rfppw", "prijsmonitor/data/historie.csv"))):
        normal, cur = num(r["normale_prijs"]), num(r["prijs"])
        rows.append(row("2026-W47", r["winkel"], r["sku"], r["naam"], r["inhoud"], r["gewicht_g"],
                        normal or cur, promo=cur if normal and cur and cur < normal else None, promo_text=r["actie"],
                        unit_price=r["prijs_per_kg"], cat=r["categorie"], url=r["url"], brand=r["merk"]))
    return "2026-W47", rows


def w48():
    rows = []
    d = json.loads(show("lacbaa", "prijsmonitor/data/2026-W48.json"))
    for store, blok in d["winkels"].items():
        for p in blok.get("producten", []):
            van, cur = num(p.get("van_prijs")), num(p.get("prijs"))
            rows.append(row("2026-W48", store, p["sku"], p["naam"], p.get("inhoud"), p.get("gewicht_g"),
                            van or cur, promo=cur if van and cur and cur < van else None, promo_text=p.get("actie"),
                            unit_price=p.get("prijs_per_eenheid") if p.get("eenheid") in ("kg", "kilo") else None,
                            cat="|".join(p.get("categorieen") or []), url=p.get("url"), brand=p.get("merk")))
    return "2026-W48", rows


def w49():
    rows = []
    for r in csv.DictReader(io.StringIO(show("woztx5", "prijsmonitor/historie.csv"))):
        rows.append(row("2026-W49", r["winkel"], r["sku"], r["product"], r["inhoud"], r["gewicht_g"], r["prijs"],
                        promo=r["actieprijs"], promo_text=r["actie"], unit_price=r["prijs_per_kg"],
                        cat=r["categorie"], url=r["url"], brand=r["merk"]))
    return "2026-W49", rows


def w50():
    rows = []
    for r in csv.DictReader(io.StringIO(show("9fkox7", "prijsmonitor/data/historie.csv"))):
        rows.append(row("2026-W50", r["winkel"], r["sku"], r["naam"], r["inhoud"], r["gewicht_g"], r["prijs"],
                        promo_text=r["actie"], unit_price=r["prijs_per_kg"], cat=r["categorie"], url=r["url"]))
    return "2026-W50", rows


if __name__ == "__main__":
    for fn in (w44, w46, w47, w48, w49, w50):
        week, rows = fn()
        rows = [r for r in rows if r["sku"] and r["price"] is not None]
        path, counts = write_week(week, rows)
        print(week, counts)
