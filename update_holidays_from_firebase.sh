#!/usr/bin/env bash
# Refresh holidays from Firebase, snapshot them, and sync into both bot copies.
# Usage:
#   FIREBASE_URL="https://gen-lang-client-0034763265-default-rtdb.firebaseio.com/.json" ./update_holidays_from_firebase.sh
# If FIREBASE_URL is not set, the default above is used.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
URL="${FIREBASE_URL:-https://gen-lang-client-0034763265-default-rtdb.firebaseio.com/.json}"

ROOT="$ROOT" URL="$URL" python3 - <<'PY'
import datetime
import json
import os
import pathlib
import sys
import urllib.request

root = pathlib.Path(os.environ["ROOT"])
url = os.environ["URL"]

try:
    with urllib.request.urlopen(url) as resp:
        raw = resp.read()
except Exception as exc:  # pragma: no cover
    sys.exit(f"Failed to download holidays from {url}: {exc}")

try:
    data = json.loads(raw)
except Exception as exc:  # pragma: no cover
    sys.exit(f"Downloaded data is not valid JSON: {exc}")

holidays = data.get("holidays", data)
if not isinstance(holidays, (list, dict)):  # pragma: no cover
    sys.exit("Expected a list or dict of holidays under 'holidays' or at root.")

if isinstance(holidays, list):
    payload = {"holidays": holidays}
    holiday_count = len(holidays)
else:
    payload = {"holidays": holidays}
    holiday_count = sum(len(items) for items in holidays.values() if isinstance(items, list))

# Keep the floating (rule-dated) holidays: the site, both bots, and
# generate_sitemaps.py all resolve their dates from this node.
floating = data.get("floatingHolidays") if isinstance(data, dict) else None
if floating:
    payload["floatingHolidays"] = floating

timestamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
snap_path = root / f"holidays_snapshot_{timestamp}.json"
out_path = root / "holidays.json"
bot_path = root / "bot" / "holidays.json"
slack_bot_path = root / "slack-bot" / "holidays.json"

# Write a pretty snapshot for diffing and archival.
snap_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))

# Write the canonical file used by the site generator.
out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))

# Keep both bot copies in sync.
bot_path.write_text(out_path.read_text())
slack_bot_path.write_text(out_path.read_text())

print(f"Fetched {holiday_count} holidays")
print(f"Snapshot saved to {snap_path.name}")
print(f"Kept {len(payload.get('floatingHolidays', {}))} floating holidays")
print("Updated holidays.json, bot/holidays.json, and slack-bot/holidays.json")
PY

# Rebuild the Holidle game puzzles (play/puzzles.json) from the fresh holidays.json.
# Existing puzzle numbers stay the same; new holidays are added to the end of the queue.
python3 "$ROOT/build_game_puzzles.py"

# Rebuild the calendar subscription feeds (calendar/*.ics) and the embed widget data (embed/days.json).
python3 "$ROOT/build_feeds.py"

# Put each holiday's tagline on its page (card lead line + meta/og descriptions). Idempotent.
python3 "$ROOT/apply_taglines.py"
