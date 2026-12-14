"""Bouwt uit alle weekbestanden de uitvoer voor het dashboard en de Excel.

Uitvoer (out/):
  dashboard/products.csv  één regel per product (winkel + SKU) binnen scope, met indeling, groep en laatste prijs
  dashboard/prices.csv    prijs per product per week (lang formaat)
  dashboard/runs.csv      per week per winkel: aantal producten en bron
  Prijsmonitor-vlees.xlsx Excel met vergelijking, prijsindex, per-winkeltabbladen en historie

Koppelen ('groep'): producten met dezelfde diersoort + product + gekruid + bio + mager, waarvan het gewicht
binnen ±15% ligt (grootste ÷ kleinste ≤ 1,35), vergeleken op prijs per kg.

Gebruik: python3 -m prijsmonitor.build
"""
import hashlib
import json
import math
import pathlib
import re

import pandas as pd

from prijsmonitor.store import read_all
from prijsmonitor.taxonomy import classify

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
BAND = 1.35  # grootste/kleinste gewicht binnen één groep (≈ ±15% rond het midden)
SCOPE_LABEL = {"vers": "Vers vlees & kip", "bewerkt": "Gehakt, worst & burgers"}
STORE_ORDER = ["Albert Heijn", "Jumbo", "Aldi", "Lidl", "Dirk", "Plus", "DekaMarkt", "Spar", "Vomar"]
SOURCE_LABEL = {"jumbo.com": "jumbo.com", "aldi.nl": "aldi.nl", "dirk.nl": "dirk.nl", "plus.nl": "plus.nl",
                "dekamarkt.nl": "dekamarkt.nl", "checkjebon": "Checkjebon-dataset",
                "weekrun-claudetest": "eerdere weekrun (jumbo.com / aldi.nl)"}
NO_SOURCE = {"Albert Heijn": "ah.nl blokkeert geautomatiseerde toegang; Checkjebon-data voor AH is sinds dec 2025 bevroren"}


# ---------------------------------------------------------------- acties

def effective_promo(price, promo, text):
    """Actieprijs per stuk. Gebruikt de actieprijs van de bron, anders een meerstuksactie uit de tekst."""
    if promo and price and promo < price:
        return round(promo, 2)
    if not text or not price or (isinstance(text, float) and math.isnan(text)):
        return None
    t = str(text).lower().replace(",", ".")
    m = re.search(r"(\d+)\s*voor\s*(?:€\s*)?(\d+(?:\.\d{1,2})?)", t)
    if m and int(m.group(1)) > 0:
        v = float(m.group(2)) / int(m.group(1))
        return round(v, 2) if v < price else None
    m = re.search(r"(\d+)\s*\+\s*(\d+)\s*gratis", t)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return round(price * a / (a + b), 2)
    if "2e halve prijs" in t or "tweede halve prijs" in t:
        return round(price * 0.75, 2)
    m = re.search(r"(\d+)\s*%\s*korting", t)
    if m:
        return round(price * (1 - int(m.group(1)) / 100), 2)
    return None


def fix_aldi_kilo(pr):
    """Aldi toont bij 'ca.'-artikelen soms de kiloprijs als prijs, zonder eenheid. Herkenbaar doordat prijs/gewicht een
    onwaarschijnlijke kiloprijs geeft terwijl de prijs zelf wél past als kiloprijs voor dat producttype."""
    m = (pr["store"] == "Aldi") & pr["size"].fillna("").str.lower().str.startswith("ca") & pr["med"].notna() & pr["w"].notna()
    for r in pr.index[m]:
        price, med, w = pr.at[r, "price"], pr.at[r, "med"], pr.at[r, "w"]
        if price / w * 1000 > 2.2 * med and 0.5 * med <= price <= 2 * med:
            pr.at[r, "price"] = round(price * w / 1000, 2)
            pr.at[r, "kgprijs"] = round(price, 2)


DIP_SOURCES = {"weekrun-claudetest", "checkjebon"}  # bronnen waar een actieprijs als gewone prijs kan staan


