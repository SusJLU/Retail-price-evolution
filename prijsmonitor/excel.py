"""Excel-export voor de wekelijkse mail: out/Prijsmonitor-vlees-<week>.xlsx

Tabbladen:
  Overzicht     per winkel: producten, acties, prijsstijgingen/-dalingen t.o.v. vorige week, bron
  Vergelijking  gekoppelde groepen (≥2 winkels): €/kg per winkel, goedkoopste, spreiding
  <winkel>      per winkel alle actieve producten met prijzen van de laatste 12 weken als kolommen
  Wijzigingen   alle prijswijzigingen deze week
  Historie      alle prijsregels (lang formaat)

Gebruik: python3 -m prijsmonitor.excel   (na prijsmonitor.build)
"""
import pathlib

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = pathlib.Path(__file__).resolve().parent.parent
DASH = ROOT / "out" / "dashboard"
STORE_ORDER = ["Albert Heijn", "Jumbo", "Aldi", "Lidl", "Dirk", "Plus", "DekaMarkt", "Spar", "Vomar"]
HEAD = PatternFill("solid", fgColor="1F3A5F")


def _fmt(ws, widths=None):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEAD
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for i, col in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), 1):
        w = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[get_column_letter(i)].width = min(max(8, w + 2), (widths or {}).get(i, 48))


def build_excel():
    prod = pd.read_csv(DASH / "products.csv", dtype={"sku": str})
    prices = pd.read_csv(DASH / "prices.csv")
    runs = pd.read_csv(DASH / "runs.csv")
    week = prices["week"].max()
    act = prod[prod["actief"] == "ja"].copy()
    stores = [s for s in STORE_ORDER if s in set(act["winkel"])]

    # Overzicht
    rows = []
    for s in STORE_ORDER:
        a = act[act["winkel"] == s]
        r = runs[(runs["week"] == week) & (runs["winkel"] == s)]
        rows.append({
            "winkel": s, "producten (vlees in scope)": len(a),
            "in actie": int(a["actieprijs"].notna().sum()),
            "duurder dan vorige week": int((a["verschil"] > 0).sum()),
            "goedkoper dan vorige week": int((a["verschil"] < 0).sum()),
            "huismerk %": round((a["huismerk"] == "ja").mean() * 100) if len(a) else None,
            "bio %": round((a["bio"] == "ja").mean() * 100) if len(a) else None,
            "bron": r["bron"].iloc[0] if len(r) else "",
        })
    overzicht = pd.DataFrame(rows)

    # Vergelijking
    g = act[act["groep_id"].notna() & act["kgprijs"].notna()]
    best = g.sort_values("kgprijs").groupby(["groep", "winkel"]).first().reset_index()
    piv = best.pivot(index="groep", columns="winkel", values="kgprijs")
    piv = piv[[s for s in stores if s in piv.columns]]
    piv = piv[piv.notna().sum(axis=1) >= 2]
    meta = g.groupby("groep")[["diersoort", "product"]].first()
    verg = meta.join(piv, how="inner")
    verg["goedkoopste"] = piv.idxmin(axis=1)
    verg["laagste €/kg"] = piv.min(axis=1)
    verg["hoogste €/kg"] = piv.max(axis=1)
    verg["spreiding %"] = ((piv.max(axis=1) / piv.min(axis=1) - 1) * 100).round(0)
    verg = verg.reset_index().sort_values(["diersoort", "product", "groep"])

    # Wijzigingen
    wijz = act[act["verschil"].fillna(0) != 0][["winkel", "naam", "diersoort", "product", "inhoud", "vorige_prijs",
                                                "prijs", "verschil", "verschil_pct", "kgprijs", "url"]]
    wijz = wijz.sort_values("verschil_pct")

    out = ROOT / "out" / f"Prijsmonitor-vlees-{week}.xlsx"
    last12 = sorted(prices["week"].unique())[-12:]
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        overzicht.to_excel(xw, sheet_name="Overzicht", index=False)
        verg.to_excel(xw, sheet_name="Vergelijking", index=False)
        for s in stores:
            a = act[act["winkel"] == s]
            pw = prices[prices["pid"].isin(a["pid"]) & prices["week"].isin(last12)]
            wide = pw.pivot(index="pid", columns="week", values="prijs")
            t = a.set_index("pid")[["naam", "merk", "diersoort", "product", "inhoud", "gewicht_g", "welzijn", "bio",
                                    "groep", "actieprijs", "kgprijs"]].join(wide).reset_index(drop=True)
            t.to_excel(xw, sheet_name=s[:31], index=False)
        wijz.to_excel(xw, sheet_name="Wijzigingen", index=False)
        recent = sorted(prices["week"].unique())[-26:]
        hist = prices[prices["week"].isin(recent)].merge(prod[["pid", "winkel", "naam", "diersoort", "product"]], on="pid")
        hist[["week", "winkel", "naam", "diersoort", "product", "prijs", "actieprijs", "kgprijs", "bron"]].to_excel(
            xw, sheet_name="Historie", index=False)
        for ws in xw.book.worksheets:
            _fmt(ws)
    write_summary(week, overzicht, verg, wijz, act)
    print("excel:", out)
    return out


def write_summary(week, overzicht, verg, wijz, act):
    """Korte samenvatting (markdown) voor de wekelijkse mail: out/samenvatting.md"""
    lines = [f"# Prijsmonitor vlees, week {week}", ""]
    for _, r in overzicht.iterrows():
        if r["producten (vlees in scope)"]:
            lines.append(f"- {r['winkel']}: {r['producten (vlees in scope)']} producten, {r['in actie']} in actie, "
                         f"{r['duurder dan vorige week']} duurder, {r['goedkoper dan vorige week']} goedkoper")
        else:
            lines.append(f"- {r['winkel']}: {r['bron']}")
    lines += ["", f"Gekoppelde groepen (2+ winkels): {len(verg)}", ""]
    if len(wijz):
        lines.append("Grootste prijswijzigingen:")
        top = pd.concat([wijz.head(5), wijz.tail(5)]).drop_duplicates()
        for _, r in top.iterrows():
            lines.append(f"- {r['winkel']} {r['naam']}: {r['vorige_prijs']:.2f} -> {r['prijs']:.2f} ({r['verschil_pct']:+.1f}%)")
    promo = act[act["actieprijs"].notna()].copy()
    if len(promo):
        promo["k"] = 1 - promo["actieprijs"] / promo["prijs"]
        lines += ["", "Diepste acties:"]
        for _, r in promo.sort_values("k", ascending=False).head(5).iterrows():
            lines.append(f"- {r['winkel']} {r['naam']}: {r['prijs']:.2f} -> {r['actieprijs']:.2f} (-{r['k'] * 100:.0f}%)")
    (ROOT / "out" / "samenvatting.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build_excel()
