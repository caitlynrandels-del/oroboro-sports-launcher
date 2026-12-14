#!/usr/bin/env python3
"""Oroboro NFL live drive-level Monte Carlo (Buffalo @ Green Bay, ESPN event 401873122).

SPECULATIVE MODELING ONLY. Not betting or financial advice.

Pipeline (same conventions as out/daily/live_stats.py: every stat is tagged weighted vs
"observed, not yet weighted"; nothing is invented, fixed assumptions are listed in the output):
 1. Refetch ESPN summary (score, clock, drives, box-score team stats, pickcenter odds, winprobability),
    ESPN team season stats (points for/against, giveaways/takeaways, FG%, yards/game) and QB season lines.
 2. Full-game scoring prior = 0.75 * market (total + spread -> team points) + 0.25 * season (avg of own PF and opp PA).
 3. Convert to points-per-drive, calibrate a per-team "tilt" so a full simulated game reproduces that prior.
 4. Live: in-game yards/play and turnovers shrunk into the prior (Bayesian weights below).
 5. Simulate remaining drives (clock, possession, field position, TD/FG/punt/turnover/downs/safety, def/ST TDs,
    2-pt decisions, half/Q3 snapshots, kneel-downs, overtime) N times.
usage: nfl_live_sim.py [--sims 40000] [--seed 13] [--outdir DIR] [--offline]
"""
from __future__ import annotations
import json, math, os, random, subprocess, sys, argparse, datetime as dt, urllib.request
from collections import Counter

LABEL = "SPECULATIVE MODELING ONLY. Not betting or financial advice."
EVENT = "401873122"
SUMMARY = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=" + EVENT
TEAMSTAT = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/%s/statistics"
ATHSTAT = "https://site.web.api.espn.com/apis/common/v3/sports/football/nfl/athletes/%s/stats"
UA = {"User-Agent": "Mozilla/5.0"}

ASSUME = dict(
    w_market=0.75, w_season=0.25,
    base_td=0.22, base_fg_total=0.135, base_to=0.12, base_downs=0.03, base_safety=0.003,
    league_avg_giveaways_pg=1.4, plays_per_game=63.0, ypp_prior_weight_plays=120.0, ypp_elasticity=1.8,
    to_prior_weight_drives=40.0, fg_prior=0.84, fg_prior_weight=20, fg_season_weight=20,
    pat_success=0.94, two_pt_success=0.48, two_pt_base_rate=0.05, def_td_share_of_to=0.05,
    kr_td_per_kick=0.004, pr_td_per_punt=0.006, touchback_rate=0.60, ref_start_yard=31.0, field_pos_coef=0.012,
    ot_seconds=600, league_drives_per_team=11.0,
)
DUR = {"TD": (190, 70, 30), "FG": (200, 65, 40), "FGM": (190, 65, 40), "PUNT": (125, 50, 15),
       "TO": (85, 45, 8), "DOWNS": (150, 55, 20), "SAFETY": (100, 50, 8)}
OVERHEAD = 8.0

def fetch(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode())
    except Exception:
        pass
    try:
        out = subprocess.run(["curl", "-s", "-m", "25", "-A", UA["User-Agent"], url], capture_output=True, text=True).stdout
        return json.loads(out)
    except Exception:
        return None

def mmss(s):
    try:
        a, b = str(s).split(":")[:2]; return int(a) * 60 + int(float(b))
    except Exception:
        return None

def num(x, d=None):
    try:
        return float(str(x).replace(",", "").replace("%", ""))
    except Exception:
        return d

def american_to_prob(ml):
    ml = float(ml)
    return 100 / (ml + 100) if ml > 0 else -ml / (-ml + 100)

def load(outdir, offline):
    sm = None if offline else fetch(SUMMARY)
    src = "live ESPN summary refetch"
    p = os.path.join(outdir, "summary_raw.json")
    if sm is None:
        sm = json.load(open(p)); src = "cached summary_raw.json (fetch failed/offline)"
    else:
        json.dump(sm, open(p, "w"))
    comp = sm["header"]["competitions"][0]
    teams = {}
    for c in comp["competitors"]:
        teams[c["homeAway"]] = dict(id=c["team"]["id"], abbr=c["team"]["abbreviation"], score=int(c.get("score") or 0))
    ts, qb = {}, {}
    for side in ("away", "home"):
        tid = teams[side]["id"]; fp = os.path.join(outdir, "team_season_%s.json" % tid)
        d = None if offline else fetch(TEAMSTAT % tid)
        if d is None and os.path.exists(fp): d = json.load(open(fp))
        elif d is not None: json.dump(d, open(fp, "w"))
        ts[side] = d
    qbnames = {}
    for pl in sm["boxscore"].get("players", []):
        side = "home" if pl["team"]["id"] == teams["home"]["id"] else "away"
        for s in pl["statistics"]:
            if s["name"] == "passing" and s["athletes"]:
                a = s["athletes"][0]["athlete"]; qbnames[side] = (a["id"], a["displayName"])
    for side, (aid, nm) in qbnames.items():
        fp = os.path.join(outdir, "qb_%s.json" % aid)
        d = None if offline else fetch(ATHSTAT % aid)
        if d is None and os.path.exists(fp): d = json.load(open(fp))
        elif d is not None: json.dump(d, open(fp, "w"))
        qb[side] = (nm, d)
    return sm, comp, teams, ts, qb, src

