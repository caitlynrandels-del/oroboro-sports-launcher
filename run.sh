#!/usr/bin/env bash
# Oroboro Sports Launcher — NHL v1 (repo data) + v2 (public data, all sports).
# Re-run: sim -> build page -> serve.
# Speculative modeling only.
set -euo pipefail
cd "$(dirname "$0")"

locate_oro_repos() {
  if [ -n "${ORO_REPOS:-}" ]; then
    return
  fi
  if [ -d "$PWD/../oroboro-skeletal" ]; then
    export ORO_REPOS="$(cd .. && pwd)"
  elif [ -d "$PWD/vendor/oroboro-skeletal" ]; then
    export ORO_REPOS="$PWD/vendor"
  elif [ -d /workspace/oroboro-repos/oroboro-skeletal ]; then
    export ORO_REPOS=/workspace/oroboro-repos
  else
    echo "Need oroboro-skeletal (skeletal.py, diffusion.py)." >&2
    echo "Clone it as a sibling of this repo:" >&2
    echo "  git clone https://github.com/caitlynrandels-del/oroboro-skeletal.git ../oroboro-skeletal" >&2
    echo "Or set ORO_REPOS to the parent directory of oroboro-skeletal." >&2
    exit 1
  fi
}

locate_oro_repos

python3 sim/run_sim.py
python3 sim/charts.py
# Phase 2: public data (fetch once: python3 fetch/fetch_nhl.py && python3 fetch/fetch_others.py)
(cd sim && python3 adapt_nhl.py >/dev/null && python3 adapt_others.py && python3 history.py && python3 report.py >/dev/null)
python3 build.py

PORT="${PORT:-8765}"
if [ -x "$ORO_REPOS/oroboro-launcher/oro-v2/oro" ]; then
  exec bash "$ORO_REPOS/oroboro-launcher/oro-v2/oro" serve --no-browser --port "$PORT" "$(pwd)"
else
  echo "oroboro-launcher not found; serving with python3 -m http.server on :$PORT"
  exec python3 -m http.server "$PORT"
fi
