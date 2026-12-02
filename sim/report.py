#!/usr/bin/env python3
"""Row counts + key exact results for every sport -> out/v2/report.json (feeds the Data Audit page and the written report)."""
import json, glob, os, gzip, statistics as st
from common import PD, OUT
def lines(p): return sum(1 for _ in (gzip.open(p, "rt") if p.endswith(".gz") else open(p, encoding="latin1"))) - 1
H = json.load(open(f"{OUT}/history.json")); rep = {"sports": {}}
nfl25 = lines(f"{PD}/nfl/play_by_play_2025.csv.gz"); nfl26 = lines(f"{PD}/nfl/play_by_play_2026.csv.gz")
mlb_sched = json.load(open(f"{PD}/mlb/rockies_2026_linescore.json")); mlbg = sum(len(d["games"]) for d in mlb_sched["dates"])
raw = {"NHL": [("api.nhle.com team/summary team-seasons", 1791), ("api.nhle.com skater/summary careers", 7942), ("api.nhle.com goalie/summary careers", 903),
               ("api.nhle.com franchise list", 40), ("api.nhle.com team list (franchise ids)", 62), ("api-web club-schedule COL 2025-26 (completed)", "101 (95)"),
               ("api-web club-schedule COL 2026-27 (completed)", "88 (26)"), ("api-web play-by-play files (COL)", len(glob.glob(f'{PD}/nhl/pbp/*.json'))),
               ("box: Avalanche_Ball_Arena_2026-11-28_Oroboro_CrossRef.xlsx goals", 9)],
       "NBA": [("538 nbaallelo.csv team-game rows (1946-2015)", H["NBA"]["rows"]), ("ESPN Nuggets 2026-27 game summaries", len(glob.glob(f'{PD}/nba/espn/*.json')))],
       "NFL": [("nflverse games.csv rows (1999-2026)", H["NFL"]["rows"]), ("nflverse pbp 2025 plays", nfl25), ("nflverse pbp 2026 plays (through wk 12)", nfl26)],
       "MLB": [("statsapi standings team-seasons (1901-2026)", H["MLB"]["rows"]), ("statsapi Rockies 2026 schedule+linescore games", mlbg)],
       "Soccer": [("football-data EPL E0 matches (1993-94 → 2025-26)", H["Soccer"]["rows"]), ("openfootball World Cup 2022 matches", 64)]}
for sp in ("NHL", "NBA", "NFL", "MLB", "Soccer"):
    d = json.load(open(f"{OUT}/{sp.lower()}_games.json")); G = d["games"]; s = [g["summary"] for g in G]
    top = max(G, key=lambda g: g["summary"]["peakE"])
    rep["sports"][sp] = dict(raw=raw[sp], games=len(G), events=sum(len(g["events"]) for g in G), spec=d["spec"], bookkeeping=d["bookkeeping"],
        gates={k: sum(x["gates"][k] for x in s) for k in ("commit", "buffer", "recycle")}, coherent=sum(x["coherent"] for x in s),
        mean_peakE=st.mean(x["peakE"] for x in s), mean_rel=st.mean(x["rel"] for x in s), max_rel=max(x["rel"] for x in s),
        top=dict(meta=top["meta"], summary=top["summary"]), history_eq={k: H[sp]["eq"][k] for k in ("whole", "R0", "R1", "residual_R0", "rel_R1", "sectors", "seasons")})
# NHL season aggregates
G = json.load(open(f"{OUT}/nhl_games.json"))["games"]; seas = {}
for g in G:
    m = g["meta"]; key = f'{m["season"]}' + ("-PO" if m["gameType"] == 3 else "")
    a = m["hs"] if m["col_home"] else m["as_"]; b = m["as_"] if m["col_home"] else m["hs"]
    x = seas.setdefault(key, dict(gp=0, w=0, l=0, gf=0, ga=0, peaks=[], rel=[], coh=0, commit=0, buffer=0, late=0, pw=[], pl=[]))
    x["gp"] += 1; x["w"] += a > b; x["l"] += a < b; x["gf"] += a; x["ga"] += b; x["peaks"].append(g["summary"]["peakE"]); x["rel"].append(g["summary"]["rel"])
    x["coh"] += g["summary"]["coherent"]; x["commit"] += g["summary"]["gates"]["commit"]; x["buffer"] += g["summary"]["gates"]["buffer"]
    x["late"] += g["summary"]["peakE_min"] >= 40; (x["pw"] if a > b else x["pl"]).append(g["summary"]["peakE"])
rep["nhl_seasons"] = {k: dict(gp=v["gp"], w=v["w"], l=v["l"], gf=v["gf"], ga=v["ga"], mean_peakE=st.mean(v["peaks"]), mean_rel=st.mean(v["rel"]), coherent=v["coh"],
                              commit=v["commit"], buffer=v["buffer"], peak_in_3rd_or_later=v["late"], mean_peak_wins=st.mean(v["pw"]) if v["pw"] else None,
                              mean_peak_losses=st.mean(v["pl"]) if v["pl"] else None) for k, v in sorted(seas.items())}
rep["key_games"] = {str(g["meta"]["id"]): dict(meta=g["meta"], summary=g["summary"], events=[(e["label"], e["team"], e["t"], e["x"], e["z"], e["type"], e["S"]) for e in g["events"]])
                    for g in G if g["meta"]["id"] in (2026020201, 2026020425)}
json.dump(rep, open(f"{OUT}/report.json", "w"), indent=1); print(json.dumps(rep["nhl_seasons"], indent=1))
for sp, v in rep["sports"].items(): print(sp, v["games"], v["events"], v["gates"], v["coherent"], round(v["mean_peakE"], 6), round(v["mean_rel"], 4), round(v["max_rel"], 4), v["top"]["meta"].get("id"), v["top"]["summary"]["peakE"], v["top"]["summary"]["peakE_min"])
