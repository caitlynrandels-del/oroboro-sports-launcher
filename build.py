#!/usr/bin/env python3
"""Assemble index.html from src/ + out/ui_data.json (+ her example_joints.json skeleton format)."""
import json, os
ROOT = os.path.dirname(os.path.abspath(__file__))
REPOS = os.environ.get("ORO_REPOS", "/workspace/oroboro-repos")
d = json.load(open(f"{ROOT}/out/ui_data.json"))
ej = json.load(open(f"{REPOS}/oroboro-skeletal/example_joints.json"))
d["example_skeleton"] = {"joints": ej["frames"][0]["skeletons"][0]["joints"], "bones": ej["bones"],
                         "label": "EXAMPLE DATA ONLY (oroboro-skeletal/example_joints.json, player A frame 0)"}
d["audit"] = json.load(open(f"{ROOT}/data/audit.json"))
# ---- v2: public data + Drive/box crossref ----
V2 = f"{ROOT}/out/v2"; sports = {}
for sp in ("NHL", "NBA", "NFL", "MLB", "Soccer"):
    g = json.load(open(f"{V2}/{sp.lower()}_games.json"))
    ref = {2026020201, 2026020425}
    for i, gm in enumerate(g["games"]):
        keep = gm["meta"]["id"] in ref or (sp != "NHL" and i == 0)
        if not keep: gm.pop("series", None)
        else: gm["series"] = {"E": gm["series"]["E"]}
        for e in gm["events"]:
            for k in ("N", "Tn", "R", "sa"): e.pop(k, None)
    sports[sp] = g
SRC = {
 "NHL": {"history": ["api.nhle.com/stats/rest/en/team/summary (team-seasons 1917-18 → 2026-27)", "api.nhle.com/stats/rest/en/skater/summary + goalie/summary (aggregate careers)",
         "api.nhle.com/stats/rest/en/franchise + /team (franchise ids; Nordiques → Avalanche)"],
         "games": ["api-web.nhle.com/v1/club-schedule-season/COL/{20252026,20262027}", "api-web.nhle.com/v1/gamecenter/{id}/play-by-play (121 completed COL games)",
                   "Cross-check: box file /workspace/avalanche-oroboro/Avalanche_Ball_Arena_2026-11-28_Oroboro_CrossRef.xlsx (Caitlyn's earlier run) — all 9 Nov 28 goals match PBP"]},
 "NBA": {"history": ["github.com/fivethirtyeight/data nba-elo/nbaallelo.csv (1946-47 → 2014-15)"], "games": ["site.api.espn.com …/nba/teams/den/schedule?season=2027 + /summary?event={id}"]},
 "NFL": {"history": ["github.com/nflverse/nfldata data/games.csv (1999 → 2026)"], "games": ["github.com/nflverse/nflverse-data releases pbp/play_by_play_{2025,2026}.csv.gz"]},
 "MLB": {"history": ["statsapi.mlb.com/api/v1/standings (AL+NL regular season, 1901 → 2026)"], "games": ["statsapi.mlb.com/api/v1/schedule?teamId=115&season=2026&hydrate=linescore"]},
 "Soccer": {"history": ["football-data.co.uk/mmz4281/{season}/E0.csv (EPL 1993-94 → 2025-26)"], "games": ["github.com/openfootball/worldcup.json 2022/worldcup.json"]}}
rep = json.load(open(f"{V2}/report.json")); rep.pop("key_games", None)
v2 = dict(sports=sports, history=json.load(open(f"{V2}/history.json")), sources=SRC, report=rep)
html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oroboro Sports Launcher — NHL 27-style (unofficial fan concept, speculative)</title>
<link rel="icon" href="data:,"><style>{open(f'{ROOT}/src/style.css').read()}</style></head><body>
{open(f'{ROOT}/src/body.html').read()}
<script>window.__UI_DATA__={json.dumps(d, separators=(',', ':'))};</script>
<script>window.__V2__={json.dumps(v2, separators=(',', ':'))};</script>
<script>{open(f'{ROOT}/src/main.js').read()}</script>
<script>{open(f'{ROOT}/src/v2.js').read()}</script>
</body></html>"""
open(f"{ROOT}/index.html", "w").write(html)
print("index.html", len(html), "bytes")
