"""Aldi: alle subpagina's van https://www.aldi.nl/producten/vlees-vis-vega.html

Zelfde werkwijze als de bestaande weekrun: per subpagina staat de volledige productlijst (Algolia)
in __NEXT_DATA__. Actieprijzen staan als strikePrice (normale prijs) + priceValue (actieprijs);
Beter Leven-zegels als 'seal'-asset (product-certificates/animal-welfare/<n>_BLK.png).
"""
import json
import re
import time

from prijsmonitor.common import fill_weight_from_unit_price, get, log, parse_weight_g

BASE = "https://www.aldi.nl/producten/vlees-vis-vega.html"


def _logos(hit):
    out = []
    for a in hit.get("assets") or []:
        if a.get("type") != "seal":
            continue
        m = re.search(r"animal-welfare/(\d)_BLK", a.get("url") or "")
        if m:
            out.append(f"Beter Leven {m.group(1)}")
        elif re.search(r"biolog|eu-bio|organic", a.get("url") or "", re.I):
            out.append("Biologisch")
    return out


def scrape(delay=1.0):
    status, html = get(BASE)
    subs = sorted(set(re.findall(r'href="(https://www\.aldi\.nl/producten/vlees-vis-vega/[a-z0-9-]+\.html)"', html)))
    if not subs:
        log("aldi: geen subpagina's gevonden, status", status)
    rows = {}
    for url in subs:
        cat = url.rsplit("/", 1)[1][:-5]
        st, h = get(url)
        m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', h or "", re.S)
        if not m:
            log("aldi: geen data", url, st)
            continue
        res = json.loads(m.group(1))["props"]["pageProps"].get("algoliaState", {}).get("initialResults", {})
        for idx in res.values():
            for r in idx.get("results", []):
                for hit in r.get("hits", []):
                    sku = hit.get("objectID")
                    if not sku:
                        continue
                    if sku in rows:
                        if cat not in rows[sku]["source_category"].split("|"):
                            rows[sku]["source_category"] += "|" + cat
                        continue
                    cp = hit.get("currentPrice") or {}
                    strike = (cp.get("strikePrice") or {}).get("strikePriceValue")
                    bp = (cp.get("basePrice") or [{}])[0]
                    unit_txt = hit.get("salesUnit") or hit.get("shortDescription") or ""
                    price = cp.get("priceValue")
                    promo = None
                    if strike and price and strike > price:
                        price, promo = strike, price
                    unit_price = bp.get("basePriceValue") if bp.get("basePriceScale") == "kg" else None
                    if promo and unit_price:  # kiloprijs hoort bij de actieprijs: omrekenen naar normaal
                        unit_price = round(unit_price * price / promo, 2)
                    row = {
                        "store": "Aldi", "sku": sku, "name": hit.get("name") or "", "brand": hit.get("brandName") or "",
                        "size": unit_txt, "weight_g": parse_weight_g(unit_txt, hit.get("name")),
                        "price": price, "promo_price": promo,
                        "promo_text": ((cp.get("priceTagLabels") or {}).get("promoText1") or "") if promo else "",
                        "unit_price": unit_price, "logos": "|".join(_logos(hit)),
                        "source_category": cat,
                        "url": "https://www.aldi.nl/product/" + (hit.get("productSlug") or "") + ".html",
                        "source": "aldi.nl",
                    }
                    rows[sku] = fill_weight_from_unit_price(row)
        time.sleep(delay)
    log(f"aldi: {len(rows)} producten uit {len(subs)} subpagina's")
    return list(rows.values()), {"subpages": subs, "url": BASE}
