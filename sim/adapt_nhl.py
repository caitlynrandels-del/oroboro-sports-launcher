#!/usr/bin/env python3
"""NHL adapter: every Avalanche game with PBP (api-web.nhle.com) -> Oroboro engine. SPECULATIVE."""
import json, glob, os, math
from common import run_games, dump, PD, r9
COL = 21
def mmss(s): m, x = s.split(":"); return int(m) + int(x) / 60
SPEC = dict(sport="NHL", W=200, L=85, nx=12, nz=5, Treg=60, unit=1, res_k=1, res_window=5)
def load_games():
    games = []
    for f in sorted(glob.glob(f"{PD}/nhl/pbp/*.json")):
        d = json.load(open(f)); home, away = d["homeTeam"], d["awayTeam"]
        if COL not in (home["id"], away["id"]): continue
        plays = d["plays"]
        p1 = next((p for p in plays if p["periodDescriptor"]["number"] == 1 and p.get("homeTeamDefendingSide")), None)
        hds = p1["homeTeamDefendingSide"] if p1 else "right"
        col_home = home["id"] == COL
        col_attacks = ("left" if hds == "right" else "right") if col_home else hds  # COL attack side in P1 (NHL rink coords)
        s = -1 if col_attacks == "left" else 1   # flip so COL attacks EAST (x high) in P1/P3, as at Ball Arena per her docs
        names = {r["playerId"]: f'{r["firstName"]["default"][0]}. {r["lastName"]["default"]}' for r in d.get("rosterSpots", [])}
        ev = []; so = None; tmax = 60.0
        for p in plays:
            pd_ = p["periodDescriptor"]; per, typ = pd_["number"], pd_.get("periodType", "REG")
            if typ == "SO": continue
            plen = 20 if (typ != "OT" or d["gameType"] == 3) else 5
            if "timeInPeriod" in p:
                t = 20 * min(per - 1, 3) + (20 * (per - 4) if per > 4 else 0) + mmss(p["timeInPeriod"]); tmax = max(tmax, t)
            if p["typeDescKey"] != "goal": continue
            dt = p["details"]; x = dt.get("xCoord", 0) or 0; y = dt.get("yCoord", 0) or 0
            team = "A" if dt["eventOwnerTeamId"] == COL else "B"
            xo = 100 + s * x; zo = 42.5 + y
            ev.append(dict(t=t, x=xo, z=zo, team=team, value=1, amp=1.0, C=1.0 if xo >= 200 * 2 / 3 else 0.5,
                           label=f'{names.get(dt.get("scoringPlayerId"), "?")} P{per} {p["timeInPeriod"]}', raw=dict(x=x, y=y, per=per, tip=p["timeInPeriod"])))
        T = max(60, int(math.floor(tmax - 1e-9)) + 1)
        so_dec = d.get("gameOutcome", {}).get("lastPeriodType") == "SO"
        meta = dict(id=d["id"], date=d["gameDate"], season=d["season"], gameType=d["gameType"], home=home["abbrev"], away=away["abbrev"],
                    hs=home.get("score"), as_=away.get("score"), venue=d.get("venue", {}).get("default"), col_home=col_home, flip=s,
                    last=d.get("gameOutcome", {}).get("lastPeriodType"), so=so_dec)
        games.append(dict(meta=meta, events=ev, T=T))
    return games
if __name__ == "__main__":
    games = load_games(); res, bk = run_games("NHL", SPEC, games)
    p = dump("nhl_games.json", dict(spec=SPEC, games=res, bookkeeping=bk, source="api-web.nhle.com/v1/gamecenter/{id}/play-by-play"))
    print(p, len(res), bk)
    for r in res:
        if r["meta"]["id"] in (2026020201, 2026020425):
            print(r["meta"]); print(r["summary"])
            for e in r["events"]: print(" ", e["label"], e["team"], e["t"], e["x"], e["z"], e["type"], e["S"])
