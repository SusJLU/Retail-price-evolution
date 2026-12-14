"""Checkjebon-dataset (https://github.com/supermarkt/checkjebon, MIT-licentie).

Overzicht van supermarktprijzen: per keten een lijst met naam (n), link/id (l), prijs (p) en inhoud (s).
Gebruikt voor ketens die we niet zelf ophalen: Lidl, Spar en Vomar. Geen categorie, actieprijs of keurmerk-logo's:
die halen we uit de naam. De git-historie van de dataset bevat elke dag, dus eerdere weken zijn aan te vullen.

Let op (gecontroleerd dec 2026): de onderdelen AH, Dirk, Plus, Hoogvliet en DekaMarkt van deze dataset zijn sinds
ten minste december 2025 niet meer bijgewerkt en worden daarom NIET gebruikt. stale_stores() controleert dat elke week.
"""
import json
import re
import subprocess

from prijsmonitor.common import get, log, parse_weight_g

URL = "https://raw.githubusercontent.com/supermarkt/checkjebon/main/data/supermarkets.json"
STORES = {  # checkjebon-code -> weergavenaam (alleen ketens die in de dataset actueel worden gehouden)
    "lidl": "Lidl",
    "spar": "Spar",
    "vomar": "Vomar",
}

# Ruime voorselectie (alles wat vlees kan zijn); de echte indeling gebeurt in taxonomy.py.
MEAT_HINT = re.compile(
    r"kip|kalkoen|rund|varken|\blam|lams|kalf|gehakt|worst|burger|biefstuk|steak|spek|filet|schnitzel|"
    r"slavink|karbonade|haas|ribs?\b|riblap|rollade|shoarma|gyros|kebab|sat[eé]|drumstick|bout|vleugel|"
    r"poot|poten|entrec|tournedos|sukade|lappen|lapjes|procureur|fricandeau|oester|vink|gourmet|fondue|"
    r"bacon|chipolata|saucij|wild|hert|zwijn|eend|konijn|vlees|nugget|cordon|kotelet|tartaar|ossenhaas|"
    r"rib-?eye|stoof|poulet|hamlap|spies|fajita|pulled|gehaktbal",
    re.I,
)


def _link(base, l):
    if not l:
        return ""
    if base.endswith("/x/x/x/"):  # dekamarkt-stijl: alleen een nummer
        return base + l
    return base + l


def extract(data, stores=STORES):
    rows = []
    for s in data:
        code = s.get("n")
        if code not in stores:
            continue
        base = s.get("u") or ""
        for p in s.get("d") or []:
            name = p.get("n") or ""
            if not MEAT_HINT.search(name):
                continue
            link = p.get("l") or ""
            sku = link.split("/")[0] if code == "ah" else link.strip("/")
            size = p.get("s") or ""
            price = p.get("p")
            w = parse_weight_g(size, name)
            rows.append({
                "store": stores[code], "sku": sku or name, "name": name, "brand": "",
                "size": size, "weight_g": w,
                "price": price, "promo_price": None, "promo_text": "",
                "unit_price": round(price / w * 1000, 2) if price and w else None,
                "logos": "", "source_category": "",
                "url": _link(base, link), "source": "checkjebon",
            })
    return rows


def scrape():
    status, text = get(URL, timeout=120)
    if status != 200 or not text:
        log("checkjebon: download mislukt", status)
        return [], {"error": f"HTTP {status}"}
    data = json.loads(text)
    rows = extract(data)
    counts = {}
    for r in rows:
        counts[r["store"]] = counts.get(r["store"], 0) + 1
    log("checkjebon:", counts)
    return rows, {"url": URL, "counts": counts}


def load_from_git(repo_dir, commit):
    """Leest supermarkets.json zoals die in een bepaalde commit van een lokale clone stond (voor backfill)."""
    out = subprocess.run(["git", "-C", repo_dir, "show", f"{commit}:data/supermarkets.json"],
                         capture_output=True, check=True)
    return json.loads(out.stdout)


def stale_stores(prev_rows, rows):
    """Ketens waarvan geen enkele prijs is veranderd t.o.v. vorige week (teken dat de dataset bevroren is)."""
    stale = []
    by = lambda rs: {(r["store"], r["sku"]): r["price"] for r in rs}
    p, c = by(prev_rows), by(rows)
    for store in {r["store"] for r in rows}:
        keys = [k for k in c if k[0] == store and k in p]
        if len(keys) > 50 and all(p[k] == c[k] for k in keys) and len(keys) == sum(1 for k in c if k[0] == store):
            stale.append(store)
    return stale
