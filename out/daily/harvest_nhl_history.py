#!/usr/bin/env python3
"""Harvest completed NHL games from the free NHL api-web play-by-play and store
snapshot rows (no raw files) in <work-root>/public_data/bb_hist/nhl_api.jsonl.
Real history only. SPECULATIVE MODELING ONLY. Not betting or financial advice.
usage: harvest_nhl_history.py --season 2025 --first 1 --last 1312
"""
import argparse, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_stats as LS

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"


def fetch(gid):
    for a in range(3):
        try:
            with urlopen(Request(f"https://api-web.nhle.com/v1/gamecenter/{gid}/play-by-play", headers={"User-Agent": UA}), timeout=40) as r:
                return LS.nhl_game_rows(json.load(r))
        except Exception as e:
            if "404" in str(e):
                return []
            time.sleep(1 + a)
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, required=True)
    ap.add_argument("--work-root", default="/workspace/oroboro-sports")
    a = ap.parse_args()
    out_dir = os.path.join(a.work_root, "public_data", "bb_hist")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "nhl_api.jsonl")
    done = set()
    if os.path.exists(out):
        done = {str(json.loads(l)["gid"]) for l in open(out) if l.strip()}
    ids = [f"{a.season}02{n:04d}" for n in range(a.first, a.last + 1)]
    ids = [i for i in ids if i not in done]
    n = 0
    with ThreadPoolExecutor(max_workers=8) as ex, open(out, "a") as f:
        for rows in ex.map(fetch, ids):
            for r in rows:
                f.write(json.dumps(r) + "\n")
            n += bool(rows)
    print("season", a.season, "games with rows", n, "of", len(ids))


if __name__ == "__main__":
    main()
