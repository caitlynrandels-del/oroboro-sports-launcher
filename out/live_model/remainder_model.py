#!/usr/bin/env python3
"""Oroboro remainder-of-game NHL model.  SPECULATIVE MODELING ONLY. Not betting advice.

Pipeline (Oroboro): Isolate (live state) -> Reduce (per-team goal rates) ->
Process (score-effect Monte Carlo of the time left) -> Reconcile (blend with the
existing live logistic p_live) -> Recombine (sealed, hash-chained prediction line).

  backtest : walk-forward over the cached NHL play-by-play (public_data/nhl/pbp),
             compares p_live (baseline), Monte Carlo alone and the ensemble by
             log loss / Brier.  Every snapshot uses only coefficients/weights fit
             on games dated strictly before it.
  live     : polls ESPN for one game, appends a SHA-256 chained JSONL line on
             first run and on every goal / period change, and a scoring line at final.

Components
  * Team rates: NHL stats API team summary (goals for/against per game), prior
    season for backtest games, current season for live, shrunk to league mean.
  * Score effects + empty net: goal-rate multipliers by (team margin state,
    late P3 phase) counted from prior PBP games, shrunk toward 1.
  * Goalie: live only, opponent rate scaled by shrunk (1-sv%)/(1-league sv%).
  * OT: 5 min sudden death with relative rates; shootout = coin flip.
  * p_live: logit(p_sealed) + margin/(sd*sqrt(t+.02)) + b_shots*shot_diff + b_pp*pp
    (same form as out/daily/live_run.py), refit walk-forward in backtest.
  * Ensemble: logit(p) = w*logit(p_mc) + (1-w)*logit(p_live), w chosen by
    walk-forward log loss on prior games (grid 0..1).
"""
import argparse, hashlib, json, math, os, sys, time, datetime as dt
import numpy as np

LABEL = "SPECULATIVE MODELING ONLY. Not betting or financial advice."
HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
STATES = [-2, -1, 0, 1, 2]           # team-perspective margin, clipped
LATE = 180                           # last 3 min of regulation = empty-net phase
DT = 30                              # sim step seconds
W_GRID = [round(x * 0.05, 2) for x in range(21)]
DENVER = dt.timezone(dt.timedelta(hours=-7))


def logit(p):
    p = min(max(float(p), 1e-4), 1 - 1e-4); return math.log(p / (1 - p))

def sig(z):
    z = max(-30, min(30, z)); return 1 / (1 + math.exp(-z))

def mmss(s):
    try:
        m, x = str(s).split(":")[:2]; return int(m) * 60 + int(float(x))
    except Exception:
        return None