def fix_dips(pr):
    """Tijdelijke prijsdaling die daarna terugkeert naar hetzelfde niveau = actie.

    De oude weekruns en Checkjebon slaan soms alleen de actieprijs op. Als een reeks weken lager ligt dan zowel de week
    ervoor als erna (en die twee gelijk zijn, ±1%), wordt dat lagere bedrag de actieprijs en de omringende prijs de
    gewone prijs. Werkt in-place op kolommen price / actieprijs / kgprijs."""
    pr.sort_values(["pid", "week"], inplace=True)
    for pid, idx in pr.groupby("pid").groups.items():
        rows = list(idx)
        if len(rows) < 3:
            continue
        prices = pr.loc[rows, "price"].tolist()
        src = pr.loc[rows, "source"].tolist()
        i = 1
        while i < len(rows) - 1:
            before = prices[i - 1]
            if prices[i] < before * 0.97 and src[i] in DIP_SOURCES:
                j = i
                while j < len(rows) and prices[j] < before * 0.97 and src[j] in DIP_SOURCES and j - i < 6:
                    j += 1
                if j < len(rows) and abs(prices[j] - before) <= before * 0.01:
                    for k in range(i, j):
                        r = rows[k]
                        pr.at[r, "actieprijs"] = prices[k]
                        if pr.at[r, "kgprijs"] == pr.at[r, "kgprijs"] and prices[k]:
                            pr.at[r, "kgprijs"] = round(pr.at[r, "kgprijs"] * before / prices[k], 2)
                        pr.at[r, "price"] = before
                        prices[k] = before
                i = j
            else:
                i += 1


# ---------------------------------------------------------------- groepen

def cluster(weights):
    """Greedy: gesorteerde gewichten; nieuwe groep zodra gewicht > kleinste in groep × BAND."""
    groups, cur = [], []
    for w in sorted(weights):
        if cur and w > cur[0] * BAND:
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def fmt_g(w):
    return f"{w / 1000:g} kg".replace(".", ",") if w >= 1000 else f"{int(w)} g"


def group_label(product, gekruid, mager, bio, lo, hi):
    s = product
    if mager and "mager" not in product.lower():
        s += " mager"
    if gekruid:
        s += " gekruid"
    if bio:
        s += " · bio"
    s += " · " + (fmt_g(lo) if lo == hi else f"{fmt_g(lo)}–{fmt_g(hi)}")
    return s


# ---------------------------------------------------------------- hoofdlijn

