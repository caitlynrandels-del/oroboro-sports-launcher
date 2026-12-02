"""MAX-DATA point-in-time feature builder — SPECULATIVE MODELING ONLY.
Every feature for a game uses only information from strictly earlier games (team/goalie/player state is
updated after the game's row is emitted). Exceptions, labelled 'known at start': the NHL starting goalie and
the NBA list of players who actually played (both public before/at puck drop / tip-off via starters & inactive lists)."""
import json, glob, os, math, sys, collections, datetime as dt, numpy as np, pandas as pd
from geo import CITY, STATE, ALT
def dord(s): return dt.date(int(s[:4]), int(s[4:6]), int(s[6:])).toordinal()
def hav(a, b):
    if a is None or b is None: return np.nan
    la1, lo1 = map(math.radians, a); la2, lo2 = map(math.radians, b)
    x = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 6371*2*math.asin(min(1, math.sqrt(x)))
def coord(city, st):
    if city in CITY: return CITY[city]
    if st in STATE: return STATE[st]
    return None
def load(k):
    G = {}
    for f in sorted(glob.glob(f"rawc/{k}_*.json")):
        day = f[-13:-5]
        for e in json.load(open(f)):
            if e["st"] != "STATUS_FINAL" or e["stype"] not in (2, 3): continue
            h = [c for c in e["comp"] if c["ha"] == "home"]; a = [c for c in e["comp"] if c["ha"] == "away"]
            if not h or not a: continue
            h, a = h[0], a[0]
            try: hs, as_ = int(h["sc"]), int(a["sc"])
            except Exception: continue
            if hs == as_: continue
            G[e["id"]] = dict(gid=e["id"], day=day, utc=e["date"], home=h["id"], away=a["id"], ha=h["ab"], aa=a["ab"], hn=h["nm"], an=a["nm"], hconf=h["conf"], aconf=a["conf"],
                             hs=hs, as_=as_, neutral=bool(e["neu"]), confgame=bool(e["conf"]), city=e["vcity"], state=e["vstate"] or e["vcountry"], stype=e["stype"], yr=e["yr"], det=e["det"] or "")
    return sorted(G.values(), key=lambda x: (x["utc"], x["gid"]))
ESPN2NHL = {"NJ": "NJD", "SJ": "SJS", "TB": "TBL", "LA": "LAK", "UTAH": "UTA", "WSH": "WSH", "MON": "MTL", "PHX": "ARI", "ARI": "ARI"}
def nhl_tables():
    """per (date, nhlAbbrev): starter goalie id; per goalie-game saves/shots; per team-game shots/pp/pk"""
    st, gl, tm = {}, {}, {}
    for f in sorted(glob.glob("nhlapi/goalie_*.json")):
        for r in json.load(open(f)):
            key = (r["gameDate"].replace("-", ""), r["teamAbbrev"])
            gl.setdefault(key, []).append(r)
            if r.get("gamesStarted") == 1: st[key] = r["playerId"]
    for f in sorted(glob.glob("nhlapi/team_*.json")):
        rows = json.load(open(f)); byg = collections.defaultdict(list)
        for r in rows: byg[r["gameId"]].append(r)
        for gid, rs in byg.items():
            if len(rs) != 2: continue
            for i in range(2):
                own = rs[1-i]["opponentTeamAbbrev"]; r = rs[i]
                tm[(r["gameDate"].replace("-", ""), own)] = r
    return st, gl, tm
def nba_box(gid):
    f = f"nbabox/nba_{gid}.json"
    if not os.path.exists(f): return None
    return json.load(open(f))["players"]
