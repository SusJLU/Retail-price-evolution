#!/usr/bin/env bash
# Wekelijkse run: ophalen -> weekbestand -> dashboardbestanden + Excel.
# Gebruik: scripts/weekly.sh            (alle bronnen)
#          scripts/weekly.sh --only plus (één bron opnieuw)
set -euo pipefail
cd "$(dirname "$0")/.."
pip install -q -r requirements.txt 2>/dev/null || true
python3 -m prijsmonitor.scrape "$@"
python3 -m prijsmonitor.ingest
python3 -m prijsmonitor.build
python3 -m prijsmonitor.excel
mkdir -p rapporten
cp "$(ls -t out/Prijsmonitor-vlees-*.xlsx | head -1)" rapporten/Prijsmonitor-vlees.xlsx