def season_block(d):
    out = {}
    if not d: return out
    res = d["results"]
    for key, tag in (("stats", ""), ("opponent", "opp_")):
        cats = res["stats"]["categories"] if key == "stats" else res.get("opponent", [])
        for c in cats:
            for s in c["stats"]:
                v = num(s.get("value", s.get("displayValue")))
                out.setdefault(tag + s["name"], v)
    return out

def qb_rating(d):
    try:
        c = d["categories"][0]; lab = c["labels"]
        yr = max(x["season"]["year"] for x in c["statistics"])
        row = [s for s in c["statistics"] if s["season"]["year"] == yr][-1]
        return num(row["stats"][lab.index("RTG")])
    except Exception:
        return None

def box_stats(sm, teams):
    res = {}
    for t in sm["boxscore"]["teams"]:
        side = "home" if t["team"]["id"] == teams["home"]["id"] else "away"
        st = {}
        for s in t["statistics"]:
            st.setdefault(s["name"], s["displayValue"])
        res[side] = st
    return res

ADMIN = ("Official Timeout", "Two-minute warning", "Two Minute Warning", "End Period", "Timeout", "End of Half", "End of Game")

def live_state(sm, comp, teams):
    st = comp["status"]; per = st["period"]; clk = mmss(st["displayClock"]) or 0
    rem = max(0, (4 - per) * 900 + clk) if per <= 4 else 0
    drives = sm["drives"]; prev = list(drives.get("previous", []))
    cur = drives.get("current")
    alld = prev + ([cur] if cur and (not prev or cur["id"] != prev[-1]["id"]) else [])
    last = alld[-1]
    ids = {teams["away"]["id"]: "away", teams["home"]["id"]: "home"}
    drive_log = [dict(team=ids.get(d["team"]["id"]), desc=d.get("description"), result=d.get("result"), score=d.get("isScore")) for d in alld]
    plays = [p for d in alld for p in d["plays"]]
    lastp = [p for p in plays if p["type"]["text"] not in ADMIN][-1]
    state = dict(rem=rem, period=per, clock=st["displayClock"], detail=st["type"]["detail"], plays_seen=len(plays), drive_log=drive_log)
    team_of_last = ids.get(last["team"]["id"])
    if last.get("isScore") and lastp.get("scoringPlay"):
        state["mode"] = "kickoff"; state["kicking"] = team_of_last; state["receiving"] = "home" if team_of_last == "away" else "away"
    else:
        st0 = lastp.get("end") or lastp.get("start") or {}
        poss = (st0.get("possessionText") or "").split(); off = ids.get((st0.get("team") or {}).get("id"), team_of_last)
        yard = None
        try:
            tm, yl = poss[0], int(poss[1]); yard = yl if tm == teams[off]["abbr"] else 100 - yl
        except Exception:
            pass
        state["mode"] = "drive"; state["offense"] = off; state["yard"] = yard if yard is not None else 30
        state["down_distance"] = (lastp.get("start") or {}).get("downDistanceText")
    state["opening_receiver"] = ids.get(alld[0]["team"]["id"])
    state["last_play"] = lastp["text"][:140]
    return state

def probs(k, y, to_mult, p_fg, to_rate=None):
    A = ASSUME; fp = A["field_pos_coef"] * (y - A["ref_start_yard"])
    td = A["base_td"] * math.exp(k + fp)
    fgt = A["base_fg_total"] * math.exp(0.5 * k + 0.5 * fp)
    to = (to_rate if to_rate is not None else A["base_to"] * to_mult) * math.exp(-0.6 * k)
    downs, saf = A["base_downs"], A["base_safety"]
    fg, fgm = fgt * p_fg, fgt * (1 - p_fg)
    punt = max(0.02, 1 - td - fg - fgm - to - downs - saf)
    s = td + fg + fgm + to + downs + saf + punt
    return [("TD", td / s), ("FG", fg / s), ("FGM", fgm / s), ("PUNT", punt / s), ("TO", to / s), ("DOWNS", downs / s), ("SAFETY", saf / s)]

