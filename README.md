# QGIS Plugin Download Stats (local)

Auto-tracking daily download counts for GIS Innovation Sdn. Bhd. plugins on
[plugins.qgis.org](https://plugins.qgis.org), with a local dashboard.
Runs entirely on this machine — no GitHub, no server.

## Plugins tracked

| Package | Plugin |
|---|---|
| `easyfeatureselection` | Easy Feature Selector |
| `featuretransfer` | Feature Transfer Tool |
| `random_points` | Random Point on Lines... |
| `qgisfmeformconnector` | QGIS-FME Form Connector |
| `qgisfmeformalgorithm` | QGIS-FME Form Connector Algorithm |
| `geoserverconnector` | Q2G - QGIS to GeoServer Connector |
| `qgisfmeflowconnector` | QGIS-FME Flow Connector |
| `geoinbox` | GeoInbox |

## How it works

- `collector.py` fetches `https://plugins.qgis.org/plugins/<package>/json`
  for each plugin and appends a dated snapshot to `docs/data/history.json`
  (plus `history.js` for the dashboard).
- `backfill.py` (one-off) fetched real per-day download counts from the
  Hub's public Metabase "Download Stats" dashboard and rebuilt the daily
  history back to each plugin's first release (2024-10-18 onwards).
- `countries.py` fetches per-country download totals from the same
  dashboard into `docs/data/countries.json`/`countries.js`.
- A Windows scheduled task `QGIS-Plugin-Stats` runs `run_collector.bat`
  (collector + countries) daily at 08:30 and appends output to `collector.log`.
- `docs/index.html` renders the dashboard — **just double-click it**,
  no web server needed (Chart.js is bundled locally).

## Usage

```bash
# take a snapshot manually anytime
python collector.py

# open the dashboard
start docs/index.html
```

## Manage the scheduled task

```powershell
# view it
schtasks /query /tn "QGIS-Plugin-Stats" /v /fo list

# run it right now (test)
schtasks /run /tn "QGIS-Plugin-Stats"

# change to weekly (every Monday 08:30)
schtasks /create /tn "QGIS-Plugin-Stats" /tr "C:\Users\user\CascadeProjects\plugin-stats\run_collector.bat" /sc weekly /d MON /st 08:30 /f

# delete it
schtasks /delete /tn "QGIS-Plugin-Stats" /f
```

## Notes

- Counts are **plugin installs**, not unique users (reinstalls/upgrades count).
- Backfilled values come from Metabase daily counts scaled to match the Hub
  counter — Metabase overcounts by ~0.5% (it keeps records for downloads of
  versions later deleted). Snapshots recorded by `collector.py` are exact
  Hub totals.
- Re-run `python backfill.py` any time — it only fills days before the
  earliest collector snapshot and never overwrites recorded snapshots.
- The Hub blocks non-browser user agents — the script sends a `Mozilla/5.0`
  UA header; keep it if you modify the code.
- If the PC is off at 08:30 the run is skipped; in Task Scheduler you can
  tick "Run task as soon as possible after a scheduled start is missed".
- If you move this folder, re-run the `/create` command above with the new path.
