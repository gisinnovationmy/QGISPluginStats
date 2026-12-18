"""Backfill daily history from the Hub's public Metabase analytics.

The collector only stores cumulative totals from the day it first ran.
This script fetches real per-day download counts from the "Download Stats"
public dashboard (card 84, "Download Trend") and rebuilds the cumulative
series for every day before the earliest collector snapshot.

Metabase totals can differ from the Hub counter by ~0.5% (e.g. downloads of
later-deleted versions), so the series is scaled to end exactly at the Hub
total recorded by the earliest snapshot.
"""

import json
import urllib.request
from datetime import date, timedelta

from collector import OUT, PACKAGES, write_history

METABASE_TREND_URL = (
    "https://plugins.qgis.org/metabase/api/public/dashboard/"
    "2c2d25b4-5288-43da-8247-8122a2395476/dashcard/99/card/84/json"
)
RANGE_START = "2020-01-01"


def fetch_daily_counts(package, end_date):
    """Return {iso_date: downloads_that_day} from the Download Trend card."""
    body = json.dumps(
        {
            "parameters": [
                {"id": "193f985e", "type": "string/=", "value": package},
                {
                    "id": "ce07c624",
                    "type": "date/all-options",
                    "value": f"{RANGE_START}~{end_date}",
                },
            ]
        }
    ).encode()
    req = urllib.request.Request(
        METABASE_TREND_URL,
        data=body,
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
    )
    rows = json.load(urllib.request.urlopen(req, timeout=60))
    return {r["Download Date: Day"]: r["Sum of Download Count"] for r in rows}


def cumulative_series(daily, first_date, last_date, target_total):
    """Daily cumulative (date, total) pairs scaled to end at target_total."""
    raw_sum = sum(daily.values())
    scale = target_total / raw_sum if raw_sum else 1.0
    series, cum = [], 0.0
    day = first_date
    while day <= last_date:
        cum += daily.get(day.isoformat(), 0) * scale
        series.append((day.isoformat(), round(cum)))
        day += timedelta(days=1)
    return series


def fill_before_first(package, plugins_by_date, first_snap, daily, target):
    first_row = date.fromisoformat(min(daily))
    filled = 0
    for ds, cum in cumulative_series(daily, first_row, first_snap - timedelta(days=1), target):
        d = date.fromisoformat(ds)
        if first_row <= d < first_snap:
            plugins_by_date.setdefault(ds, {})[package] = cum
            filled += 1
    return filled


def fill_gap_days(package, plugins_by_date, daily):
    """Fill missing days between recorded snapshots, anchored per segment."""
    val_dates = sorted(d for d, pl in plugins_by_date.items() if package in pl)
    filled = 0
    for s, e in zip(val_dates, val_dates[1:]):
        vs, ve = plugins_by_date[s].get(package), plugins_by_date[e].get(package)
        gap = (date.fromisoformat(e) - date.fromisoformat(s)).days
        if gap <= 1 or vs is None or ve is None:
            continue
        seg_days = [date.fromisoformat(s) + timedelta(days=i) for i in range(1, gap)]
        seg_m = [daily.get(d.isoformat(), 0) for d in seg_days] + [daily.get(e, 0)]
        raw = sum(seg_m)
        scale = (ve - vs) / raw if raw else 0.0
        cum = vs
        for i, d in enumerate(seg_days):
            cum += seg_m[i] * scale
            plugins_by_date.setdefault(d.isoformat(), {})[package] = round(cum)
            filled += 1
    return filled


def backfill_package(package, plugins_by_date, first_snap, last_snap):
    target = plugins_by_date[last_snap].get(package, 0)
    daily = fetch_daily_counts(package, last_snap)
    if not daily:
        print(f"  {package}: no Metabase rows, skipped")
        return
    before = fill_before_first(package, plugins_by_date, first_snap, daily, target)
    gaps = fill_gap_days(package, plugins_by_date, daily)
    print(f"  {package}: filled {before} days before first snapshot, {gaps} gap days")


def main():
    history = json.loads(OUT.read_text()) if OUT.exists() else []
    if not history:
        raise SystemExit("history.json is empty - run collector.py first")
    plugins_by_date = {h["date"]: dict(h["plugins"]) for h in history}
    snap_dates = sorted(plugins_by_date)
    first_snap = date.fromisoformat(snap_dates[0])
    last_snap = snap_dates[-1]
    print(f"snapshots: {snap_dates[0]}..{last_snap}, backfilling before {first_snap}")
    for package in PACKAGES:
        backfill_package(package, plugins_by_date, first_snap, last_snap)
    merged = [
        {"date": d, "plugins": plugins_by_date[d]} for d in sorted(plugins_by_date)
    ]
    write_history(merged)
    print(f"history.json now spans {merged[0]['date']}..{merged[-1]['date']} "
          f"({len(merged)} days)")


if __name__ == "__main__":
    main()
