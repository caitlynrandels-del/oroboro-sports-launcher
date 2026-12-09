#!/usr/bin/env python3
"""Harvest completed NBA / NCAAM games from the free ESPN endpoints and rebuild
in-game running stat snapshots (FG%, 3PT%, FT%, rebounds, turnovers, fouls) from
the play-by-play. Output: <work-root>/public_data/bb_hist/<sport>.jsonl (one row per
snapshot). Real history only. SPECULATIVE MODELING ONLY. Not betting or financial advice.

usage: harvest_bb_history.py --sport nba|ncaam --start YYYYMMDD --end YYYYMMDD [--per-day N]
"""
import argparse, json, os, sys, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
PATH = {"nba": ("basketball/nba", ""), "ncaam": ("basketball/mens-college-basketball", "&groups=50")}
MIN_ATT = {"fg": 10, "3": 8, "ft": 6}   # min attempts per team before a % gap counts
PERIOD = {"nba": (720, 4), "ncaam": (1200, 2)}   # seconds per period, number of regulation periods


def get(url, tries=3):
    for a in range(tries):
        try:
            with urlopen(Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return json.load(r)
        except Exception:
            time.sleep(1 + a)
    return None


def mmss(s):
    try:
        if ":" not in str(s):
            return int(float(s))   # under a minute: "34.5"
        m, x = str(s).split(":")[:2]
        return int(m) * 60 + int(float(x))
    except Exception:
        return None


def apply_play(c, side, p, ty):
    """Update running tallies c[side] from one ESPN play (same code for history and live)."""
    pa = p.get("pointsAttempted") or 0
    if p.get("shootingPlay") and pa:
        made = bool(p.get("scoringPlay"))
        if pa == 1 or "Free Throw" in ty:
            c[side]["fta"] += 1; c[side]["ftm"] += made
        else:
            c[side]["fga"] += 1; c[side]["fgm"] += made
            if pa == 3:
                c[side]["a3"] += 1; c[side]["m3"] += made
    elif "Rebound" in ty:
        c[side]["reb"] += 1
    elif "Turnover" in ty:
        c[side]["tov"] += 1
    elif "Foul" in ty:
        c[side]["foul"] += 1


def live_features(summary):
    """Play-derived running features for the current moment (matches the training definition)."""
    comp = summary["header"]["competitions"][0]
    inv = {str(c["id"]): c["homeAway"] for c in comp["competitors"]}
    c = {s: dict(fgm=0, fga=0, m3=0, a3=0, ftm=0, fta=0, reb=0, tov=0, foul=0) for s in ("home", "away")}
    for p in summary.get("plays") or []:
        side = inv.get(str((p.get("team") or {}).get("id")))
        if side:
            apply_play(c, side, p, ((p.get("type") or {}).get("text") or ""))
    return c


def snapshots(sport, summary, step=120):
    comp = summary["header"]["competitions"][0]
    ids = {c["homeAway"]: str(c["id"]) for c in comp["competitors"]}
    inv = {v: k for k, v in ids.items()}
    plays = summary.get("plays") or []
    if len(plays) < 100:
        return []
    last = plays[-1]
    hs, as_ = last.get("homeScore"), last.get("awayScore")
    if hs is None or as_ is None or hs == as_:
        return []
    y = 1 if hs > as_ else 0
    plen, nper = PERIOD[sport]
    reg = plen * nper
    c = {s: dict(fgm=0, fga=0, m3=0, a3=0, ftm=0, fta=0, reb=0, tov=0, foul=0) for s in ("home", "away")}
    score = [0, 0]
    rows, nxt = [], step
    date = (comp.get("date") or "")[:10].replace("-", "")
    def emit(t_el):
        def dp(k_m, k_a, min_att):
            # percentage gap only once both teams have enough attempts; otherwise neutral (0.0)
            h_, a_ = c["home"], c["away"]
            if h_[k_a] < min_att or a_[k_a] < min_att:
                return 0.0
            return h_[k_m] / h_[k_a] - a_[k_m] / a_[k_a]
        rows.append(dict(date=date, y=y, gid=str(comp.get("id") or summary["header"].get("id")),
                         margin=score[0] - score[1], frac=max(0.0, min(1.0, 1 - t_el / reg)),
                         f=dict(fg_pct_diff=dp("fgm", "fga", MIN_ATT["fg"]), three_pct_diff=dp("m3", "a3", MIN_ATT["3"]), ft_pct_diff=dp("ftm", "fta", MIN_ATT["ft"]),
                                reb_diff=c["home"]["reb"] - c["away"]["reb"], tov_diff=c["home"]["tov"] - c["away"]["tov"],
                                foul_diff=c["home"]["foul"] - c["away"]["foul"])))
    for p in plays:
        per = (p.get("period") or {}).get("number") or 1
        if per > nper:
            break
        rem = mmss((p.get("clock") or {}).get("displayValue"))
        if rem is None:
            continue
        t_el = (per - 1) * plen + (plen - rem)
        while nxt <= t_el and nxt < reg:
            emit(nxt)
            nxt += step
        side = inv.get(str((p.get("team") or {}).get("id")))
        ty = ((p.get("type") or {}).get("text") or "")
        if p.get("homeScore") is not None:
            score = [p["homeScore"], p["awayScore"]]
        if not side:
            continue
        apply_play(c, side, p, ty)
    return rows


def one(args):
    sport, gid = args
    s = get(f"https://site.api.espn.com/apis/site/v2/sports/{PATH[sport][0]}/summary?event={gid}")
    if not s:
        return []
    try:
        return snapshots(sport, s)
    except Exception:
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", required=True)
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--per-day", type=int, default=400)
    ap.add_argument("--work-root", default="/workspace/oroboro-sports")
    a = ap.parse_args()
    out_dir = os.path.join(a.work_root, "public_data", "bb_hist")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{a.sport}.jsonl")
    done = set()
    if os.path.exists(out):
        for l in open(out):
            done.add(json.loads(l)["gid"])
    d0, d1 = dt.date(int(a.start[:4]), int(a.start[4:6]), int(a.start[6:])), dt.date(int(a.end[:4]), int(a.end[4:6]), int(a.end[6:]))
    d = d0
    n_games = 0
    while d <= d1:
        ds = d.strftime("%Y%m%d")
        sb = get(f"https://site.api.espn.com/apis/site/v2/sports/{PATH[a.sport][0]}/scoreboard?dates={ds}&limit=400{PATH[a.sport][1]}")
        gids = [e["id"] for e in (sb or {}).get("events", []) if e["status"]["type"].get("completed") and e["id"] not in done
                and (e.get("season") or {}).get("type") in (2, 3)]
        gids = gids[: a.per_day]
        with ThreadPoolExecutor(max_workers=8) as ex, open(out, "a") as f:
            for rows in ex.map(one, [(a.sport, g) for g in gids]):
                for r in rows:
                    f.write(json.dumps(r) + "\n")
                n_games += bool(rows)
        print(ds, len(gids), "games; total ok", n_games, flush=True)
        d += dt.timedelta(days=1)


if __name__ == "__main__":
    main()
