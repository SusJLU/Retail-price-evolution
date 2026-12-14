"""Plus: roept plus.js (headless browser via Playwright) aan en zet de uitvoer om naar ruwe regels."""
import json
import re
import pathlib
import subprocess
import tempfile

from prijsmonitor.common import log, num, parse_weight_g

HERE = pathlib.Path(__file__).parent


def _logos(p):
    out = []
    for grp in (p.get("Logos") or {}).values():
        for l in (grp or {}).get("List") or []:
            name = (l.get("Name") or l.get("LongDescription") or "").strip()
            if name:
                out.append(name)
    return out


def convert(data):
    rows = []
    for p in data.get("products", []):
        price = num(p.get("OriginalPrice"))
        new = num(p.get("NewPrice"))
        promo = new if new and price and 0 < new < price else None
        subtitle = p.get("Product_Subtitle") or ""
        name = p.get("Name") or ""
        cats = [c.get("Name") for c in (p.get("Categories") or {}).get("List") or [] if c.get("Name")]
        per_kg = bool(re.search(r"per (kilo|kg)\b", subtitle.lower()))
        w = None if per_kg else parse_weight_g(subtitle, name)
        rows.append({
            "store": "Plus", "sku": str(p.get("SKU")), "name": name, "brand": p.get("Brand") or "",
            "size": subtitle, "weight_g": w,
            "price": price, "promo_price": promo,
            "promo_text": (p.get("PromotionLabel") or p.get("PromotionBasedLabel") or "") if promo or p.get("PromotionLabel") else "",
            "unit_price": price if per_kg else (round(price / w * 1000, 2) if price and w else None),
            "logos": "|".join(_logos(p)),
            "source_category": " > ".join(cats),
            "url": "https://www.plus.nl/product/" + (p.get("Slug") or ""),
            "source": "plus.nl",
        })
    return rows


def scrape():
    with tempfile.TemporaryDirectory() as td:
        out = pathlib.Path(td) / "plus.json"
        r = subprocess.run(["node", str(HERE / "plus.js"), str(out)], capture_output=True, text=True, timeout=900)
        log(r.stderr.strip())
        if not out.exists():
            return [], {"error": r.stderr.strip()[-500:]}
        data = json.loads(out.read_text())
    rows = convert(data)
    return rows, {"url": data.get("url"), "pages": data.get("pages"), "total_items": data.get("total_items")}