def ppd(k, to_mult, p_fg, to_rate=None):
    A = ASSUME
    pr = dict(probs(k, A["ref_start_yard"], to_mult, p_fg, to_rate))
    td_pts = 6 + A["pat_success"]
    return pr["TD"] * td_pts + pr["FG"] * 3

def solve_k(target, to_mult, p_fg, to_rate=None):
    lo, hi = -3.0, 3.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if ppd(mid, to_mult, p_fg, to_rate) < target: lo = mid
        else: hi = mid
    return (lo + hi) / 2

class Team:
    def __init__(self, name, k, to_mult, p_fg, to_rate=None):
        self.name, self.k, self.to_mult, self.p_fg, self.to_rate = name, k, to_mult, p_fg, to_rate
        self._cache = {}
    def table(self, y):
        yi = int(round(y)); t = self._cache.get(yi)
        if t is None:
            raw = probs(self.k, yi, self.to_mult, self.p_fg, self.to_rate)
            cum = []; c = 0.0
            for _, p in raw: c += p; cum.append(c)
            t = ([a for a, _ in raw], cum); self._cache[yi] = t
        return t

def draw(rng, table):
    names, cum = table; u = rng.random() * cum[-1]
    for n, c in zip(names, cum):
        if u <= c: return n
    return names[-1]

def kick_start(rng):
    return 35 if rng.random() < ASSUME["touchback_rate"] else min(45, max(15, rng.gauss(29, 6)))

def start_after(rng, outcome):
    if outcome == "PUNT": return min(60, max(8, rng.gauss(30, 9)))
    if outcome == "TO": return min(75, max(10, rng.gauss(42, 13)))
    if outcome == "DOWNS": return min(70, max(10, rng.gauss(42, 10)))
    if outcome == "FGM": return min(60, max(15, rng.gauss(38, 9)))
    if outcome == "SAFETY": return min(60, max(15, rng.gauss(38, 8)))
    return 30

def duration(rng, outcome, mult):
    m, sd, mn = DUR[outcome]
    return (max(mn, rng.gauss(m, sd)) + OVERHEAD) * mult

def try_after_td(rng, sc, side, diff_pre, rem):
    A = ASSUME
    go = rem < 1200 and (diff_pre in (-2, -5, 5, -13) or (rem < 400 and diff_pre == -10) or (rem < 200 and diff_pre == 1))
    if not go and rng.random() < A["two_pt_base_rate"]: go = True
    if go:
        if rng.random() < A["two_pt_success"]: sc[side] += 2
    elif rng.random() < A["pat_success"]:
        sc[side] += 1