def build(k):
    games = load(k); print(k, len(games), flush=True)
    if k == "nhl": NST, NGL, NTM = nhl_tables()
    T = collections.defaultdict(lambda: dict(last=None, lastloc=None, n=0, yr=None, w=0, ms=0.0, pf=0.0, pa=0.0, hw=0, hn=0, rw=0, rn=0, l10=collections.deque(maxlen=10), days=collections.deque(maxlen=12),
                                               road=0, sh_for=None, sh_ag=None, pp=None, pk=None, starters=collections.deque(maxlen=10), ewmm=None, home_city=None))
    GOAL = collections.defaultdict(lambda: dict(sv=0.0, sa=0.0, rec=collections.deque(maxlen=10), last=None))
    PL = collections.defaultdict(dict)   # team -> player -> ewm minutes
    homeloc = {}
    rows = []
    for g in games:
        d = dord(g["day"]); loc = coord(g["city"], g["state"]); alt = ALT.get(g["city"], 0)
        R = dict(sport=k, gid=g["gid"], day=g["day"], utc=g["utc"], home=g["home"], away=g["away"], ha=g["ha"], aa=g["aa"], hn=g["hn"], an=g["an"], hs=g["hs"], as_=g["as_"],
                 y=int(g["hs"] > g["as_"]), neutral=int(g["neutral"]), confgame=int(g["confgame"]), playoff=int(g["stype"] == 3), yr=g["yr"], ot=int(("OT" in g["det"]) or ("SO" in g["det"])),
                 alt=alt / 1000.0, city=g["city"], state=g["state"])
        for side, tid in (("h", g["home"]), ("a", g["away"])):
            t = T[tid]
            if t["yr"] != g["yr"]:   # new season: reset season-to-date, keep ewm with shrink
                t.update(yr=g["yr"], n=0, w=0, ms=0.0, pf=0.0, pa=0.0, hw=0, hn=0, rw=0, rn=0, road=0); t["l10"].clear()
                if t["ewmm"] is not None: t["ewmm"] *= 0.5
            n = t["n"]
            R[f"{side}_gp"] = n; R[f"{side}_wpct"] = (t["w"] + 1) / (n + 2); R[f"{side}_mpg"] = t["ms"] / n if n else 0.0
            R[f"{side}_pf"] = t["pf"] / n if n else np.nan; R[f"{side}_pa"] = t["pa"] / n if n else np.nan
            R[f"{side}_l10"] = float(np.mean(t["l10"])) if t["l10"] else 0.0
            R[f"{side}_ewm"] = t["ewmm"] if t["ewmm"] is not None else 0.0
            R[f"{side}_homewp"] = (t["hw"] + 1) / (t["hn"] + 2); R[f"{side}_roadwp"] = (t["rw"] + 1) / (t["rn"] + 2)
            rest = (d - t["last"]) if t["last"] is not None else 10
            R[f"{side}_rest"] = min(rest, 10); R[f"{side}_b2b"] = int(rest == 1)
            R[f"{side}_g4"] = sum(1 for x in t["days"] if d - x <= 4); R[f"{side}_g7"] = sum(1 for x in t["days"] if d - x <= 7)
            prev = t["lastloc"] if t["lastloc"] is not None else homeloc.get(tid)
            R[f"{side}_travel"] = hav(prev, loc) / 1000.0 if (prev and loc and rest <= 4) else 0.0
            R[f"{side}_tz"] = ((loc[1] - prev[1]) / 15.0) if (prev and loc and rest <= 4) else 0.0
            R[f"{side}_roadtrip"] = t["road"]
            hl = homeloc.get(tid); R[f"{side}_homedist"] = hav(hl, loc) / 1000.0 if (hl and loc) else 0.0
            if k == "nhl":
                ab = ESPN2NHL.get(g[side + "a"], g[side + "a"]); key = (g["day"], ab)
                R[f"{side}_shf"] = t["sh_for"] if t["sh_for"] is not None else 30.0; R[f"{side}_sha"] = t["sh_ag"] if t["sh_ag"] is not None else 30.0
                R[f"{side}_pp"] = t["pp"] if t["pp"] is not None else .2; R[f"{side}_pk"] = t["pk"] if t["pk"] is not None else .8
                sid = NST.get(key)
                if sid is None:   # try previous/next calendar day (UTC vs local)
                    for dd in (-1, 1):
                        k2 = ((dt.date.fromordinal(d + dd)).strftime("%Y%m%d"), ab)
                        if k2 in NST: sid = NST[k2]; key = k2; break
                R[f"{side}_gknown"] = int(sid is not None)
                gs = GOAL[sid] if sid is not None else None
                R[f"{side}_gsv"] = (gs["sv"] + .905 * 600) / (gs["sa"] + 600) if gs else .905
                R[f"{side}_gsv10"] = (sum(x[0] for x in gs["rec"]) + .905 * 150) / (sum(x[1] for x in gs["rec"]) + 150) if gs else .905
                R[f"{side}_gshare"] = (sum(1 for x in t["starters"] if x == sid) / len(t["starters"])) if (t["starters"] and sid is not None) else .5
                R[f"{side}_gb2b"] = int(gs is not None and gs["last"] == d - 1)
                R[f"_{side}key"] = key; R[f"_{side}sid"] = sid
            if k == "nba":
                box = nba_box(g["gid"]); P = PL[tid]
                played = set()
                if box and tid in box:
                    for pid, starter, dnp, reason, mn in box[tid]:
                        if (mn or 0) > 0 and not dnp: played.add(pid)
                R[f"{side}_boxknown"] = int(bool(box and tid in box))
                if R[f"{side}_boxknown"]:
                    miss = [m for p, m in P.items() if m >= 12 and p not in played]
                    R[f"{side}_missmin"] = float(sum(miss)); R[f"{side}_missn"] = len(miss); R[f"{side}_misstop"] = float(max(miss) if miss else 0.0)
                    R[f"{side}_rotmin"] = float(sum(m for p, m in P.items() if p in played))
                else:
                    R[f"{side}_missmin"] = np.nan; R[f"{side}_missn"] = np.nan; R[f"{side}_misstop"] = np.nan; R[f"{side}_rotmin"] = np.nan
                R[f"_{side}box"] = box.get(tid) if box else None
        rows.append(R)
        # ---- post-game state update ----
        m = g["hs"] - g["as_"]
        for side, tid, mm, pf, pa, isH in (("h", g["home"], m, g["hs"], g["as_"], True), ("a", g["away"], -m, g["as_"], g["hs"], False)):
            t = T[tid]; win = int(mm > 0)
            t["n"] += 1; t["w"] += win; t["ms"] += mm; t["pf"] += pf; t["pa"] += pa; t["l10"].append(mm)
            t["ewmm"] = mm if t["ewmm"] is None else 0.85 * t["ewmm"] + 0.15 * mm
            if isH and not g["neutral"]: t["hw"] += win; t["hn"] += 1; t["road"] = 0
            else: t["rw"] += win; t["rn"] += 1; t["road"] += 1
            t["last"] = d; t["days"].append(d); t["lastloc"] = loc
            if isH and not g["neutral"] and loc:
                homeloc[tid] = loc if tid not in homeloc else homeloc[tid]
            if k == "nhl":
                key = R[f"_{side}key"]; sid = R[f"_{side}sid"]
                tr = NTM.get(key)
                if tr:
                    a_ = .1
                    t["sh_for"] = tr["shotsForPerGame"] if t["sh_for"] is None else (1 - a_) * t["sh_for"] + a_ * tr["shotsForPerGame"]
                    t["sh_ag"] = tr["shotsAgainstPerGame"] if t["sh_ag"] is None else (1 - a_) * t["sh_ag"] + a_ * tr["shotsAgainstPerGame"]
                    if tr.get("powerPlayPct") is not None: t["pp"] = tr["powerPlayPct"] if t["pp"] is None else .92 * t["pp"] + .08 * tr["powerPlayPct"]
                    if tr.get("penaltyKillPct") is not None: t["pk"] = tr["penaltyKillPct"] if t["pk"] is None else .92 * t["pk"] + .08 * tr["penaltyKillPct"]
                t["starters"].append(sid)
                for r in NGL.get(key, []):
                    G_ = GOAL[r["playerId"]]
                    sv, sa = r.get("saves") or 0, r.get("shotsAgainst") or 0
                    G_["sv"] = G_["sv"] * 0.997 + sv; G_["sa"] = G_["sa"] * 0.997 + sa
                    if r.get("gamesStarted") == 1: G_["rec"].append((sv, sa)); G_["last"] = d
            if k == "nba":
                box = R.pop(f"_{side}box", None); P = PL[tid]
                if box:
                    seen = {}
                    for pid, starter, dnp, reason, mn in box: seen[pid] = (mn or 0.0) if not dnp else 0.0
                    for p in list(P): P[p] = 0.8 * P[p] + 0.2 * seen.get(p, 0.0)
                    for p, mn in seen.items():
                        if p not in P: P[p] = 0.2 * mn if mn else 0.0
                    for p in [p for p, v in P.items() if v < 0.5 and p not in seen]: del P[p]
    df = pd.DataFrame(rows)
    df = df[[c for c in df.columns if not c.startswith("_")]]
    df.to_pickle(f"feat_{k}.pkl"); print(k, df.shape, flush=True)
if __name__ == "__main__":
    for k in sys.argv[1:]: build(k)
