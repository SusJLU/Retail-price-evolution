# Prijsmonitor vlees

Wekelijkse prijsmonitor van vers vlees, kip, gehakt, worst en burgers bij Nederlandse supermarkten. Producten worden
over winkels heen gekoppeld op diersoort, product (bijv. kipdijfilet) en gewicht (binnen ±15%), en vergeleken op €/kg.

## Bronnen

| Winkel | Bron | Opmerking |
|---|---|---|
| Jumbo | jumbo.com (categoriepagina's, `__NUXT_DATA__`) | zelfde werkwijze als de eerdere weekrun; vóór W44 aangevuld uit Checkjebon |
| Aldi | aldi.nl (subpagina's, `__NEXT_DATA__`) | zelfde werkwijze als de eerdere weekrun; vanaf W44 |
| Dirk | dirk.nl | vanaf W51 |
| DekaMarkt | dekamarkt.nl (zelfde platform als Dirk) | vanaf W51 |
| Plus | plus.nl via Playwright (`scrapers/plus.js`) | vanaf W51 |
| Lidl, Spar, Vomar | [Checkjebon](https://github.com/supermarkt/checkjebon)-dataset (MIT) | geen actie-info; Lidl-gewichten soms onvolledig |
| Albert Heijn | — | ah.nl blokkeert geautomatiseerde toegang en de Checkjebon-data voor AH is sinds dec 2025 bevroren. Structuur staat klaar om AH toe te voegen zodra er een legitieme bron is. |
| Hoogvliet | — | botbescherming; Checkjebon-data bevroren |

## Werking

```
scripts/weekly.sh
  prijsmonitor.scrape   -> data/raw/<week>/<winkel>.json        (niet in git)
  prijsmonitor.ingest   -> data/weekly/<week>.csv.gz             (alle opgehaalde producten, in git)
  prijsmonitor.build    -> out/dashboard/{products,prices,runs}.csv
  prijsmonitor.excel    -> out/Prijsmonitor-vlees-<week>.xlsx
```

* `taxonomy.py` — indeling: scope (vers / bewerkt), diersoort, product, gekruid, bio, Beter Leven, mager, herkomst,
  ras, huismerk. Vleeswaren, vis, vega, maaltijden en non-food vallen buiten scope.
* `build.py` — groepen (zelfde diersoort+product+gekruid+bio+mager, gewicht grootste/kleinste ≤ 1,35),
  actieprijs (ook "2 voor €5", "1+1 gratis", "2e halve prijs"), €/kg, plausibiliteitscontrole op €/kg.
* Biologisch wordt alleen met biologisch vergeleken; Beter Leven-sterren zijn extra informatie.

Historie: `scripts/backfill_claudetest.py` (eerdere weekruns W44–W50) en `scripts/backfill_checkjebon.py`
(Checkjebon git-historie, 2026-W01 t/m W50).

## Uitvoer

* Dashboard: claude.ai-artifact "Prijsmonitor vlees" (pagina in `dashboard/index.html`; gegevens = de bestanden in
  `out/dashboard/`, elke week opnieuw geüpload).
* Excel: `rapporten/Prijsmonitor-vlees.xlsx` (elke week overschreven; oude versies staan in de git-historie).
