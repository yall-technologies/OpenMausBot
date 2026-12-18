#!/bin/sh
# Fixture night: the proxy log shows a refused cloud call and no outbound connect.
set -eu
cd "$(dirname "$0")/../.."
TMP=$(mktemp -d)
STUB=
CRASH=
PAUSE=
cleanup() {
  if [ -n "$STUB" ]; then
    kill "$STUB" 2>/dev/null || true
  fi
  rm -rf "$TMP" "$CRASH" "$PAUSE"
}
trap cleanup EXIT
python3 tests/plant_night.py "$TMP" >/dev/null
python3 - "$TMP" <<'PY' &
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "tests")
sys.path.insert(0, ".")
from council_stub import start
from plant_night import REPLY

studio = Path(sys.argv[1]) / "studio"
server = start(REPLY)
config = json.loads(Path("control/night_council.json").read_text())
port = server.server_address[1]
for seat in config["lenses"]:
    seat["port"] = port
config["chairman"]["port"] = port
(studio / "control" / "night_council.json").write_text(json.dumps(config))
Path(sys.argv[1], "ready").write_text("ready\n")
time.sleep(60)
PY
STUB=$!
ready=0
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  if [ -f "$TMP/ready" ]; then
    ready=1
    break
  fi
  sleep 0.1
done
if [ "$ready" -ne 1 ]; then
  kill "$STUB" 2>/dev/null || true
  echo "council stub did not start" >&2
  exit 1
fi
python3 bin/night --db "$TMP/tracker.db" --root "$TMP/studio" --now "2026-12-18 01:00:00"
kill "$STUB" 2>/dev/null || true
STUB=
LOG="$TMP/studio/reports/night/2026-12-18/proxy.log"
grep -q "refused cloud" "$LOG"
if grep -q "connect " "$LOG"; then
  echo "a request left the machine" >&2
  exit 1
fi
PACKS=$(find "$TMP/studio/reports/night/2026-12-18" -name '*.md' | wc -l)
if [ "$PACKS" -ne 13 ]; then
  echo "expected 13 day packs, found $PACKS" >&2
  exit 1
fi
python3 - "$TMP" <<'PY'
import sys
from pathlib import Path
root = Path(sys.argv[1]) / "studio" / "reports" / "night" / "2026-12-18"
for path in root.glob("*.md"):
    if len(path.read_text().split()) > 6000:
        raise SystemExit(f"{path.name} is over 6,000 tokens")
PY
grep -q "canary caught" "$TMP/studio/reports/daily/2026-12-18.md"
grep -q "dropped " "$TMP/studio/reports/night/2026-12-18/night.log"
python3 - "$TMP/tracker.db" <<'PY'
import sqlite3
import sys
conn = sqlite3.connect(sys.argv[1])
first = conn.execute("SELECT complaint_id FROM improvements ORDER BY rowid").fetchone()
untagged = conn.execute(
    "SELECT COUNT(*) FROM open_failures WHERE failure_ref NOT IN (SELECT failure_ref FROM root_causes)"
).fetchone()[0]
if first is None or first[0] != "said5" or untagged != 0:
    raise SystemExit(f"improvements {first} untagged {untagged}")
PY
CRASH=$(mktemp -d)
python3 tests/plant_night.py "$CRASH" >/dev/null
python3 bin/night --db "$CRASH/tracker.db" --root "$CRASH/studio" --now "2026-12-18 01:00:00" --crash-after 2
python3 - "$CRASH/tracker.db" <<'PY'
import sqlite3
import sys
conn = sqlite3.connect(sys.argv[1])
first = conn.execute("SELECT state FROM events WHERE kind = 'audit' AND step_seq = 1").fetchone()[0]
second = conn.execute("SELECT state FROM events WHERE kind = 'audit' AND step_seq = 2").fetchone()[0]
if first != "done" or second != "claimed":
    raise SystemExit(f"{first} {second}")
PY
python3 bin/night --db "$CRASH/tracker.db" --root "$CRASH/studio" --now "2026-12-18 01:00:00"
python3 - "$CRASH/tracker.db" <<'PY'
import sqlite3
import sys
conn = sqlite3.connect(sys.argv[1])
second = conn.execute("SELECT state FROM events WHERE kind = 'audit' AND step_seq = 2").fetchone()[0]
if second != "done":
    raise SystemExit(second)
PY
PAUSE=$(mktemp -d)
python3 tests/plant_night.py "$PAUSE" --queued >/dev/null
python3 bin/night --db "$PAUSE/tracker.db" --root "$PAUSE/studio" --now "2026-12-18 01:00:00"
grep -q "paused before model call" "$PAUSE/studio/reports/night/2026-12-18/night.log"
python3 - "$PAUSE/tracker.db" <<'PY'
import sqlite3
import sys
conn = sqlite3.connect(sys.argv[1])
row = conn.execute("SELECT state FROM events WHERE kind = 'audit' AND step_seq = 4").fetchone()
if row is not None:
    raise SystemExit("stage 4 started")
conn.execute("UPDATE events SET state = 'done' WHERE id = 'build1'")
conn.commit()
PY
python3 bin/night --db "$PAUSE/tracker.db" --root "$PAUSE/studio" --now "2026-12-18 01:00:00"
python3 - "$PAUSE/tracker.db" <<'PY'
import sqlite3
import sys
conn = sqlite3.connect(sys.argv[1])
state = conn.execute("SELECT state FROM events WHERE kind = 'audit' AND step_seq = 4").fetchone()[0]
if state != "done":
    raise SystemExit(state)
PY
echo "night fixture passed"
