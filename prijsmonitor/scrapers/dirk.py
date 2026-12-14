"""Dirk en DekaMarkt (beide Detailresult, zelfde webplatform).

Dirk:      alle subcategorieën van https://www.dirk.nl/boodschappen/vlees-vis
DekaMarkt: alle subcategorieën van https://www.dekamarkt.nl/producten/vlees(waren)-vis-vega
Server-gerenderde Nuxt-pagina's; per subcategorie staan alle producten in __NUXT_DATA__
(headerText, packaging, price.normalPrice/offerPrice, logos zoals 'Beter Leven 1').
"""
import re
import time
import urllib.parse

from prijsmonitor.common import get, log, nuxt_payload, parse_weight_g

SITES = {
    "Dirk": ("https://www.dirk.nl", "/boodschappen/vlees-vis", "dirk.nl"),
    "DekaMarkt": ("https://www.dekamarkt.nl", "/producten/vlees(waren)-vis-vega", "dekamarkt.nl"),
}
SKIP = {"vis", "visconserven", "vegetarisch"}  # buiten scope; scheelt verzoeken


def scrape(delay=1.0, store="Dirk"):
    host, path, source = SITES[store]
    BASE = host + path
    status, html = get(BASE)
    subs = sorted(set(re.findall(r'href="' + re.escape(path) + r'/([a-z0-9-]+)"', html)))
    subs = [s for s in subs if s not in SKIP]
    if not subs:
        log(store, ": geen subcategorieën gevonden, status", status)
    rows = {}
    for sub in subs:
        st, h = get(f"{BASE}/{sub}")
        arr, resolve = nuxt_payload(h or "")
        n = 0
        for i, v in enumerate(arr):
            if not (isinstance(v, dict) and "productId" in v and "price" in v and "headerText" in v):
                continue
            p = resolve(i, 3)
            pid = str(p.get("productId"))
            n += 1
            if pid in rows:
                if sub not in rows[pid]["source_category"].split("|"):
                    rows[pid]["source_category"] += "|" + sub
                continue
            pr = p.get("price") or {}
            normal = pr.get("normalPrice") or pr.get("priceToShow")
            offer = pr.get("offerPrice") if pr.get("isOffer") else None
            promo = offer if offer and normal and offer < normal else None
            logos = [l.get("description") for l in (p.get("logos") or []) if l and l.get("description")]
            name = p.get("headerText") or ""
            size = p.get("packaging") or ""
            rows[pid] = {
                "store": store, "sku": pid, "name": name, "brand": p.get("brand") or "",
                "size": size, "weight_g": parse_weight_g(size, name),
                "price": normal, "promo_price": promo,
                "promo_text": (pr.get("textPriceSign") or "Actie") if promo else "",
                "unit_price": None, "logos": "|".join(logos),
                "source_category": sub,
                "url": host + urllib.parse.quote(p.get("url") or "", safe="/%()"),
                "source": source,
            }
        log(f"{store}: {sub}: {n}")
        time.sleep(delay)
    for r in rows.values():
        if r["weight_g"] and r["price"]:
            r["unit_price"] = round(r["price"] / r["weight_g"] * 1000, 2)
    log(f"{store}: {len(rows)} producten uit {len(subs)} subcategorieën")
    return list(rows.values()), {"subcategories": subs, "url": BASE}


def scrape_dekamarkt(delay=1.0):
    return scrape(delay, store="DekaMarkt")