def build():
    df = read_all()
    df = df[df["price"].notna()].copy()
    df["pid"] = df["store"] + "|" + df["sku"].astype(str)
    df = df.sort_values(["pid", "week"])
    all_weeks = sorted(df["week"].unique())
    last_week = all_weeks[-1]

    # laatste stand per product (attributen); url: laatste niet-lege
    latest = df.groupby("pid").tail(1).set_index("pid")
    urls = df[df["url"].notna() & (df["url"] != "")].groupby("pid")["url"].last()
    first_seen = df.groupby("pid")["week"].min()

    recs = []
    for pid, r in latest.iterrows():
        row = {k: (None if (isinstance(v, float) and math.isnan(v)) else v) for k, v in r.items()}
        c = classify(row)
        if not c.get("scope"):
            continue
        w = row.get("weight_g")
        price = row.get("price")
        unit = row.get("unit_price")
        kg = round(price / w * 1000, 2) if w and price else (round(unit, 2) if unit else None)
        recs.append({
            "pid": pid, "winkel": row["store"], "sku": row["sku"], "naam": row["name"],
            "merk": row.get("brand") or "", "huismerk": "ja" if c["huismerk"] else "nee",
            "scope": SCOPE_LABEL[c["scope"]], "diersoort": c["diersoort"], "product": c["product"],
            "gekruid": "ja" if c["gekruid"] else "nee", "bio": "ja" if c["bio"] else "nee",
            "mager": c["mager"], "welzijn": c["welzijn"], "herkomst": c["herkomst"], "ras": c["ras"],
            "inhoud": row.get("size") or "", "gewicht_g": int(w) if w else None,
            "gewicht_geschat": "ja" if row.get("weight_est") in (True, "True", 1) else "nee",
            "koppelbaar": c["koppelbaar"], "url": urls.get(pid, ""),
            "eerste_week": first_seen[pid], "laatste_week": row["week"],
            "actief": "ja" if row["week"] == last_week else "nee",
            "bron": SOURCE_LABEL.get(row.get("source"), row.get("source") or ""),
            "_kg": kg,
        })
    prod = pd.DataFrame(recs)

    # prijzen per week (alleen producten binnen scope)
    pr = df[df["pid"].isin(prod["pid"])].copy()
    wmap = prod.set_index("pid")["gewicht_g"]
    pr["w"] = pr["pid"].map(wmap)
    pr["kgprijs"] = [round(p / w * 1000, 2) if w and w == w and p else (round(u, 2) if u == u and u else None)
                     for p, w, u in zip(pr["price"], pr["w"], pr["unit_price"])]
    # mediane kiloprijs per producttype (laatste stand, alleen eigen scrapers: die hebben betrouwbare gewichten)
    ptype = prod.set_index("pid")["diersoort"] + "|" + prod.set_index("pid")["product"]
    own = prod[prod["bron"].isin(["jumbo.com", "aldi.nl", "dirk.nl", "plus.nl", "dekamarkt.nl"])]
    med = own.groupby(own["diersoort"] + "|" + own["product"])["_kg"].median()
    pr["med"] = pr["pid"].map(ptype).map(med)
    fix_aldi_kilo(pr)
    pr["actieprijs"] = [effective_promo(p, q, t) for p, q, t in zip(pr["price"], pr["promo_price"], pr["promo_text"])]
    fix_dips(pr)
    pr["bron"] = pr["source"].map(lambda s: SOURCE_LABEL.get(s, s))
    # kiloprijs die ver van het producttype afwijkt: gewicht/eenheid onbetrouwbaar -> niet koppelen, geen €/kg
    lastkg = pr.groupby("pid").tail(1).set_index("pid")
    ratio = lastkg["kgprijs"] / lastkg["med"]
    doubtful = set(ratio[(ratio > 2.5) | (ratio < 0.4)].index)
    pr.loc[pr["pid"].isin(doubtful), "kgprijs"] = None
    prod["opmerking"] = prod["pid"].map(lambda x: "gewicht/eenheid onzeker (kiloprijs onwaarschijnlijk)"
                                        if x in doubtful else "")
    prod.loc[prod["pid"].isin(doubtful), "koppelbaar"] = False
    prices = pr[["week", "pid", "price", "actieprijs", "kgprijs", "bron"]].rename(columns={"price": "prijs"})
    prices = prices.sort_values(["week", "pid"])

    # groepen
    prod["groep_id"], prod["groep"] = "", ""
    m = prod["koppelbaar"] & prod["gewicht_g"].notna()
    for key, sub in prod[m].groupby(["diersoort", "product", "gekruid", "bio", "mager"]):
        for ws in cluster(sub["gewicht_g"].tolist()):
            lo, hi = min(ws), max(ws)
            idx = sub.index[(sub["gewicht_g"] >= lo) & (sub["gewicht_g"] <= hi)]
            label = group_label(key[1], key[2] == "ja", key[4], key[3] == "ja", lo, hi)
            gid = hashlib.md5("|".join(map(str, key + (lo,))).encode()).hexdigest()[:8]
            prod.loc[idx, "groep_id"] = gid
            prod.loc[idx, "groep"] = label


    # laatste prijs + verandering t.o.v. vorige waarneming
    lastp = prices.groupby("pid").tail(1).set_index("pid")
    prevp = prices.groupby("pid").nth(-2).set_index("pid") if len(prices) else prices
    prod["prijs"] = prod["pid"].map(lastp["prijs"])
    prod["actieprijs"] = prod["pid"].map(lastp["actieprijs"])
    prod["kgprijs"] = prod["pid"].map(lastp["kgprijs"])
    prod["vorige_prijs"] = prod["pid"].map(prevp["prijs"])
    prod["vorige_week"] = prod["pid"].map(prevp["week"])
    prod["verschil"] = (prod["prijs"] - prod["vorige_prijs"]).round(2)
    prod["verschil_pct"] = ((prod["prijs"] / prod["vorige_prijs"] - 1) * 100).round(1)
    prod = prod.drop(columns=["_kg", "mager"])
    prod["koppelbaar"] = prod["koppelbaar"].map({True: "ja", False: "nee"})

    # run-overzicht
    runs = (df.groupby(["week", "store"]).agg(skus=("pid", "nunique"), bron=("source", lambda s: ", ".join(
        sorted({SOURCE_LABEL.get(x, x) for x in s})))).reset_index())
    inscope = prices.assign(store=prices["pid"].str.split("|").str[0]).groupby(["week", "store"])["pid"].nunique()
    runs["in_scope"] = [int(inscope.get((w, s), 0)) for w, s in zip(runs["week"], runs["store"])]
    runs = runs.rename(columns={"store": "winkel", "skus": "producten_opgehaald", "in_scope": "producten_in_scope"})
    for store, why in NO_SOURCE.items():
        runs = pd.concat([runs, pd.DataFrame([{"week": last_week, "winkel": store, "producten_opgehaald": 0,
                                               "producten_in_scope": 0, "bron": "geen actuele bron: " + why}])])

    (OUT / "dashboard").mkdir(parents=True, exist_ok=True)
    order = {s: i for i, s in enumerate(STORE_ORDER)}
    prod = prod.sort_values(["diersoort", "product", "winkel"], key=lambda c: c.map(order) if c.name == "winkel" else c)
    prod.to_csv(OUT / "dashboard" / "products.csv", index=False)
    prices.to_csv(OUT / "dashboard" / "prices.csv", index=False)
    runs.to_csv(OUT / "dashboard" / "runs.csv", index=False)
    write_index(prod, prices)
    print(f"producten in scope: {len(prod)} (actief {int((prod['actief'] == 'ja').sum())}), "
          f"groepen met ≥2 winkels: {multi_store_groups(prod)}, prijsregels: {len(prices)}, weken: {len(all_weeks)}")
    return prod, prices, runs


