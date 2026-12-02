#!/usr/bin/env python3
"""Adapters for NBA / NFL / MLB / soccer public data -> the same Oroboro engine. SPECULATIVE.
Glue choices (mine, not hers): team A (team of interest) always attacks EAST; coherence C = 1.0 if the
scoring team is the home team else 0.5 (crowd proxy); resonance normalised by res_k = sport events-per-game / NHL events-per-game;
impulse amp = value / (mean value * res_k) so a game's total impulse mass is comparable to hockey."""
import json, glob, math, gzip
import pandas as pd
from common import run_games, dump, PD
NHL_EPG = None
def nhl_epg():
    d = json.load(open(f"{PD}/../out/v2/nhl_games.json")); return sum(len(g["events"]) for g in d["games"]) / len(d["games"])
def finish(sport, spec, games, source, extra=None):
    epg = sum(len(g["events"]) for g in games) / max(1, len(games)); mv = sum(e["value"] for g in games for e in g["events"]) / max(1, sum(len(g["events"]) for g in games))
    k = epg / nhl_epg(); spec = dict(spec, res_k=round(k, 6))
    for g in games:
        for e in g["events"]: e["amp"] = e["value"] / (mv * k)
    res, bk = run_games(sport, spec, games)
    p = dump(f"{sport.lower()}_games.json", dict(spec=spec, games=res, bookkeeping=bk, source=source, events_per_game=epg, mean_value=mv, **(extra or {})))
    print(sport, p, len(res), "events", sum(len(g["events"]) for g in res), "k", round(k, 4), bk["nexus"]); return res

def clock(s):
    if ":" in s: m, x = s.split(":"); return int(m) + float(x) / 60
    return float(s) / 60
def nba():
    spec = dict(sport="NBA", W=94, L=50, nx=12, nz=5, Treg=48, unit=5, res_window=4.0); games = []
    for f in sorted(glob.glob(f"{PD}/nba/espn/*.json")):
        d = json.load(open(f)); c = d["header"]["competitions"][0]; comp = {x["homeAway"]: x for x in c["competitors"]}
        if not c.get("status", {}).get("type", {}).get("completed", True): continue
        home = comp["home"]["team"]; away = comp["away"]["team"]; ev = []; tmax = 48
        for p in d["plays"]:
            if not p.get("scoringPlay") or not p.get("team"): continue
            q = p["period"]["number"]; cl = clock(p["clock"]["displayValue"])
            t = 12 * (q - 1) + (12 - cl) if q <= 4 else 48 + 5 * (q - 5) + (5 - cl); tmax = max(tmax, t)
            A = p["team"]["id"] == "7"; co = p.get("coordinate") or {}; cx, cy = co.get("x", -1), co.get("y", -1)
            if not (0 <= cx <= 50 and 0 <= cy <= 94): cx, cy = 25, 19   # free throws: no coordinate -> FT line (placeholder position)
            x = 94 - cy if A else cy
            ev.append(dict(t=t, x=x, z=cx, team="A" if A else "B", value=int(p["scoreValue"]), C=1.0 if p["team"]["id"] == home["id"] else 0.5,
                           label=f'Q{q} {p["clock"]["displayValue"]} {p["text"][:60]}'))
        if not ev: continue
        T = max(48, int(math.floor(tmax - 1e-9)) + 1)
        games.append(dict(meta=dict(id=d["header"]["id"], date=c["date"][:10], home=home["abbreviation"], away=away["abbreviation"],
                                    hs=int(comp["home"]["score"]), as_=int(comp["away"]["score"]), ofinterest="DEN"), events=ev, T=T))
    return finish("NBA", spec, games, "site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={id} (Nuggets 2026-27 completed games)")