def simulate_one(rng, teams, init, evt):
    A = ASSUME
    sc = [init["score"][0], init["score"][1]]
    rem = init["rem"]; snaps = {}
    if rem <= 900: snaps["q3"] = (sc[0], sc[1])
    if rem <= 1800: snaps["half"] = (sc[0], sc[1])
    h2_started = rem <= 1800
    first_score = None; first_time = None
    leader = (sc[0] > sc[1]) - (sc[0] < sc[1]); lead_changes = 0
    tos = [0, 0]; dtd = 0; sttd = 0; tdh = [0, 0]; fgh = [0, 0]; drives = 0
    pend = init["start"]
    poss = pend[1]; y = kick_start(rng) if pend[0] == "kickoff" else pend[2]
    st = {"first": None, "ft": None, "leader": leader, "lc": 0}

    def rec(side, kind):
        if st["first"] is None and init["track_first"]:
            st["first"] = "%s %s" % (init["names"][side], kind); st["ft"] = rem_ref[0]
        new = (sc[0] > sc[1]) - (sc[0] < sc[1])
        if new != 0 and st["leader"] != 0 and new != st["leader"]: st["lc"] += 1
        if new != 0: st["leader"] = new
    rem_ref = [rem]

    def td(side, rem_start, kind):
        sc[side] += 6
        try_after_td(rng, sc, side, sc[side] - sc[1 - side], rem_start)
        if init["rem"] > 1800 and rem_start > 1800: tdh[side] += 1
        rec(side, kind)

    while rem > 0:
        if rem <= 1800 and not h2_started:
            h2_started = True; poss = 1 - init["opening_receiver"]; y = kick_start(rng)
        avail = rem - (1800 if rem > 1800 else 0)
        side = poss; opp = 1 - side
        outcome = draw(rng, teams[side].table(y))
        lead = sc[side] - sc[opp]; mult = 1.0
        if h2_started and rem < 300 and lead < 0: mult = 0.7
        elif h2_started and rem < 300 and lead > 0: mult = 1.35
        if avail < 120: mult *= 0.78
        if h2_started and rem <= 120 and lead > 0 and rng.random() < 0.9:
            rem = 0; break
        dur = duration(rng, outcome, mult)
        if dur > avail:
            if rng.random() > min(1.0, 1.15 * avail / dur): outcome = "CUT"
            dur = avail
        drives += 1
        start_rem = rem; end_rem = rem - dur
        if "q3" not in snaps and start_rem > 900 and end_rem <= 900: snaps["q3"] = (sc[0], sc[1])
        if "half" not in snaps and start_rem > 1800 and end_rem <= 1800: snaps["half"] = (sc[0], sc[1])
        rem = end_rem; rem_ref[0] = rem
        kick = None
        if outcome == "TD":
            td(side, start_rem, "TD"); kick = side
        elif outcome == "FG":
            sc[side] += 3; rec(side, "FG"); kick = side
            if init["rem"] > 1800 and start_rem > 1800: fgh[side] += 1
        elif outcome == "FGM":
            poss = opp; y = start_after(rng, "FGM")
        elif outcome == "PUNT":
            if rng.random() < A["pr_td_per_punt"]:
                td(opp, start_rem, "ST-TD"); sttd += 1; kick = opp
            else:
                poss = opp; y = start_after(rng, "PUNT")
        elif outcome == "TO":
            tos[side] += 1
            if rng.random() < A["def_td_share_of_to"]:
                td(opp, start_rem, "DEF-TD"); dtd += 1; kick = opp
            else:
                poss = opp; y = start_after(rng, "TO")
        elif outcome == "DOWNS":
            poss = opp; y = start_after(rng, "DOWNS")
        elif outcome == "SAFETY":
            sc[opp] += 2; rec(opp, "SAFETY"); poss = opp; y = start_after(rng, "SAFETY")
        if kick is not None and rem > 0:
            rcv = 1 - kick
            if rng.random() < A["kr_td_per_kick"]:
                td(rcv, rem, "ST-TD"); sttd += 1; poss = rcv; y = kick_start(rng)  # kicking team receives next
            else:
                poss = rcv; y = kick_start(rng)
    for key in ("q3", "half"):
        snaps.setdefault(key, (sc[0], sc[1]))
    ot = False
    if sc[0] == sc[1]:
        ot = True; rem_ot = A["ot_seconds"]; poss = rng.randrange(2); y = kick_start(rng); pnum = 0
        while rem_ot > 0:
            side = poss; opp = 1 - side
            outcome = draw(rng, teams[side].table(y)); dur = duration(rng, outcome, 1.0)
            if dur > rem_ot:
                if rng.random() > min(1.0, 1.15 * rem_ot / dur): break
            rem_ot -= dur; pnum += 1; td_first = False
            if outcome == "TD": sc[side] += 7; td_first = True
            elif outcome == "FG": sc[side] += 3
            elif outcome == "SAFETY": sc[opp] += 2
            elif outcome == "TO" and rng.random() < A["def_td_share_of_to"]: sc[opp] += 7; td_first = True
            if outcome in ("TD", "FG"): poss = opp; y = kick_start(rng)
            else: poss = opp; y = start_after(rng, outcome if outcome in ("TO", "FGM", "PUNT", "DOWNS", "SAFETY") else "PUNT")
            if sc[0] != sc[1] and (pnum >= 2 or td_first or outcome == "SAFETY"): break
    evt.update(final=(sc[0], sc[1]), snaps=snaps, first=st["first"], first_time=st["ft"], lead_changes=st["lc"], tos=tos,
               dtd=dtd, sttd=sttd, ot=ot, tdh=tdh, fgh=fgh, drives=drives)
    return evt

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sims", type=int, default=40000); ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--outdir", default=os.path.dirname(os.path.abspath(__file__)) + "/2026-12-13"); ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(); os.makedirs(a.outdir, exist_ok=True)
    A = ASSUME
    sm, comp, teams, ts, qb, src = load(a.outdir, a.offline)
    state = live_state(sm, comp, teams); box = box_stats(sm, teams)
    names = {"away": teams["away"]["abbr"], "home": teams["home"]["abbr"]}; sides = ["away", "home"]
    nlist = [names["away"], names["home"]]
    pc = sm.get("pickcenter") or [{}]; m = pc[0]
    total = num(m.get("overUnder"), 51.5); spread = num(m.get("spread"), 2.5)
    fav_away = bool((m.get("awayTeamOdds") or {}).get("favorite", True))
    mp_away = (total + (spread if fav_away else -spread)) / 2; mp_home = total - mp_away
    ml = dict(away=(m.get("awayTeamOdds") or {}).get("moneyLine"), home=(m.get("homeTeamOdds") or {}).get("moneyLine"))
    pa, ph = american_to_prob(ml["away"]), american_to_prob(ml["home"]); ml_nv_away = pa / (pa + ph)
    sb = {s: season_block(ts[s]) for s in sides}
    def season_pts(s):
        o = "home" if s == "away" else "away"
        return 0.5 * (sb[s].get("totalPointsPerGame", 24.0) + sb[o].get("opp_totalPointsPerGame", 22.0))  # opp_* of X = points X allows
    exp_pts = {s: A["w_market"] * mp + A["w_season"] * season_pts(s) for s, mp in (("away", mp_away), ("home", mp_home))}
    P = {}
    for s in sides:
        o = "home" if s == "away" else "away"
        giv = sb[s].get("totalGiveaways", 19) / max(1, sb[s].get("gamesPlayed", 12)); take_o = sb[o].get("totalTakeaways", 19) / max(1, sb[o].get("gamesPlayed", 12))
        raw = math.sqrt((giv / A["league_avg_giveaways_pg"]) * (take_o / A["league_avg_giveaways_pg"]))
        to_mult = raw ** 0.5
        fgp = (A["fg_prior"] * A["fg_prior_weight"] + (sb[s].get("fieldGoalPct", 84.0) / 100.0) * A["fg_season_weight"]) / (A["fg_prior_weight"] + A["fg_season_weight"])
        P[s] = dict(to_mult=to_mult, p_fg=fgp, ypp_prior=sb[s].get("yardsPerGame", 350.0) / A["plays_per_game"], giv_pg=giv, take_opp_pg=take_o)
    init_score = [teams["away"]["score"], teams["home"]["score"]]
    def mk(s, ppd_t, to_rate=None):
        p = P[s]; return Team(names[s], solve_k(ppd_t, p["to_mult"], p["p_fg"], to_rate), p["to_mult"], p["p_fg"], to_rate)
    cal = {s: exp_pts[s] / A["league_drives_per_team"] for s in sides}
    open_rec = 0 if state["opening_receiver"] == "away" else 1
    rng = random.Random(a.seed + 1)
    for it in range(4):
        tms = [mk("away", cal["away"]), mk("home", cal["home"])]
        sums = [0, 0]; dr = 0; N0 = 5000
        for _ in range(N0):
            e = {}; simulate_one(rng, tms, dict(score=[0, 0], rem=3600, start=("kickoff", open_rec), opening_receiver=open_rec, track_first=False, names=nlist), e)
            sums[0] += e["final"][0]; sums[1] += e["final"][1]; dr += e["drives"]
        got = {"away": sums[0] / N0, "home": sums[1] / N0}
        for s in sides: cal[s] *= exp_pts[s] / got[s]
    calib = dict(target_pts=exp_pts, simulated_pts_last_iter=got, mean_total_drives_per_game=dr / N0, ppd_target_calibrated=cal)
    live = {}; tms_live = []
    for s in sides:
        bx = box.get(s, {}); p = P[s]
        plays = num(bx.get("totalOffensivePlays"), 0) or 0; ypp = num(bx.get("yardsPerPlay"), None); post = p["ypp_prior"]
        if ypp is not None and plays > 0:
            post = (p["ypp_prior"] * A["ypp_prior_weight_plays"] + ypp * plays) / (A["ypp_prior_weight_plays"] + plays)
        m_eff = (post / p["ypp_prior"]) ** A["ypp_elasticity"]
        nm, qd = qb.get(s, (None, None)); qr = qb_rating(qd) if qd else None
        tdr = num(bx.get("totalDrives"), 0) or 0; tov = num(bx.get("turnovers"), 0) or 0
        r0 = A["base_to"] * p["to_mult"]
        to_post = (r0 * A["to_prior_weight_drives"] + tov) / (A["to_prior_weight_drives"] + tdr)
        ppd_live = cal[s] * m_eff
        t = mk(s, ppd_live, to_post); tms_live.append(t)
        live[names[s]] = dict(qb=nm, qb_season_rating=qr, ypp_prior=round(p["ypp_prior"], 3), ypp_live=ypp, ypp_posterior=round(post, 3), plays=plays,
                              ppd_multiplier_from_ypp=round(m_eff, 4), turnovers_live=tov, drives_live=tdr, to_rate_prior=round(r0, 4), to_rate_posterior=round(to_post, 4),
                              fg_prob=round(p["p_fg"], 3), tilt_k=round(t.k, 4), ppd_calibrated=round(cal[s], 3), ppd_live=round(ppd_live, 3),
                              season_giveaways_pg=round(p["giv_pg"], 2), opp_season_takeaways_pg=round(p["take_opp_pg"], 2))
    if state["mode"] == "kickoff":
        start = ("kickoff", 0 if state["receiving"] == "away" else 1)
    else:
        start = ("drive", 0 if state["offense"] == "away" else 1, state["yard"])
    init = dict(score=init_score, rem=state["rem"], start=start, opening_receiver=open_rec, track_first=True, names=nlist)
    rng = random.Random(a.seed); N = a.sims; R = []
    for _ in range(N):
        e = {}; simulate_one(rng, tms_live, init, e); R.append(e)
    def pr(f): return sum(1 for e in R if f(e)) / N
    AW, HM = names["away"], names["home"]
    win_a = pr(lambda e: e["final"][0] > e["final"][1]); win_h = pr(lambda e: e["final"][1] > e["final"][0]); tie = pr(lambda e: e["final"][0] == e["final"][1])
    sc_cnt = Counter(e["final"] for e in R)
    fmt = lambda s: "%s %d - %s %d" % (AW, s[0], HM, s[1])
    top_scores = [dict(score=fmt(s), p=round(c / N, 4)) for s, c in sc_cnt.most_common(8)]
    ma = sum(e["final"][0] for e in R) / N; mh = sum(e["final"][1] for e in R) / N
    hm = (sum(e["snaps"]["half"][0] for e in R) / N, sum(e["snaps"]["half"][1] for e in R) / N)
    qm = (sum(e["snaps"]["q3"][0] for e in R) / N, sum(e["snaps"]["q3"][1] for e in R) / N)
    hs = Counter(e["snaps"]["half"] for e in R).most_common(3); qs = Counter(e["snaps"]["q3"] for e in R).most_common(3)
    nxt = Counter((e["first"] or "none") for e in R); nxt_team = Counter((e["first"] or "none").split(" ")[0] for e in R)
    spread_line = spread if fav_away else -spread
    cover_a = pr(lambda e: e["final"][0] - e["final"][1] > spread_line)
    over = pr(lambda e: e["final"][0] + e["final"][1] > total)
    q3 = lambda e: e["snaps"]["q3"]
    comeback = pr(lambda e: (q3(e)[0] < q3(e)[1] and e["final"][0] > e["final"][1]) or (q3(e)[1] < q3(e)[0] and e["final"][1] > e["final"][0]))
    comeback7 = pr(lambda e: (q3(e)[1] - q3(e)[0] >= 7 and e["final"][0] > e["final"][1]) or (q3(e)[0] - q3(e)[1] >= 7 and e["final"][1] > e["final"][0]))
    fts = sorted(e["first_time"] for e in R if e["first_time"] is not None)
    ev = dict(
        win_prob={AW: win_a, HM: win_h, "tie_after_OT": tie},
        win_prob_tie_split={AW: win_a + tie / 2, HM: win_h + tie / 2},
        mean_final={AW: ma, HM: mh}, mean_total=ma + mh,
        mean_halftime={AW: hm[0], HM: hm[1]}, mean_after_q3={AW: qm[0], HM: qm[1]},
        most_likely_halftime=[dict(score=fmt(s), p=round(c / N, 4)) for s, c in hs],
        most_likely_after_q3=[dict(score=fmt(s), p=round(c / N, 4)) for s, c in qs],
        most_likely_final_scores=top_scores,
        next_score_type={k: round(v / N, 4) for k, v in nxt.most_common(10)}, next_score_team={k: round(v / N, 4) for k, v in nxt_team.items()},
        median_game_seconds_remaining_at_next_score=fts[len(fts) // 2] if fts else None,
        p_lead_change_ge1=pr(lambda e: e["lead_changes"] >= 1), p_lead_change_ge2=pr(lambda e: e["lead_changes"] >= 2), mean_lead_changes=sum(e["lead_changes"] for e in R) / N,
        p_overtime=pr(lambda e: e["ot"]), p_comeback_team_trailing_entering_Q4_wins=comeback, p_trailing_entering_Q4=pr(lambda e: q3(e)[0] != q3(e)[1]),
        p_comeback_from_7plus_entering_Q4=comeback7,
        p_defensive_td_any=pr(lambda e: e["dtd"] > 0), p_special_teams_td_any=pr(lambda e: e["sttd"] > 0), p_def_or_st_td_any=pr(lambda e: e["dtd"] + e["sttd"] > 0),
        p_over_total=over, p_away_cover=cover_a, p_home_cover=1 - cover_a,
        p_turnover_any=pr(lambda e: sum(e["tos"]) > 0), mean_turnovers=sum(sum(e["tos"]) for e in R) / N,
        p_away_td_before_half=pr(lambda e: e["tdh"][0] > 0), p_home_td_before_half=pr(lambda e: e["tdh"][1] > 0),
        p_away_score_before_half=pr(lambda e: e["tdh"][0] + e["fgh"][0] > 0), p_home_score_before_half=pr(lambda e: e["tdh"][1] + e["fgh"][1] > 0),
        p_away_leads_half=pr(lambda e: e["snaps"]["half"][0] > e["snaps"]["half"][1]), p_home_leads_half=pr(lambda e: e["snaps"]["half"][1] > e["snaps"]["half"][0]),
        p_tied_half=pr(lambda e: e["snaps"]["half"][0] == e["snaps"]["half"][1]),
        p_one_score_game_final=pr(lambda e: abs(e["final"][0] - e["final"][1]) <= 8), p_final_margin_le3=pr(lambda e: abs(e["final"][0] - e["final"][1]) <= 3),
        p_final_margin_ge14=pr(lambda e: abs(e["final"][0] - e["final"][1]) >= 14),
        p_one_score_entering_Q4=pr(lambda e: abs(q3(e)[0] - q3(e)[1]) <= 8),
        p_away_30plus=pr(lambda e: e["final"][0] >= 30), p_home_30plus=pr(lambda e: e["final"][1] >= 30), p_both_20plus=pr(lambda e: min(e["final"]) >= 20),
    )
    cands = [
        ("%s scores a touchdown before halftime" % HM, ev["p_home_td_before_half"], "bh_h"),
        ("%s scores another touchdown before halftime" % AW, ev["p_away_td_before_half"], "bh_a"),
        ("%s leads at halftime" % AW, ev["p_away_leads_half"], "half"), ("%s leads at halftime" % HM, ev["p_home_leads_half"], "half"),
        ("At least one lead change from here on", ev["p_lead_change_ge1"], "lead"), ("At least two lead changes", ev["p_lead_change_ge2"], "lead"),
        ("Next score of the game is a %s touchdown" % AW, ev["next_score_type"].get("%s TD" % AW, 0), "next"),
        ("Next score of the game is a %s touchdown" % HM, ev["next_score_type"].get("%s TD" % HM, 0), "next"),
        ("Next score of the game is a %s field goal" % HM, ev["next_score_type"].get("%s FG" % HM, 0), "next"),
        ("Next score of the game is a %s field goal" % AW, ev["next_score_type"].get("%s FG" % AW, 0), "next"),
        ("The team trailing entering the 4th quarter comes back to win", comeback, "comeback"),
        ("One-score game (<=8) entering the 4th quarter", ev["p_one_score_entering_Q4"], "close"),
        ("Game decided by one score (<=8)", ev["p_one_score_game_final"], "close"),
        ("A turnover happens in the rest of the game", ev["p_turnover_any"], "to"),
        ("A defensive or special-teams touchdown happens", ev["p_def_or_st_td_any"], "dst"),
        ("Game goes to overtime", ev["p_overtime"], "ot"),
        ("Combined score goes over %.1f" % total, over, "total"),
        ("%s covers %s" % (AW, m.get("details")), cover_a, "cover"),
    ]
    cands = [c for c in cands if 0.2 <= c[1] <= 0.90]  # near-certain events are not "key moments"
    ev["key_moment_candidates"] = [dict(text=t, p=round(p, 4)) for t, p, _ in sorted(cands, key=lambda x: -x[1])]
    chosen, used = [], set()
    for t, p, th in sorted(cands, key=lambda x: -x[1]):
        if th in used: continue
        used.add(th); chosen.append((t, p))
        if len(chosen) == 5: break
    ev["key_moments"] = ["%s (%d%%)" % (t, round(p * 100)) for t, p in chosen]
    espn_wp = (sm.get("winprobability") or [{}])[-1].get("homeWinPercentage")
    out = dict(label=LABEL, generated=dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S (box local, America/Denver)"), data_source=src, sims=N, seed=a.seed,
               game=dict(event=EVENT, matchup="%s @ %s" % (AW, HM), score={AW: init_score[0], HM: init_score[1]}, period=state["period"], clock=state["clock"],
                         detail=state["detail"], seconds_remaining=state["rem"], mode=state["mode"], next_offense=names[state.get("receiving") or state.get("offense")],
                         opening_receiver=names[state["opening_receiver"]], last_play=state["last_play"], drives_so_far=state["drive_log"]),
               market=dict(total=total, details=m.get("details"), moneylines=ml, away_moneyline_novig_prob=round(ml_nv_away, 4), implied_pts={AW: mp_away, HM: mp_home}),
               season_prior=dict(blend_pts=exp_pts, season_pts={names[s]: season_pts(s) for s in sides},
                                 team_season_stats={names[s]: {k: v for k, v in sb[s].items() if k in ("totalPointsPerGame", "opp_totalPointsPerGame", "yardsPerGame", "totalGiveaways", "totalTakeaways", "fieldGoalPct", "gamesPlayed", "thirdDownConvPct", "redzoneScoringPct")} for s in sides}),
               espn_live_home_win_prob=espn_wp, box_score_live=box, live_model_inputs=live, calibration=calib, results=ev, assumptions=ASSUME,
               stat_use=dict(weighted=["market total/spread", "season PF/PA", "season giveaways/takeaways", "season FG%", "season yards/game (prior yards per play)", "live yards/play", "live turnovers", "live score/clock/possession/drive history", "field position"],
                             observed_not_weighted=["1st downs", "3rd-down efficiency", "time of possession", "red-zone trips", "penalties", "QB season rating (already inside team PF; shown only)", "ESPN win probability (comparison only)"]))
    json.dump(out, open(os.path.join(a.outdir, "nfl_live_sim_results.json"), "w"), indent=1)
    r = ev; L = ["# %s @ %s - live drive-level Monte Carlo" % (AW, HM), "", "**%s**" % LABEL, "",
        "%d simulated games from: %s %d - %s %d, %s. %s" % (N, AW, init_score[0], HM, init_score[1], state["detail"],
              ("%s receive the kickoff next." % names[state["receiving"]]) if state["mode"] == "kickoff" else "%s have the ball (%s)." % (names[state["offense"]], state.get("down_distance"))),
        "Last play: %s" % state["last_play"], "", "## Win probability", ""] + ["- %s: %.1f%%" % (k, v * 100) for k, v in r["win_prob"].items()] + [
        "- ESPN live win prob, %s (for comparison): %s" % (HM, espn_wp), "- Pregame market no-vig %s: %.1f%%" % (AW, ml_nv_away * 100), "",
        "## Projected score", "", "- Mean final: %s %.1f - %s %.1f (total %.1f)" % (AW, ma, HM, mh, ma + mh),
        "- Most likely finals: " + "; ".join("%s (%.1f%%)" % (x["score"], x["p"] * 100) for x in top_scores[:4]),
        "- Halftime mean: %s %.1f - %s %.1f; most likely %s" % (AW, hm[0], HM, hm[1], "; ".join("%s (%.1f%%)" % (x["score"], x["p"] * 100) for x in r["most_likely_halftime"][:2])),
        "- After Q3 mean: %s %.1f - %s %.1f; most likely %s" % (AW, qm[0], HM, qm[1], "; ".join("%s (%.1f%%)" % (x["score"], x["p"] * 100) for x in r["most_likely_after_q3"][:2])), "",
        "## Key moments (from the sim)", ""] + ["- " + k for k in r["key_moments"]] + ["", "## Other event probabilities", ""]
    for k in ("next_score_type", "p_lead_change_ge1", "p_lead_change_ge2", "p_overtime", "p_comeback_team_trailing_entering_Q4_wins", "p_comeback_from_7plus_entering_Q4", "p_defensive_td_any", "p_special_teams_td_any", "p_over_total", "p_away_cover", "p_home_cover", "mean_turnovers", "p_turnover_any"):
        L.append("- %s: %s" % (k, json.dumps(r[k]) if isinstance(r[k], dict) else round(r[k], 4)))
    L += ["", "Over/under line %.1f; %s line: %s." % (total, AW, m.get("details")), "", "## Model inputs", "", "~~~json",
          json.dumps(dict(live=live, market=out["market"], season_prior=out["season_prior"], calibration=calib), indent=1), "~~~", "", "## Caveats", "",
          "- Speculative modeling only. Per-drive outcome shares, durations and the 63 plays/game conversion are fixed assumptions (listed in the JSON).",
          "- Early-game state: the pregame market/season prior dominates; in-game yards/play and turnovers move it only slightly.",
          "- Not modeled: injuries, weather, QB/matchup specifics, onside kicks, timeouts, in-drive penalties, 4th-down decisions beyond the DOWNS rate."]
    open(os.path.join(a.outdir, "nfl_live_sim_results.md"), "w").write("\n".join(L) + "\n")
    print(json.dumps({k: out["results"][k] for k in ("win_prob", "mean_final", "mean_halftime", "mean_after_q3", "key_moments")}, indent=1))
    print(json.dumps(calib)); print(state["detail"], init_score)

if __name__ == "__main__":
    main()