def price_index(prod, prices):
    """Kettingindex per winkel en diersoort (eerste week van de winkel = 100).

    Per opeenvolgende waarneming van een winkel: meetkundig gemiddelde van de prijsverandering (gewone prijs, zonder
    actie) van producten die in beide weken voorkomen; veranderingen groter dan ±50% tellen niet mee (verpakking of
    eenheid gewijzigd). Zo verschuift de index niet doordat het assortiment wisselt."""
    p = prices.merge(prod[["pid", "winkel", "diersoort"]], on="pid")
    rows = []
    for (store, species), g in p.groupby(["winkel", "diersoort"]):
        wide = g.pivot_table(index="pid", columns="week", values="prijs", aggfunc="last")
        weeks = sorted(wide.columns)
        idx, prev = 100.0, None
        for w in weeks:
            if prev is not None:
                both = wide[[prev, w]].dropna()
                r = (both[w] / both[prev])
                r = r[(r > 0.5) & (r < 1.5)]
                if len(r) >= 3:
                    idx *= math.exp(float(pd.Series(r).map(math.log).mean()))
                n = int(len(r))
            else:
                n = int(wide[w].notna().sum())
            rows.append({"week": w, "winkel": store, "diersoort": species, "index": round(idx, 2), "producten": n})
            prev = w
    out = pd.DataFrame(rows)
    alls = []
    for store, g in out.groupby("winkel"):  # alle diersoorten samen, gewogen naar aantal producten
        for w, gw in g.groupby("week"):
            alls.append({"week": w, "winkel": store, "diersoort": "Alle", "producten": int(gw["producten"].sum()),
                         "index": round(float((gw["index"] * gw["producten"]).sum() / max(gw["producten"].sum(), 1)), 2)})
    return pd.concat([out, pd.DataFrame(alls)]).sort_values(["diersoort", "winkel", "week"])


def write_index(prod, prices):
    import inspect
    rows = price_index(prod, prices)
    doc = {"rows": rows.to_dict("records"),
           "meta": [{"label": "price_index (build.py)", "value": inspect.getsource(price_index), "type": "code",
                     "lang": "python"},
                    {"label": "Input", "value": "prices.csv (gewone prijs per product per week) + products.csv"}]}
    (OUT / "dashboard" / "index.json").write_text(json.dumps(doc, ensure_ascii=False))
    return rows


def multi_store_groups(prod):
    act = prod[(prod["actief"] == "ja") & (prod["groep_id"] != "")]
    return int((act.groupby("groep_id")["winkel"].nunique() >= 2).sum())


if __name__ == "__main__":
    build()
