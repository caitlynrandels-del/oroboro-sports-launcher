#!/bin/bash
# Restartable starter for the live in-game poller.
# The 7:30 AM America/Chicago daily routine should call this after daily_run.py
# (or while waiting for today's seal). If a healthy live_run is already up, this
# exits 0 without starting a second process. If the box was replaced, or the
# previous process died, it starts a new one.
#
# Usage: out/daily/start_live.sh [--date YYYY-MM-DD] [--interval 60]
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
# repo root is two levels up from out/daily
REPO="${OROBORO_REPO:-$(cd "$HERE/../.." && pwd)}"
WORK="${OROBORO_WORK:-/workspace/oroboro-sports}"
export OROBORO_REPO="$REPO"
export OROBORO_WORK="$WORK"
export TZ=America/Chicago

DATE_ARG=()
INTERVAL=60
while [[ $# -gt 0 ]]; do
  case "$1" in
    --date) DATE_ARG=(--date "$2"); shift 2 ;;
    --interval) INTERVAL="$2"; shift 2 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

HEALTH="$REPO/out/daily/live.health.json"
PIDFILE="$REPO/out/daily/live.pid"
LOGDIR="$WORK/daily_state"
mkdir -p "$LOGDIR" "$REPO/out/daily"
RUNLOG="$LOGDIR/live_run.log"

is_healthy() {
  local pid=""
  if [[ -f "$PIDFILE" ]]; then
    pid=$(tr -d ' \n' < "$PIDFILE" || true)
  fi
  if [[ -z "$pid" && -f "$HEALTH" ]]; then
    pid=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('pid') or '')" "$HEALTH" 2>/dev/null || true)
  fi
  if [[ -z "$pid" ]]; then
    return 1
  fi
  if ! kill -0 "$pid" 2>/dev/null; then
    return 1
  fi
  # process should be our live_run
  if [[ -r "/proc/$pid/cmdline" ]] && ! tr '\0' ' ' < "/proc/$pid/cmdline" | grep -q "live_run.py"; then
    return 1
  fi
  # health file should have been updated in the last 10 minutes (waiting or polling)
  if [[ -f "$HEALTH" ]]; then
    python3 - << PY
import json, datetime, sys
from zoneinfo import ZoneInfo
p = json.load(open("$HEALTH"))
ts = p.get("updated_at_America_Chicago") or ""
status = p.get("status") or ""
if status in ("idle_exit",):
    sys.exit(2)  # finished; caller may start a new day
try:
    t = datetime.datetime.fromisoformat(ts)
    if t.tzinfo is None:
        t = t.replace(tzinfo=ZoneInfo("America/Chicago"))
    age = (datetime.datetime.now(ZoneInfo("America/Chicago")) - t).total_seconds()
except Exception:
    sys.exit(1)
sys.exit(0 if age < 600 else 1)
PY
    local rc=$?
    if [[ $rc -eq 2 ]]; then
      return 2
    fi
    if [[ $rc -ne 0 ]]; then
      return 1
    fi
  fi
  return 0
}

if is_healthy; then
  echo "live_run already healthy (pid $(cat "$PIDFILE" 2>/dev/null || echo '?'))"
  exit 0
fi
rc=$?
# rc 2 = idle_exit: only restart if today's seal exists and games may still be on
# For a simple routine: if idle_exit for today, do not restart; if a new date, start.
if [[ $rc -eq 2 ]]; then
  echo "live_run already finished for its date (idle_exit). Not restarting."
  # If the health date is not today, fall through and start.
  today=$(date +%F)
  hdate=$(python3 -c "import json; print(json.load(open('$HEALTH')).get('date') or '')" 2>/dev/null || true)
  if [[ -n "$hdate" && "$hdate" == "$today" && ${#DATE_ARG[@]} -eq 0 ]]; then
    exit 0
  fi
fi

echo "starting live_run.py date=${DATE_ARG[*]:-today} interval=$INTERVAL repo=$REPO"
nohup python3 "$HERE/live_run.py" "${DATE_ARG[@]}" --interval "$INTERVAL" --work-root "$WORK" --repo-root "$REPO" \
  >> "$RUNLOG" 2>&1 &
echo $! > "$PIDFILE"
sleep 1
if kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "started pid $(cat "$PIDFILE") log $RUNLOG health $HEALTH"
  exit 0
fi
echo "failed to start; see $RUNLOG" >&2
exit 1
