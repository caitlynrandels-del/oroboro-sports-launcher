#!/usr/bin/env python3
"""Historical aggregates for every sport + an Oroboro aggregate-equivalence test (SPECULATIVE / descriptive).
Isolate: one sector per decade. Reduce: R0 keeps (sum, count) per sector; R1 keeps only the sector's mean of season means.
Recombine and Delta-Reconcile against the whole-history observable (points per team-game). Bookkeeping via her OroboroNexus."""
import json, glob, os, csv
import pandas as pd
from common import PD, dump, OroboroNexus
def equivalence(rows, label):
    """rows: list of (season_start_year, total_points, team_games)."""
    nx = OroboroNexus(); whole = sum(r[1] for r in rows) / sum(r[2] for r in rows); sect = {}
    for y, s, n in rows: sect.setdefault(y // 10 * 10, []).append((s, n))
    for dec, v in sect.items(): nx.register(f"{label}-{dec}s", {"seasons": len(v)}); nx.metrics["isolations"] += 1
    r0 = sum(sum(s for s, n in v) for v in sect.values()) / sum(sum(n for s, n in v) for v in sect.values())
    r1 = sum(sum(s / n for s, n in v) / len(v) for v in sect.values()) / len(sect)
    nx.metrics["reconciliations"] += 1; nx.metrics["deltas"] += len(rows)
    return dict(whole=whole, R0=r0, R1=r1, residual_R0=abs(whole - r0), residual_R1=abs(whole - r1), rel_R1=abs(whole - r1) / whole,
                sectors=len(sect), seasons=len(rows), nexus=nx.metrics,
                decades=[dict(decade=d, seasons=len(v), ppg=sum(s for s, n in v) / sum(n for s, n in v)) for d, v in sorted(sect.items())])
out = {}
# ---------- NHL ----------
ts = json.load(open(f"{PD}/nhl/team_seasons.json")); teams = {t["id"]: t for t in json.load(open(f"{PD}/nhl/teams.json"))["data"]}
fr = {f["id"]: f["fullName"] for f in json.load(open(f"{PD}/nhl/franchise.json"))["data"]}
lg = {}; byfr = {}
for r in ts:
    y = r["seasonId"] // 10000; lg.setdefault(y, [0, 0, 0]); gp = r["gamesPlayed"] or 0
    lg[y][0] += r["goalsFor"] or 0; lg[y][1] += gp; lg[y][2] += 1
    fid = teams.get(r["teamId"], {}).get("franchiseId"); key = fr.get(fid, r["teamFullName"])
    byfr.setdefault(key, []).append([y, r["teamFullName"], gp, r["wins"], r["losses"], r.get("ties") or 0, r.get("otLosses") or 0, r["points"], r["goalsFor"], r["goalsAgainst"], r["pointPct"]])
for v in byfr.values(): v.sort()
sk = sorted(json.load(open(f"{PD}/nhl/skaters_career.json")), key=lambda r: -(r["points"] or 0))[:300]
gl = sorted(json.load(open(f"{PD}/nhl/goalies_career.json")), key=lambda r: -(r["wins"] or 0))[:120]
out["NHL"] = dict(rows=len(ts), league=[[y, v[0], v[1], v[2]] for y, v in sorted(lg.items())], franchises=byfr,
                  cols=["season", "team", "GP", "W", "L", "T", "OTL", "PTS", "GF", "GA", "PT%"],
                  skaters=[[r["skaterFullName"], r["positionCode"], r["gamesPlayed"], r["goals"], r["assists"], r["points"]] for r in sk],
                  goalies=[[r["goalieFullName"], r["gamesPlayed"], r["wins"], r["shutouts"], r["savePct"], r["goalsAgainstAverage"]] for r in gl],
                  skater_rows=len(json.load(open(f"{PD}/nhl/skaters_career.json"))), goalie_rows=len(json.load(open(f"{PD}/nhl/goalies_career.json"))),
                  eq=equivalence([(y, v[0], v[1]) for y, v in lg.items() if v[1]], "NHL"), unit="goals per team-game")
# ---------- NBA (538 Elo, 1946-2015) ----------
nb = pd.read_csv(f"{PD}/nba/nbaallelo.csv"); nb = nb[nb._iscopy == 0]
rowsN = len(pd.read_csv(f"{PD}/nba/nbaallelo.csv", usecols=["gameorder"]))
both = pd.read_csv(f"{PD}/nba/nbaallelo.csv"); both = both[both.is_playoffs == 0]
g = both.groupby("year_id"); league = [[int(y) - 1, int(d.pts.sum()), int(len(d)), int(d.fran_id.nunique())] for y, d in g]
fn = {}
for (f, y), d in both.groupby(["fran_id", "year_id"]):
    fn.setdefault(f, []).append([int(y) - 1, d.team_id.iloc[-1], len(d), int((d.game_result == "W").sum()), int((d.game_result == "L").sum()), round(float(d.pts.mean()), 2), round(float(d.opp_pts.mean()), 2), round(float(d.elo_n.iloc[-1]), 1)])
out["NBA"] = dict(rows=rowsN, league=league, franchises=fn, cols=["season", "team", "GP", "W", "L", "PPG", "OPPG", "end Elo"],
                  eq=equivalence([(r[0], r[1], r[2]) for r in league], "NBA"), unit="points per team-game (regular season)")
# ---------- NFL (nflverse games.csv 1999-) ----------
nf = pd.read_csv(f"{PD}/nfl/games.csv", low_memory=False); rowsF = len(nf); nf = nf.dropna(subset=["home_score", "away_score"])
league = [[int(y), int((d.home_score + d.away_score).sum()), 2 * len(d), int(pd.concat([d.home_team, d.away_team]).nunique())] for y, d in nf.groupby("season")]
ff = {}
for y, d in nf[nf.game_type == "REG"].groupby("season"):
    for tm in sorted(set(d.home_team) | set(d.away_team)):
        h = d[d.home_team == tm]; a = d[d.away_team == tm]
        w = int((h.home_score > h.away_score).sum() + (a.away_score > a.home_score).sum()); l = int((h.home_score < h.away_score).sum() + (a.away_score < a.home_score).sum())
        pf = int(h.home_score.sum() + a.away_score.sum()); pa = int(h.away_score.sum() + a.home_score.sum())
        ff.setdefault(tm, []).append([int(y), tm, len(h) + len(a), w, l, len(h) + len(a) - w - l, pf, pa])
out["NFL"] = dict(rows=rowsF, completed=len(nf), league=league, franchises=ff, cols=["season", "team", "GP", "W", "L", "T", "PF", "PA"],
                  eq=equivalence([(r[0], r[1], r[2]) for r in league], "NFL"), unit="points per team-game (incl. playoffs)")
# ---------- MLB (statsapi standings 1901-2026) ----------
league = []; mf = {}; nrows = 0
for f in sorted(glob.glob(f"{PD}/mlb/standings/*.json")):
    y = int(os.path.basename(f)[:4]); d = json.load(open(f)); R = G = n = 0
    for rec in d.get("records", []):
        for t in rec["teamRecords"]:
            nrows += 1; n += 1; R += t.get("runsScored", 0) or 0; G += t.get("gamesPlayed", 0) or 0
            mf.setdefault(t["team"]["name"], []).append([y, t["team"]["name"], t.get("gamesPlayed"), t.get("wins"), t.get("losses"), t.get("runsScored"), t.get("runsAllowed")])
    if G: league.append([y, R, G, n])
out["MLB"] = dict(rows=nrows, league=league, franchises=mf, cols=["season", "team", "GP", "W", "L", "RS", "RA"],
                  eq=equivalence([(r[0], r[1], r[2]) for r in league], "MLB"), unit="runs per team-game",
                  note="statsapi team names are current-style club names (e.g. 'White Sox'); Lahman mirror 404'd")
# ---------- EPL (football-data.co.uk E0) ----------
league = []; ef = {}; nrows = 0
for f in sorted(glob.glob(f"{PD}/soccer/E0/*.csv")):
    c = os.path.basename(f)[:4]; y = int(c[:2]); y = 1900 + y if y >= 90 else 2000 + y
    d = pd.read_csv(f, encoding="latin1", on_bad_lines="skip").dropna(subset=["FTHG", "FTAG"]); nrows += len(d)
    league.append([y, int(d.FTHG.sum() + d.FTAG.sum()), 2 * len(d), int(d.HomeTeam.nunique())])
    for tm in sorted(set(d.HomeTeam)):
        h = d[d.HomeTeam == tm]; a = d[d.AwayTeam == tm]
        w = int((h.FTHG > h.FTAG).sum() + (a.FTAG > a.FTHG).sum()); dr = int((h.FTHG == h.FTAG).sum() + (a.FTAG == a.FTHG).sum())
        ef.setdefault(tm, []).append([y, tm, len(h) + len(a), w, dr, len(h) + len(a) - w - dr, int(h.FTHG.sum() + a.FTAG.sum()), int(h.FTAG.sum() + a.FTHG.sum()), 3 * w + dr])
out["Soccer"] = dict(rows=nrows, league=league, franchises=ef, cols=["season", "team", "GP", "W", "D", "L", "GF", "GA", "PTS"],
                     eq=equivalence([(r[0], r[1], r[2]) for r in league], "EPL"), unit="goals per team-game (EPL)")
for k, v in out.items(): print(k, "rows", v["rows"], "seasons", len(v["league"]), "teams", len(v["franchises"]), {a: v["eq"][a] for a in ("whole", "R0", "R1", "residual_R0", "rel_R1", "sectors")})
print(dump("history.json", out), os.path.getsize(f"{PD}/../out/v2/history.json"))
