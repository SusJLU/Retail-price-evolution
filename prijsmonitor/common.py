"""Gedeelde hulpfuncties: HTTP, gewicht uit tekst, weeknummers, Nuxt-payloads."""
import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

# Kolommen van een ruwe snapshot-regel (één product, één winkel, één week).
RAW_FIELDS = [
    "week", "date", "store", "sku", "name", "brand", "size", "weight_g", "weight_est",
    "price", "promo_price", "promo_text", "unit_price", "logos", "source_category", "url", "source",
]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def get(url, tries=3, timeout=45, headers=None):
    """GET met nette User-Agent en eenvoudige retry. Geeft (status, tekst)."""
    h = {"User-Agent": UA, "Accept-Language": "nl-NL,nl;q=0.9"}
    h.update(headers or {})
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return e.code, ""
            time.sleep(2 * (t + 1))
        except Exception:  # netwerkfout: opnieuw proberen
            time.sleep(2 * (t + 1))
    return 0, ""


def iso_week(d=None):
    d = d or datetime.date.today()
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def monday_of(week):
    y, w = week.split("-W")
    return datetime.date.fromisocalendar(int(y), int(w), 1)


_NUM = r"(\d+(?:[.,]\d+)?)"


def parse_weight_g(*texts):
    """Gewicht in gram uit omschrijvingen zoals '2 x 100 g', 'ca. 405 g', '1,2 kg', 'Per 350 g',
    '4 stuks, 450 g'. Geeft None als er geen gewicht in staat (bijv. '2 stuks')."""
    for text in texts:
        if not text:
            continue
        t = str(text).lower().replace(" ", " ")
        m = re.search(r"(\d+)\s*[x×]\s*" + _NUM + r"\s*(kg|kilo|gram|gr|g)\b", t)
        if m:
            n, q, u = int(m.group(1)), float(m.group(2).replace(",", ".")), m.group(3)
            return round(n * q * (1000 if u in ("kg", "kilo") else 1))
        ms = re.findall(_NUM + r"\s*(kilo|kg|gram|gr|g)\b", t)
        if ms:
            q, u = ms[-1]
            v = float(q.replace(",", "."))
            g = round(v * (1000 if u in ("kg", "kilo") else 1))
            if 5 <= g <= 20000:
                return g
    return None


def fill_weight_from_unit_price(row):
    """Als er geen gewicht in de naam staat: gewicht = prijs / kiloprijs."""
    if row.get("weight_g") is None and row.get("price") and row.get("unit_price"):
        g = round(row["price"] / row["unit_price"] * 1000)
        if 20 <= g <= 10000:
            row["weight_g"] = g
            row["weight_est"] = True
    return row


def nuxt_payload(html):
    """Decodeert een Nuxt 3 __NUXT_DATA__ payload. Geeft (arr, resolve) met een
    resolve(i, maxdepth) die verwijzingen oplost (met dieptegrens, want de payload hergebruikt objecten)."""
    m = re.search(r'id="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return [], None
    arr = json.loads(m.group(1))
    wrap = ("ShallowReactive", "Reactive", "Ref", "ShallowRef", "Set", "EmptyRef", "EmptyShallowRef")

    def resolve(i, maxdepth=8, d=0):
        if d > maxdepth or not isinstance(i, int) or i >= len(arr):
            return None
        v = arr[i]
        if isinstance(v, dict):
            return {k: resolve(x, maxdepth, d + 1) for k, x in v.items()}
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in wrap:
                return resolve(v[1], maxdepth, d + 1) if len(v) > 1 else None
            return [resolve(x, maxdepth, d + 1) for x in v]
        return v

    return arr, resolve


def num(v):
    if v is None or v == "":
        return None
    try:
        return round(float(str(v).replace(",", ".")), 4)
    except ValueError:
        return None
