"""Jumbo: alle pagina's van https://www.jumbo.com/producten/vlees,-vis-en-vega/ (24 per pagina, ?offSet=).

Zelfde werkwijze als de bestaande weekrun: de productdata staat in de Nuxt-payload (__NUXT_DATA__)
van de server-gerenderde pagina.
"""
import time

from prijsmonitor.common import fill_weight_from_unit_price, get, log, nuxt_payload, parse_weight_g

BASE = "https://www.jumbo.com/producten/vlees,-vis-en-vega/"


def _products(html):
    arr, resolve = nuxt_payload(html)
    if not arr:
        return []
    return [resolve(i, 6) for i, v in enumerate(arr)
            if isinstance(v, dict) and "sku" in v and "price" in v and "title" in v]


def scrape(delay=1.0, max_offset=5000):
    rows, offset, pages = {}, 0, 0
    while offset < max_offset:
        url = BASE + (f"?offSet={offset}" if offset else "")
        status, html = get(url)
        ps = _products(html) if html else []
        if not ps:
            if offset == 0:
                log("jumbo: geen producten op eerste pagina, status", status)
            break
        pages += 1
        for p in ps:
            sku = p.get("sku")
            if not sku or sku in rows:
                continue
            pr = p.get("price") or {}
            ppu = pr.get("pricePerUnit") or {}
            title = p.get("title") or ""
            promo_texts = []
            for pm in p.get("promotions") or []:
                for tg in (pm or {}).get("tags") or []:
                    if tg and tg.get("text"):
                        promo_texts.append(tg["text"])
            price = pr["price"] / 100 if isinstance(pr.get("price"), (int, float)) else None
            promo = pr["promoPrice"] / 100 if isinstance(pr.get("promoPrice"), (int, float)) and pr["promoPrice"] else None
            unit_price = ppu["price"] / 100 if isinstance(ppu.get("price"), (int, float)) and ppu.get("unit") == "kg" else None
            row = {
                "store": "Jumbo", "sku": sku, "name": title, "brand": p.get("brand") or "",
                "size": p.get("subtitle") or "",
                "weight_g": parse_weight_g(title, p.get("subtitle")),
                "price": price, "promo_price": promo, "promo_text": "; ".join(promo_texts),
                "unit_price": unit_price, "logos": "",
                "source_category": p.get("category") or "",
                "url": "https://www.jumbo.com" + (p.get("link") or ""),
                "source": "jumbo.com",
            }
            rows[sku] = fill_weight_from_unit_price(row)
        offset += 24
        time.sleep(delay)
    log(f"jumbo: {len(rows)} producten, {pages} pagina's")
    return list(rows.values()), {"pages": pages, "url": BASE}