def http_json(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

# ---------------------------------------------------------------- team rates
def load_team_rates(path):
    d = json.load(open(path))["data"]
    gf = {r["teamFullName"]: r["goalsForPerGame"] for r in d}
    ga = {r["teamFullName"]: r["goalsAgainstPerGame"] for r in d}
    gp = {r["teamFullName"]: r["gamesPlayed"] for r in d}
    lg = float(np.mean(list(gf.values())))
    return dict(gf=gf, ga=ga, gp=gp, lg=lg)

def strengths(tr, home, away, shrink_k=20.0):
    def s(name, table):
        if name not in table[ "gf"]:
            return 1.0, 1.0
        w = tr["gp"][name] / (tr["gp"][name] + shrink_k)
        att = 1 + w * (tr["gf"][name] / tr["lg"] - 1)
        dfn = 1 + w * (tr["ga"][name] / tr["lg"] - 1)
        return att, dfn
    ah, dh = s(home, tr); aa, da = s(away, tr)
    return ah * da, aa * dh       # home attack x away defence, away attack x home defence

# ---------------------------------------------------------------- PBP parsing
def team_name(t):
    pn = (t.get("placeName") or {}).get("default", ""); cn = (t.get("commonName") or {}).get("default", "")
    return (pn + " " + cn).strip()

def parse_game(d):
    plays = d.get("plays") or []
    if len(plays) < 20: return None
    H, A = d["homeTeam"], d["awayTeam"]
    hs_f, as_f = H.get("score"), A.get("score")
    if hs_f is None or as_f is None or hs_f == as_f: return None
    hid, aid = H["id"], A["id"]
    goals = []                    # (elapsed_reg_seconds, +1 home / -1 away), regulation only
    snaps = []; hs = as_ = hsh = ash = 0; ot_goal = False
    for pl in plays:
        typ = pl.get("typeDescKey") or ""; det = pl.get("details") or {}
        pdsc = pl.get("periodDescriptor") or {}; per = pdsc.get("number") or 1; ptype = pdsc.get("periodType") or "REG"
        rem_p = mmss(pl.get("timeRemaining"))
        if rem_p is None: continue
        reg = ptype == "REG" and per <= 3
        rem = rem_p + max(0, 3 - per) * 1200 if reg else 0
        tid = det.get("eventOwnerTeamId")
        if typ in ("shot-on-goal", "goal"):
            if tid == hid: hsh += 1
            elif tid == aid: ash += 1
        if typ == "goal":
            if tid == hid: hs += 1
            elif tid == aid: as_ += 1
            if reg: goals.append((3600 - rem, 1 if tid == hid else -1))
            else: ot_goal = True
        sit = str(pl.get("situationCode") or "1551"); pp = 0
        if len(sit) == 4 and sit.isdigit():
            ask, ag, hg, hsk = [int(c) for c in sit]
            pp = 1 if hsk > ask else (-1 if ask > hsk else 0)
        if typ in ("goal", "period-end") and reg:
            snaps.append(dict(rem=rem, frac=rem / 3600.0, hs=hs, as_=as_, margin=hs - as_,
                              shot_diff=hsh - ash, pp=pp if typ == "goal" else 0))
    reg_h = sum(1 for _, s in goals if s > 0); reg_a = len(goals) - reg_h
    went_ot = reg_h == reg_a
    return dict(id=d.get("id"), date=(d.get("gameDate") or "").replace("-", ""), season=d.get("season"),
                home=team_name(H), away=team_name(A), y=1 if hs_f > as_f else 0, goals=goals,
                went_ot=went_ot, ot_decided=went_ot and ot_goal, snaps=snaps, hf=hs_f, af=as_f)

def load_pbp(pbp_dir):
    out = []
    for fn in sorted(os.listdir(pbp_dir)):
        if not fn.endswith(".json"): continue
        try: g = parse_game(json.load(open(os.path.join(pbp_dir, fn))))
        except Exception: g = None
        if g: out.append(g)
    out.sort(key=lambda g: (g["date"], g["id"]))
    return out

def state_counts(g):
    """Per-game goal counts and seconds spent in each (team margin state, phase) cell, both teams pooled."""
    G = np.zeros((5, 2)); T = np.zeros((5, 2)); hg = ag = 0
    t0 = 0; m = 0; ev = sorted(g["goals"]) + [(3600, 0)]
    def add_time(a, b, m):
        for team_sign in (1, -1):
            s = max(-2, min(2, team_sign * m)) + 2
            n_late = max(0, b - max(a, 3600 - LATE)); n_norm = (b - a) - n_late
            T[s, 0] += n_norm; T[s, 1] += n_late
    for t, side in ev:
        add_time(t0, t, m)
        if side:
            s = max(-2, min(2, side * m)) + 2; ph = 1 if t >= 3600 - LATE else 0
            G[s, ph] += 1; m += side
            if side > 0: hg += 1
            else: ag += 1
        t0 = t
    return G, T, hg, ag

def fit_effects(games):
    G = np.zeros((5, 2)); T = np.zeros((5, 2)); hg = ag = 0; n_ot = n_otd = 0
    for g in games:
        g_, t_, h, a = g["_sc"]; G += g_; T += t_; hg += h; ag += a
        if g["went_ot"]: n_ot += 1; n_otd += int(g["ot_decided"])
    base = G.sum() / max(T.sum(), 1)                 # goals per team-second
    prior = 6.0                                      # pseudo-goals shrinking cells to multiplier 1 (or to normal-phase value)
    mult = np.ones((5, 2))
    for s in range(5):
        mult[s, 0] = (G[s, 0] + prior) / (T[s, 0] * base + prior)
        mult[s, 1] = (G[s, 1] + prior * mult[s, 0]) / (T[s, 1] * base + prior)
    home_adv = math.sqrt((hg + 20) / (ag + 20))
    ot_dec = (n_otd + 6) / (n_ot + 10)               # share of OTs decided before shootout (shrunk to 0.6)
    return dict(base_per60=base * 3600, mult=mult.round(4).tolist(), home_adv=home_adv, ot_decided=ot_dec)

# ---------------------------------------------------------------- Monte Carlo
def simulate(hs, as_, rem, lam_h60, lam_a60, eff, n=20000, seed=7, pre_home_p=0.5):
    rng = np.random.default_rng(seed)
    mult = np.asarray(eff["mult"])
    h = np.full(n, hs, dtype=np.int64); a = np.full(n, as_, dtype=np.int64)
    t = rem
    lh, la = lam_h60 / 3600.0, lam_a60 / 3600.0
    per_h = np.zeros((3, n), dtype=np.int64); per_a = np.zeros((3, n), dtype=np.int64)
    pull = np.zeros(n, dtype=bool); pulled_checked = rem <= LATE
    if rem <= LATE:
        pull = np.isin(np.abs(h - a), (1, 2))
    while t > 0:
        step = min(DT, t); ph = 1 if t <= LATE else 0
        m = h - a
        sh = np.clip(m, -2, 2) + 2; sa = np.clip(-m, -2, 2) + 2
        gh = rng.poisson(lh * mult[sh, ph] * step); ga = rng.poisson(la * mult[sa, ph] * step)
        h += gh; a += ga
        pi = min(2, int((3600 - t) // 1200))
        per_h[pi] += gh; per_a[pi] += ga
        t -= step
        if not pulled_checked and t <= LATE:
            pull = np.isin(np.abs(h - a), (1, 2)); pulled_checked = True
    tie = h == a; nt = int(tie.sum())
    if nt:
        dec = rng.random(nt) < eff["ot_decided"]
        ph_ot = lam_h60 / (lam_h60 + lam_a60)
        home_ot = np.where(dec, rng.random(nt) < ph_ot, rng.random(nt) < 0.5)
        hh = h[tie]; aa = a[tie]; hh += home_ot; aa += ~home_ot
        h[tie] = hh; a[tie] = aa
    simulate.extra = dict(per_h=per_h, per_a=per_a, pull=pull)
    return h, a, tie

def mc_prob(state, lam, eff, n=4000, seed=1):
    h, a, _ = simulate(state["hs"], state["as_"], state["rem"], lam[0], lam[1], eff, n=n, seed=seed)
    return float(np.mean(h > a))

# ---------------------------------------------------------------- p_live
def p_live(p0, margin, frac, shot_diff, pp, c):
    z = logit(p0) + margin / (c["sd"] * math.sqrt(frac + 0.02))
    if shot_diff is not None: z += c["b_shots"] * shot_diff
    z += c["b_pp"] * pp
    return sig(z)

def fit_plive(games):
    from sklearn.linear_model import LogisticRegression
    X, y = [], []
    for g in games:
        for s in g["snaps"]:
            X.append([s["margin"] / math.sqrt(s["frac"] + 0.02), s["shot_diff"], s["pp"]]); y.append(g["y"])
    lr = LogisticRegression(C=1.0, max_iter=1000).fit(np.asarray(X), np.asarray(y))
    c0, c1, c2 = lr.coef_[0]
    return dict(sd=(1 / c0) if c0 > 0.05 else 2.7, b_shots=float(c1), b_pp=float(c2))

def blend(pm, pl, w):
    return sig(w * logit(pm) + (1 - w) * logit(pl))

# ---------------------------------------------------------------- backtest
def season_rates_path(datadir, season):
    p = os.path.join(datadir, f"teams_{season}.json"); return p if os.path.exists(p) else None

def backtest(pbp_dir, datadir, out_json, min_train=30):
    games = load_pbp(pbp_dir)
    for g in games: g["_sc"] = state_counts(g)
    rate_cache = {}
    rows = []; per_game = []
    for i, g in enumerate(games):
        prior = [x for x in games if x["date"] < g["date"]]
        if len(prior) < min_train: continue
        eff = fit_effects(prior)
        c = fit_plive(prior)
        prev_season = int(str(g["season"])[:4]) - 1; prev = f"{prev_season}{prev_season+1}"
        if prev not in rate_cache:
            p = season_rates_path(datadir, prev); rate_cache[prev] = load_team_rates(p) if p else None
        tr = rate_cache[prev]
        sh, sa = strengths(tr, g["home"], g["away"]) if tr else (1.0, 1.0)
        b60 = eff["base_per60"]
        lam = (b60 * sh * eff["home_adv"], b60 * sa / eff["home_adv"])
        p0 = mc_prob(dict(hs=0, as_=0, rem=3600), lam, eff, n=6000, seed=11)
        for k, s in enumerate(g["snaps"]):
            pm = mc_prob(s, lam, eff, n=3000, seed=100 + k)
            pl = p_live(p0, s["margin"], s["frac"], s["shot_diff"], s["pp"], c)
            rows.append(dict(gid=g["id"], date=g["date"], y=g["y"], rem=s["rem"], pm=pm, pl=pl))
    # walk-forward weight: for each game date, choose w on rows from earlier dates
    def ll(p, y):
        p = min(max(p, 1e-4), 1 - 1e-4); return -(y * math.log(p) + (1 - y) * math.log(1 - p))
    dates = sorted(set(r["date"] for r in rows)); w_hist = {}
    for d in dates:
        past = [r for r in rows if r["date"] < d]
        if len(past) < 100: w_hist[d] = 0.5; continue
        w_hist[d] = min(W_GRID, key=lambda w: sum(ll(blend(r["pm"], r["pl"], w), r["y"]) for r in past))
    for r in rows:
        r["w"] = w_hist[r["date"]]; r["pe"] = blend(r["pm"], r["pl"], r["w"])
    def score(key, sub):
        return dict(n=len(sub), logloss=round(float(np.mean([ll(r[key], r["y"]) for r in sub])), 4),
                    brier=round(float(np.mean([(r[key] - r["y"]) ** 2 for r in sub])), 4))
    out = dict(label=LABEL, n_games=len(set(r["gid"] for r in rows)), n_snapshots=len(rows),
               note="Walk-forward: every snapshot scored with effects, p_live coefficients, team rates (previous season) and blend weight fit only on earlier-dated games. Snapshots = each regulation goal and period end, as in live_run.py. Pre-game prob for p_live = Monte Carlo at puck drop (no historical sealed picks exist for these games).",
               overall={k: score(k, rows) for k in ("pl", "pm", "pe")},
               third_period={k: score(k, [r for r in rows if r["rem"] <= 1200]) for k in ("pl", "pm", "pe")},
               keys=dict(pl="p_live baseline", pm="Monte Carlo alone", pe="ensemble"),
               w_final_walkforward=min(W_GRID, key=lambda w: sum(ll(blend(r["pm"], r["pl"], w), r["y"]) for r in rows)),
               w_path=w_hist)
    json.dump(out, open(out_json, "w"), indent=1)
    import csv
    with open(out_json.replace(".json", "_snapshots.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    return out

# ---------------------------------------------------------------- live
def espn_state(event):
    d = http_json(f"https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/summary?event={event}")
    comp = d["header"]["competitions"][0]; st = comp["status"]
    teams = {c["homeAway"]: c for c in comp["competitors"]}
    H, A = teams["home"], teams["away"]
    per = int(st.get("period") or 1); rem_p = mmss(st.get("displayClock")) or 0
    name = st["type"]["name"]
    rem = rem_p + max(0, 3 - per) * 1200 if per <= 3 else 0
    shots = {}
    for t in (d.get("boxscore") or {}).get("teams", []):
        ab = t["team"]["abbreviation"]
        for s in t.get("statistics", []):
            if s.get("name") in ("shotsTotal", "shots"):
                try: shots[ab] = int(float(s.get("displayValue")))
                except Exception: pass
    ha, aa = H["team"]["abbreviation"], A["team"]["abbreviation"]
    sd = (shots[ha] - shots[aa]) if ha in shots and aa in shots else None
    return dict(fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                status=name, detail=st["type"].get("detail"), completed=bool(st["type"].get("completed")),
                period=per, clock=st.get("displayClock"), rem=rem, frac=rem / 3600.0,
                home=ha, away=aa, home_name=H["team"]["displayName"], away_name=A["team"]["displayName"],
                hs=int(H.get("score") or 0), as_=int(A.get("score") or 0), h_shots=shots.get(ha), a_shots=shots.get(aa),
                shot_diff=sd, pp=0, pp_note="ESPN summary gives no live strength state; pp=0 between whistles is assumed",
                _raw=d)

def goalie_mult(goalies, team_abbrev, name_hint, k=1000.0):
    lg = sum(g["saves"] for g in goalies) / max(sum(g["shotsAgainst"] for g in goalies), 1)
    for g in goalies:
        if name_hint and name_hint.lower() in g["goalieFullName"].lower():
            w = g["shotsAgainst"] / (g["shotsAgainst"] + k)
            sv = w * g["savePct"] + (1 - w) * lg
            return (1 - sv) / (1 - lg), dict(goalie=g["goalieFullName"], sv=g["savePct"], sa=g["shotsAgainst"], lg_sv=round(lg, 4), shrunk_sv=round(sv, 4))
    return 1.0, dict(goalie=name_hint, note="not found; no adjustment")

# ---------------------------------------------------------------- all variables (Oroboro: every measurable is a variable)
BOX = ["shotsTotal", "hits", "blockedShots", "takeaways", "giveaways", "faceoffsWon", "penalties", "penaltyMinutes",
       "powerPlayOpportunities", "powerPlayGoals", "shortHandedGoals"]

def box_stats(d):
    out = {}
    for t in d["boxscore"]["teams"]:
        ab = t["team"]["abbreviation"]; out[ab] = {}
        for x in t["statistics"]:
            if x["name"] in BOX:
                try: out[ab][x["name"]] = float(x["displayValue"])
                except Exception: pass
    return out

def per_period(d, home, away):
    ids = {c["team"]["id"]: c["team"]["abbreviation"] for c in d["header"]["competitions"][0]["competitors"]}
    goals = {home: {}, away: {}}; shots = {home: {}, away: {}}
    for c in d["header"]["competitions"][0]["competitors"]:
        ab = c["team"]["abbreviation"]
        for i, l in enumerate(c.get("linescores") or []):
            goals[ab][i + 1] = int(float(l.get("displayValue") or 0))
    for pl in d.get("plays") or []:
        if pl["type"]["text"] in ("Shot", "Goal") and pl.get("team"):
            ab = ids.get(pl["team"]["id"]); per = pl["period"]["number"]
            if ab: shots[ab][per] = shots[ab].get(per, 0) + 1
    return goals, shots

def goalie_lines(d):
    out = {}
    for t in d["boxscore"]["players"]:
        ab = t["team"]["abbreviation"]
        for grp in t["statistics"]:
            if grp.get("name") != "goalies": continue
            for a in grp["athletes"]:
                st = dict(zip(grp["keys"], a["stats"]))
                if st.get("timeOnIce") not in (None, "0:00", "--"):
                    out.setdefault(ab, []).append(dict(name=a["athlete"]["displayName"], sa=int(float(st["shotsAgainst"])),
                                                     sv=int(float(st["saves"])), ga=int(float(st["goalsAgainst"]))))
    return out

def skaters(d):
    out = {}
    for t in d["boxscore"]["players"]:
        ab = t["team"]["abbreviation"]
        for grp in t["statistics"]:
            if grp.get("name") not in ("forwards", "defenses"): continue
            for a in grp["athletes"]:
                if a["athlete"].get("scratched"): continue
                st = dict(zip(grp["keys"], a["stats"]))
                try: ytd = int(float(st.get("ytdGoals") or 0)); g = int(float(st.get("goals") or 0))
                except Exception: continue
                out.setdefault(ab, []).append(dict(name=a["athlete"]["displayName"], ytd=ytd, g=g, sog=st.get("shotsTotal")))
    return out

def team_season(cfg, name):
    for r in json.load(open(cfg["team_rates"]))["data"]:
        if r["teamFullName"] == name: return r
    return {}

def variables(st, pred, cfg, h, a, tie):
    """Isolate -> Reduce -> Process -> Reconcile -> Recombine for every measurable variable."""
    d = st["_raw"]; H, A = st["home"], st["away"]
    rem_min = st["rem"] / 60.0; el_min = max(60.0 - rem_min, 1.0)
    box = box_stats(d); gper, sper = per_period(d, H, A); gl = goalie_lines(d); sk = skaters(d)
    seas = {H: team_season(cfg, st["home_name"]), A: team_season(cfg, st["away_name"])}
    ex = simulate.extra; V = []
    def add(var, team, cur, pred_final, method, rem=None, unit=""):
        V.append(dict(variable=var, team=team, current=cur, predicted_remaining=rem,
                      predicted_final=pred_final, method=method))
    # goals (MC)
    for ab, arr, cur in ((H, h, st["hs"]), (A, a, st["as_"])):
        add("goals", ab, cur, round(float(arr.mean()), 2), "Monte Carlo (score effects, goalie, team rates)", round(float(arr.mean() - cur), 2))
    # period goals (regulation, MC for remaining part)
    for ab, per_arr in ((H, ex["per_h"]), (A, ex["per_a"])):
        for k in range(3):
            cur = gper[ab].get(k + 1, 0) if k + 1 <= st["period"] else 0
            add(f"goals_P{k+1}", ab, cur, round(cur + float(per_arr[k].mean()), 2), "linescore + Monte Carlo remainder", round(float(per_arr[k].mean()), 2))
    # shots: blend in-game pace with season rate (shots for x opp shots against / 2), weight by elapsed time
    shot_rem = {}
    for ab, opp in ((H, A), (A, H)):
        cur = int(box.get(ab, {}).get("shotsTotal", 0))
        sf = seas[ab].get("shotsForPerGame"); sa = seas[opp].get("shotsAgainstPerGame")
        season60 = (sf + sa) / 2 if sf and sa else None
        pace60 = cur / el_min * 60; w = el_min / (el_min + 20.0)
        r60 = w * pace60 + (1 - w) * season60 if season60 else pace60
        shot_rem[ab] = r60 * rem_min / 60
        add("shots_on_goal", ab, cur, round(cur + shot_rem[ab], 1), f"pace/season blend (w_pace={w:.2f}); season from NHL stats API", round(shot_rem[ab], 1))
        for k in range(1, 4):
            c = sper[ab].get(k, 0)
            if k < st["period"]: add(f"shots_P{k}", ab, c, c, "final for period (ESPN plays: Shot+Goal)", 0)
            elif k == st["period"] and st["status"] != "STATUS_END_PERIOD": 
                r = r60 * (st["rem"] - (3 - k) * 1200) / 3600; add(f"shots_P{k}", ab, c, round(c + r, 1), "current period: plays + rate", round(r, 1))
            elif k > st["period"] or (k == st["period"] and st["status"] == "STATUS_END_PERIOD"):
                if k == st["period"]: add(f"shots_P{k}", ab, c, c, "final for period", 0)
                else: r = r60 * 20 / 60; add(f"shots_P{k}", ab, 0, round(r, 1), "future period: rate x 20 min", round(r, 1))
    # saves / save pct (goalie of record = goalie currently with most TOI listed last)
    for ab, opp, opp_goals in ((H, A, a), (A, H, h)):
        g = (gl.get(ab) or [{}])[-1]
        if not g: add("saves", ab, None, None, "not modeled: no goalie line"); continue
        opp_cur = st["as_"] if opp == A else st["hs"]
        ga_rem = float(opp_goals.mean()) - opp_cur; sa_rem = shot_rem[opp]
        sv_f = g["sv"] + max(sa_rem - ga_rem, 0); sa_f = g["sa"] + sa_rem
        add("saves", ab + " " + g["name"], g["sv"], round(sv_f, 1), "opp shots remaining - opp goals remaining (MC)", round(sa_rem - ga_rem, 1))
        add("save_pct", ab + " " + g["name"], round(g["sv"] / g["sa"], 3) if g["sa"] else None, round(sv_f / sa_f, 3) if sa_f else None, "derived")
        add("shutout_by_" + ab, ab, opp_cur == 0, round(float(np.mean(opp_goals == 0)), 4), "Monte Carlo P(opp ends at 0)")
    # pace-only counting stats (no season source wired in) incl. penalties / PP
    pen_rem = {}
    for var in ("hits", "blockedShots", "takeaways", "giveaways", "faceoffsWon", "penalties", "penaltyMinutes"):
        for ab in (H, A):
            cur = box.get(ab, {}).get(var)
            if cur is None: add(var, ab, None, None, "not modeled: not in ESPN box"); continue
            r = cur / el_min * rem_min
            if var == "penalties": pen_rem[ab] = r
            add(var, ab, int(cur), round(cur + r, 1), "in-game pace only (no season source wired in)", round(r, 1))
    for ab, opp in ((H, A), (A, H)):
        cur = box.get(ab, {}).get("powerPlayOpportunities", 0); ppg = box.get(ab, {}).get("powerPlayGoals", 0)
        r = pen_rem.get(opp, 0)
        add("power_play_opportunities", ab, int(cur), round(cur + r, 2), "opponent penalty pace", round(r, 2))
        pct = seas[ab].get("powerPlayPct")
        if pct is not None:
            add("power_play_goals", ab, int(ppg), round(ppg + r * pct, 2), f"PP opps remaining x season PP% {pct:.3f}", round(r * pct, 2))
    # empty net
    add("pull_goalie_scenario", "either", None, round(float(ex["pull"].mean()), 4), "MC P(margin 1-2 with 3:00 left); EN goals themselves are inside the late-phase goal multipliers, not counted separately")
    add("empty_net_goals", "either", None, None, "not modeled separately (no EN-specific feed); see pull_goalie_scenario")
    add("overtime", "either", None, round(float(np.mean(tie)), 4), "MC P(tied after regulation)")
    # who scores: share of dressed skaters' season goals x team expected remaining goals
    scorers = []
    for ab, arr, cur in ((H, h, st["hs"]), (A, a, st["as_"])):
        lst = sk.get(ab, []); tot = sum(x["ytd"] for x in lst) or 1; eg = float(arr.mean()) - cur
        for x in lst:
            if x["ytd"] <= 0: continue
            pr = 1 - math.exp(-eg * x["ytd"] / tot)
            scorers.append(dict(team=ab, player=x["name"], season_goals=x["ytd"], goals_tonight=x["g"], p_scores_rest_of_game=round(pr, 3)))
    scorers.sort(key=lambda r: -r["p_scores_rest_of_game"])
    return V, scorers[:8]

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def last_hash(path):
    if not os.path.exists(path): return "GENESIS"
    lines = [l for l in open(path) if l.strip()]
    return json.loads(lines[-1])["sha256"] if lines else "GENESIS"

def append(path, rec):
    rec["prev_sha256"] = last_hash(path)
    body = json.dumps(rec, sort_keys=True); rec["sha256"] = sha(rec["prev_sha256"] + body)
    with open(path, "a") as f: f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec

def predict(st, cfg):
    eff = cfg["effects"]; tr = load_team_rates(cfg["team_rates"])
    sh, sa = strengths(tr, st["home_name"], st["away_name"])
    b60 = eff["base_per60"]
    gm_h, gi_h = goalie_mult(cfg["goalies"], st["away"], cfg["away_goalie"])   # away goalie faces home shots
    gm_a, gi_a = goalie_mult(cfg["goalies"], st["home"], cfg["home_goalie"])
    lam_h = b60 * sh * eff["home_adv"] * gm_h; lam_a = b60 * sa / eff["home_adv"] * gm_a
    h, a, tie = simulate(st["hs"], st["as_"], st["rem"], lam_h, lam_a, eff, n=40000, seed=2026)
    p_mc_home = float(np.mean(h > a))
    p_l_home = p_live(cfg["p_sealed_home"], st["hs"] - st["as_"], st["frac"], st["shot_diff"], st["pp"], cfg["plive"])
    w = cfg["w"]; p_e_home = blend(p_mc_home, p_l_home, w)
    fav_is_away = cfg["focus"] == "away"
    f = (lambda p: 1 - p) if fav_is_away else (lambda p: p)
    fs, os_ = (a, h) if fav_is_away else (h, a)
    marg = fs - os_; vals, cnt = np.unique(np.clip(marg, -4, 7), return_counts=True)
    tot = h + a
    T, O = (st["away"], st["home"]) if fav_is_away else (st["home"], st["away"])
    return dict(
        focus_team=T, opponent=O,
        p_win={"ensemble": round(f(p_e_home), 4), "monte_carlo": round(f(p_mc_home), 4), "p_live_baseline": round(f(p_l_home), 4)},
        blend_weight_mc=w,
        expected_final={T: round(float(fs.mean()), 2), O: round(float(os_.mean()), 2)},
        margin_dist={f"{T}{int(v):+d}" if v not in (-4, 7) else (f"{T}<=-4" if v == -4 else f"{T}>=+7"): round(c / len(marg), 4) for v, c in zip(vals, cnt)},
        p_opp_scores_at_least_once=round(float(np.mean(os_ >= 1)), 4),
        p_shutout_by_focus=round(float(np.mean(os_ == 0)), 4),
        p_overtime=round(float(np.mean(tie)), 4),
        illustrative_totals={f"over_{x}": round(float(np.mean(tot > x)), 4) for x in (5.5, 6.5, 7.5)},
        rates_per60={st["home"]: round(lam_h, 3), st["away"]: round(lam_a, 3)},
        goalies={st["home"]: gi_a, st["away"]: gi_h}, _arrays=(h, a, tie))

def pct(p):
    return f"{p*100:.1f}%" if (p >= 0.95 or p <= 0.05) else f"{p:.0%}"

def narrate(st, pred, prev):
    T, O = pred["focus_team"], pred["opponent"]
    p = pred["p_win"]["ensemble"]
    fs = st["as_"] if pred["focus_team"] == st["away"] else st["hs"]; os_ = st["hs"] + st["as_"] - fs
    lead = fs - os_
    ef = pred["expected_final"]
    if lead > 0:
        need = f"{O} needs {lead}+ goal{'s' if lead > 1 else ''} to tie"
        verb = "very likely holds" if p >= 0.95 else ("likely holds" if p >= 0.75 else "leads but it is live")
        exp = f"{T} {verb} ({pct(p)}); {need}. Expected final {T} {ef[T]:.1f}-{ef[O]:.1f} {O}."
    elif lead < 0:
        exp = f"{T} trails; {T} needs {-lead}+ goal{'s' if -lead > 1 else ''} to tie. {T} win chance {pct(p)}. Expected final {T} {ef[T]:.1f}-{ef[O]:.1f} {O}."
    else:
        exp = f"Tied; {T} win chance {pct(p)}, OT chance {pred['p_overtime']:.0%}. Expected final {T} {ef[T]:.1f}-{ef[O]:.1f} {O}."
    if prev is None:
        adj = "First remainder-of-game prediction for this game (no earlier line)."
    else:
        ps, pp_ = prev["state"], prev["prediction"]["p_win"]["ensemble"]
        bits = []
        if (ps["hs"], ps["as_"]) != (st["hs"], st["as_"]):
            bits.append(f"score changed {ps['away']} {ps['as_']}-{ps['hs']} {ps['home']} -> {st['away']} {st['as_']}-{st['hs']} {st['home']}")
        if ps["period"] != st["period"] or ps["status"] != st["status"]:
            bits.append(f"clock moved to {st['detail']}")
        mins = (ps["rem"] - st["rem"]) / 60.0
        if mins > 0: bits.append(f"{mins:.0f} min of game time used up")
        adj = ("; ".join(bits) or "new poll, state unchanged") + f". {T} win chance {pct(pp_)} -> {pct(p)}."
    return exp, adj

def write_latest(args, rec):
    path = os.path.join(os.path.dirname(os.path.abspath(args.log)), "latest.json")
    tmp = path + ".tmp"; json.dump(rec, open(tmp, "w"), indent=1); os.replace(tmp, path)

def live(args):
    cfg = json.load(open(args.config))
    log = args.log; last_key = None; tries = 0; last_t = 0
    while True:
        try:
            st = espn_state(args.event); tries = 0
        except Exception as e:
            tries += 1
            if tries > 30: break
            time.sleep(60); continue
        try: pens = tuple(sorted((k, v.get("penalties")) for k, v in box_stats(st["_raw"]).items()))
        except Exception: pens = None
        key = (st["period"], st["hs"], st["as_"], st["status"], pens)
        if last_key is not None and time.time() - last_t > 300: last_key = None
        now_den = dt.datetime.now(DENVER).isoformat(timespec="seconds")
        st_raw = st["_raw"]
        if st["completed"] or st["status"] in ("STATUS_FINAL",):
            lines = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
            preds = [l for l in lines if l.get("type") == "prediction"]
            T = cfg["focus_abbrev"]; won = (st["as_"] > st["hs"]) if cfg["focus"] == "away" else (st["hs"] > st["as_"])
            sc = []
            for p in preds:
                pw = p["prediction"]["p_win"]["ensemble"]; pb = p["prediction"]["p_win"]["p_live_baseline"]
                pmc = p["prediction"]["p_win"]["monte_carlo"]
                sc.append(dict(at=p["at_america_denver"], state=p["state"]["detail"], p_ens=pw, p_mc=pmc, p_live=pb,
                               brier_ens=round((pw - won) ** 2, 4), brier_live=round((pb - won) ** 2, 4),
                               exp_final=p["prediction"]["expected_final"]))
            append(log, dict(type="final_scoring", label=LABEL, at_america_denver=now_den, event=args.event,
                             final={st["home"]: st["hs"], st["away"]: st["as_"]}, focus_won=bool(won), detail=st["detail"],
                             per_prediction=sc))
            write_latest(args, json.loads(open(log).read().splitlines()[-1]))
            break
        if key != last_key:
            pred = predict(st, cfg)
            h_, a_, t_ = pred.pop("_arrays")
            try:
                VARS, SCORERS = variables(st, pred, cfg, h_, a_, t_)
            except Exception as e:
                VARS, SCORERS = [dict(variable="variables_error", current=str(e))], []
            raw = st.pop("_raw", None)
            prev = None
            if os.path.exists(log):
                pl_ = [json.loads(l) for l in open(log) if l.strip()]
                pl_ = [l for l in pl_ if l.get("type") == "prediction"]
                prev = pl_[-1] if pl_ else None
            exp, adj = narrate(st, pred, prev)
            if prev:
                pv = {(v["variable"], v.get("team")): v for v in prev.get("variables", [])}
                for v in VARS:
                    o = pv.get((v["variable"], v.get("team")))
                    if o and isinstance(v.get("predicted_final"), (int, float)) and isinstance(o.get("predicted_final"), (int, float)):
                        v["change_since_last"] = round(v["predicted_final"] - o["predicted_final"], 3)
            rec = append(log, dict(type="prediction", expectation=exp, adjusted_because=adj, variables=VARS, likely_scorers=SCORERS,
                                       oroboro_stages=dict(isolate="ESPN live state + box score", reduce="team/goalie/player rates",
                                                           process="score-effect Monte Carlo + pace/season blends", reconcile="blend with p_live (w from walk-forward backtest)",
                                                           recombine="this sealed, hash-chained line"), label=LABEL, at_america_denver=now_den, event=args.event,
                             state=st, prediction=pred, model=dict(effects=cfg["effects"], plive=cfg["plive"],
                             p_sealed_home=cfg["p_sealed_home"], w=cfg["w"], backtest=cfg.get("backtest_ref"))))
            write_latest(args, rec)
            last_key = key; last_t = time.time()
            print(now_den, st["detail"], st["hs"], st["as_"], pred["p_win"], flush=True)
        if args.once: break
        time.sleep(60)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["backtest", "fitcfg", "live"])
    ap.add_argument("--pbp", default="/workspace/oroboro-sports/public_data/nhl/pbp")
    ap.add_argument("--data", default=os.path.join(HERE, "data"))
    ap.add_argument("--out", default=os.path.join(HERE, "backtest.json"))
    ap.add_argument("--config", default=os.path.join(HERE, "live_config.json"))
    ap.add_argument("--event", default="401892845")
    ap.add_argument("--log", default=os.path.join(HERE, "2026-12-03_401892845_COL_at_DET.jsonl"))
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    if a.mode == "backtest":
        print(json.dumps({k: v for k, v in backtest(a.pbp, a.data, a.out).items() if k != "w_path"}, indent=1))
    elif a.mode == "fitcfg":
        games = load_pbp(a.pbp)
        for g in games: g["_sc"] = state_counts(g)
        eff = fit_effects(games)
        bt = json.load(open(a.out))
        lc = json.load(open("/workspace/oroboro-sports/daily_state/live_coeffs.json"))["nhl"]
        cfg = dict(label=LABEL, effects=eff, plive=dict(sd=lc["sd"], b_shots=lc["b_shots"], b_pp=lc["b_pp"]),
                   plive_source="daily_state/live_coeffs.json (same coefficients the daily live poller uses)",
                   w=bt["w_final_walkforward"], backtest_ref=dict(file="backtest.json", overall=bt["overall"]),
                   team_rates=os.path.join(a.data, "teams_20262027.json"),
                   goalies=json.load(open(os.path.join(a.data, "goalies_20262027.json")))["data"],
                   home_goalie="Tarasov", away_goalie="Wedgewood", focus="away", focus_abbrev="COL",
                   p_sealed_home=0.340664, p_sealed_note="out/daily/2026-12-03/sealed.csv p_honest (DET home); COL = 0.659336")
        json.dump(cfg, open(a.config, "w"), indent=1); print("wrote", a.config, "effects", eff, "w", cfg["w"])
    elif a.mode == "live":
        live(a)

if __name__ == "__main__":
    main()