def nfl():
    spec = dict(sport="NFL", W=120, L=53.3, nx=12, nz=5, Treg=60, unit=8, res_window=5.0); games = []
    for yr in (2025, 2026):
        p = pd.read_csv(f"{PD}/nfl/play_by_play_{yr}.csv.gz", low_memory=False,
                        usecols=["game_id", "game_date", "season_type", "home_team", "away_team", "posteam", "td_team", "qtr", "game_seconds_remaining", "yardline_100",
                                 "touchdown", "field_goal_result", "extra_point_result", "two_point_conv_result", "safety", "total_home_score", "total_away_score", "desc"])
        p = p[(p.home_team == "DEN") | (p.away_team == "DEN")]
        for gid, g in p.groupby("game_id", sort=True):
            g = g.sort_index(); ph = pa = 0; ev = []; tmax = 60
            for _, r in g.iterrows():
                if pd.isna(r.game_seconds_remaining): continue
                t = (3600 - r.game_seconds_remaining) / 60 if r.qtr <= 4 else 60 + (600 - r.game_seconds_remaining) / 60
                tmax = max(tmax, t); hs, as_ = r.total_home_score, r.total_away_score
                if pd.isna(hs): continue
                dh, da = int(hs - ph), int(as_ - pa); ph, pa = hs, as_
                for team, v in ((r.home_team, dh), (r.away_team, da)):
                    if v <= 0: continue
                    A = team == "DEN"
                    if r.field_goal_result == "made" and not pd.isna(r.yardline_100):
                        dist = 100 - r.yardline_100 if team == r.posteam else r.yardline_100
                        xd = 10 + dist          # kick spot, yards from scorer's own goal line (+10 end zone)
                    else: xd = 115              # TD / PAT / 2pt / safety: in the end zone the scorer attacks
                    x = xd if A else 120 - xd
                    ev.append(dict(t=t, x=x, z=26.65, team="A" if A else "B", value=v, C=1.0 if team == r.home_team else 0.5,
                                   label=f'Q{int(r.qtr)} {team} +{v} ' + str(r.desc)[:50]))
            if not ev: continue
            T = max(60, int(math.floor(tmax - 1e-9)) + 1)
            games.append(dict(meta=dict(id=gid, date=str(g.game_date.iloc[0]), season=yr, home=g.home_team.iloc[0], away=g.away_team.iloc[0],
                                        hs=int(ph), as_=int(pa), stype=g.season_type.iloc[0], ofinterest="DEN"), events=ev, T=T))
    return finish("NFL", spec, games, "github.com/nflverse/nflverse-data releases pbp/play_by_play_{2025,2026}.csv.gz (Broncos games)")

def mlb():
    spec = dict(sport="MLB", W=180, L=75, nx=12, nz=5, Treg=54, unit=2, res_window=4.5); games = []
    m = json.load(open(f"{PD}/mlb/rockies_2026_linescore.json"))
    for dd in m["dates"]:
        for g in dd["games"]:
            if g["status"]["detailedState"] != "Final" or g["gameType"] != "R": continue
            home = g["teams"]["home"]["team"]; away = g["teams"]["away"]["team"]; ev = []; inn = g["linescore"]["innings"]
            for i in inn:
                for half, side, off in (("away", away, 1.5), ("home", home, 4.5)):
                    rr = i.get(half, {}).get("runs")
                    if not rr: continue
                    A = side["id"] == 115
                    ev.append(dict(t=(i["num"] - 1) * 6 + off, x=180 * 0.9 if A else 180 * 0.1, z=37.5, team="A" if A else "B", value=int(rr),
                                   C=1.0 if half == "home" else 0.5, label=f'{"T" if half=="away" else "B"}{i["num"]} {side["name"]} {rr} run(s)'))
            if not ev: continue
            T = max(54, 6 * len(inn))
            games.append(dict(meta=dict(id=g["gamePk"], date=g["officialDate"], home=home["name"], away=away["name"], hs=g["teams"]["home"].get("score"),
                                        as_=g["teams"]["away"].get("score"), ofinterest="COL (Rockies)"), events=ev, T=T))
    return finish("MLB", spec, games, "statsapi.mlb.com/api/v1/schedule?teamId=115&season=2026&hydrate=linescore (Rockies 2026)",
                  dict(note="half-inning timeline; run positions are symbolic home-plate cells (no spatial data)"))

def soccer():
    spec = dict(sport="Soccer", W=105, L=68, nx=12, nz=5, Treg=90, unit=1, res_window=7.5); games = []
    d = json.load(open(f"{PD}/soccer/worldcup_2022.json"))
    for i, mt in enumerate(d["matches"]):
        sc = mt.get("score", {}); sc = {"ft": sc} if isinstance(sc, list) else sc; et = "et" in sc; ev = []
        for key, A in (("goals1", True), ("goals2", False)):
            for gl in mt.get(key, []):
                mm = str(gl["minute"]); base, _, ex = mm.partition("+"); t = int(base) - 1 + (min(int(ex), 9) / 10 if ex else 0.5)
                xd = 105 - 11 if gl.get("penalty") else 105 - 5.5
                ev.append(dict(t=t, x=xd if A else 105 - xd, z=34, team="A" if A else "B", value=1, C=0.5,
                               label=f'{mm}\' {gl["name"]}{" (pen)" if gl.get("penalty") else ""}{" (og)" if gl.get("owngoal") else ""}'))
        if not ev: ev = []
        T = 120 if et else 90
        ft = sc.get("et") or sc.get("ft")
        games.append(dict(meta=dict(id=i + 1, date=mt["date"], round=mt["round"], home=mt["team1"], away=mt["team2"], hs=ft[0], as_=ft[1],
                                    pens=sc.get("p"), ofinterest="team1 (listed first)", venue=mt.get("ground")), events=ev, T=T))
    games = [g for g in games if g["events"]]
    return finish("Soccer", spec, games, "github.com/openfootball/worldcup.json 2022/worldcup.json (all goals with minutes)",
                  dict(note="no host-crowd side at a neutral World Cup: C fixed 0.5; positions symbolic (goal mouth / penalty spot); 0-0 matches excluded"))
if __name__ == "__main__":
    nba(); nfl(); mlb(); soccer()
