#!/usr/bin/env python3
"""Score Dec 2, 2026 (America/Chicago / ESPN date 20261202) as truly new unseen games.
Models: (1) frozen hindsight-v1 bookmark, no refit; (2) honest walk-forward launcher;
(3) max-data stacked ensemble, hyperparameters frozen, trained on day < 20261202 only.
SPECULATIVE MODELING ONLY."""
import os, sys, json, math, hashlib, csv, glob, time, datetime as dt, collections, pickle, copy, urllib.request
import numpy as np, pandas as pd
from math import erf, sqrt

ROOT = "/workspace/oroboro-sports"
OUT = os.path.join(ROOT, "out/backtests/2026-12-02")
WORK = os.path.join(ROOT, "dec2_score")
BW = os.path.join(ROOT, "backtest_work")
BM = os.path.join(ROOT, "out/bookmarks/hindsight-v1")
MDW = os.path.join(ROOT, "maxdata_work")
HSW = os.path.join(ROOT, "hindsight_work")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "code"), exist_ok=True)
TZ = dt.timezone(dt.timedelta(hours=-6))
NOW = dt.datetime.now(TZ)
DAY = "20261202"
LABEL = "SPECULATIVE MODELING ONLY. Dec 2, 2026 (America/Chicago; ESPN scoreboard date 20261202) scored as truly new, unseen games. Not betting or financial advice."

sys.path.insert(0, os.path.join(ROOT, "sim"))
sys.path.insert(0, BW)
sys.path.insert(0, os.path.join(BM, "code"))
sys.path.insert(0, MDW)

# run load() against backtest_work/raw
os.chdir(BW)
from load import load
from pipe import Data, dord
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier
from hs_model import Arr, forward, HLS, SPORTS, FEATS, names, oasis_w
import elo_md
from model_md import feats as md_feats, gbm as md_gbm

# ---------------- bookmark integrity (do not modify bookmark files) ----------------
bj = json.load(open(f"{BM}/BOOKMARK.json"))
hash_ok = {}
for p, h in bj["sha256"].items():
    if p.startswith("out/"):
        got = hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()
        hash_ok[p] = (got == h)
        if got != h:
            print("HASH MISMATCH", p, got, h, flush=True)
assert all(hash_ok.values()), "bookmark hash check failed"
FP = json.load(open(f"{BM}/fitted_params.json"))
print("bookmark hashes ok", flush=True)

# ---------------- ESPN inventory (already fetched) ----------------
inv = json.load(open(f"{WORK}/espn_inventory.json"))
dec2_finals = {k: inv[f"{k}_20261202"]["finals"] for k in SPORTS}
skipped = []
for k in SPORTS:
    skipped += [{**s, "sport": k, "slate": "20261202"} for s in inv[f"{k}_20261202"]["skipped"]]
    skipped += [{**s, "sport": k, "slate": "20261203"} for s in inv[f"{k}_20261203"]["skipped"]]
# Dec 3 games are the next day's scheduled slate, not "in progress on Dec 2"
print("inventory", {k: len(v) for k, v in dec2_finals.items()}, "skipped_on_dec2", sum(1 for s in skipped if s["slate"]=="20261202"), flush=True)

# ---------------- helpers ----------------
def ll_arr(p, y):
    p = np.clip(np.asarray(p, float), 1e-6, 1-1e-6); y = np.asarray(y, float)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())

def met(p, y):
    p = np.asarray(p, float); y = np.asarray(y, float)
    if len(y) == 0:
        return dict(n=0, hits=0, misses=0, acc=None, brier=None, logloss=None)
    hit = (p > .5) == (y > .5)
    return dict(n=int(len(y)), hits=int(hit.sum()), misses=int((~hit).sum()),
                acc=round(float(hit.mean()), 4),
                brier=round(float(((p - y) ** 2).mean()), 4),
                logloss=round(ll_arr(p, y), 4))

def logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1-1e-4)
    return np.log(p / (1 - p))

def sig(z):
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))

# pre-game N default = sport mean on the frozen training data (through Dec 1)
hs = pd.read_pickle(f"{HSW}/hs_data.pkl")
N_MEAN = hs.groupby("sport")["N"].mean().to_dict()
# frozen feature standardization from the same training table the bookmark was fit on
FSTATS = {}
for sp in SPORTS:
    x = hs[hs.sport == sp][FEATS].values.astype(float)
    FSTATS[sp] = (x.mean(0).tolist(), (x.std(0) + 1e-9).tolist())

# jar table after Dec 1 (state to use for Dec 2 predictions; not updated with Dec 2 outcomes)
def parse_jar_def(defn):
    parts = []
    for chunk in defn.split(" & "):
        chunk = chunk.strip()
        if "=" in chunk and "∈" not in chunk:
            f, v = chunk.split("=", 1)
            val = {"True": True, "False": False}.get(v, v)
            if val not in (True, False):
                try: val = int(v)
                except Exception:
                    try: val = float(v)
                    except Exception: pass
            parts.append((f, "c", val))
        else:
            # f∈[lo,hi)
            f, rest = chunk.split("∈", 1)
            rest = rest.strip()
            assert rest.startswith("[") and rest.endswith(")")
            lo, hi = rest[1:-1].split(",", 1)
            def pv(s):
                s = s.strip()
                if s in ("-inf", "-Inf"): return -math.inf
                if s in ("+inf", "inf", "+Inf"): return math.inf
                return float(s)
            parts.append((f.strip(), pv(lo), pv(hi)))
    return parts

def jar_holds(c, x):
    f, a, b = c
    v = x[f]
    return v == b if a == "c" else (a <= v < b)

JAR_TABLE = {}
with open(f"{ROOT}/out/backtests/2026-12-01/final_jars_after_Dec1.csv") as f:
    r = csv.DictReader(f)
    for row in r:
        JAR_TABLE.setdefault(row["sport"].lower(), []).append(
            dict(conds=parse_jar_def(row["definition"]), w=float(row["effect_logit"]), name=row["definition"], jid=row["jar"])
        )

def jar_adjust(sport, x):
    used = [j for j in JAR_TABLE.get(sport, []) if all(jar_holds(c, x) for c in j["conds"])]
    a = sum(j["w"] for j in used)
    a = max(-1.0, min(1.0, a))
    return a, used

# ---------------- ELO + record (walk-forward; Dec 2 uses state after earlier days) ----------------
ELO = dict(nhl=(8, 50), nba=(20, 100), ncaam=(24, 100))
def elo_and_record(sport, G):
    K, H = ELO[sport]; R = {}; last_year = {}; prob = np.zeros(len(G)); rec = {}; recp = np.zeros(len(G))
    order = sorted(range(len(G)), key=lambda k: (G[k]["day"], k)); i = 0
    while i < len(order):
        j = i
        while j < len(order) and G[order[j]]["day"] == G[order[i]]["day"]: j += 1
        upd = []
        for k in order[i:j]:
            g = G[k]
            for t in (g["home"], g["away"]):
                if t not in R: R[t] = 1500.0; last_year[t] = g["year"]
                if last_year[t] != g["year"]: R[t] = 1500 + (R[t] - 1500) * (2 / 3); last_year[t] = g["year"]
            dlt = R[g["home"]] - R[g["away"]] + (0 if g["neutral"] else H)
            p = 1 / (1 + 10 ** (-dlt / 400)); prob[k] = p
            def wp(t):
                w, l = rec.get((t, g["year"]), (0, 0)); return (w / (w + l)) if w + l else 0.5
            ph, pa = wp(g["home"]), wp(g["away"])
            recp[k] = 0.75 if ph > pa else (0.25 if ph < pa else 0.5)
            upd.append((k, p))
        for k, p in upd:
            g = G[k]; hw = g["hs"] > g["as_"]
            for t, w in ((g["home"], hw), (g["away"], not hw)):
                a, b = rec.get((t, g["year"]), (0, 0)); rec[(t, g["year"])] = (a + w, b + (not w))
            e = (1.0 if hw else 0.0) - p; R[g["home"]] += K * e; R[g["away"]] -= K * e
        i = j
    return prob, recp

def month_start(d):
    x = dt.date.fromordinal(int(d)); return dt.date(x.year, x.month, 1).toordinal()

# pre-game Oasis N/T/C/R: T,C,R match hs_prep.comps (already pre-game);
# N for Dec 2 uses sport-mean (current-game result is NOT used).
from oroboro_engine import NOVELTY
def comps_unseen(s, unseen_days, n_mean_by_sport, sport):
    from collections import defaultdict, deque
    per = defaultdict(list); C4 = np.zeros((s.n, 2, 4))
    for k in range(s.n):
        per[(s.hi[k], s.year[k])].append((k, 0)); per[(s.ai[k], s.year[k])].append((k, 1))
    for key, lst in per.items():
        lst.sort(key=lambda x: (s.d[x[0]], x[0])); wl = 0; prev = None; prevm = 0; dq = deque()
        for i, (k, side) in enumerate(lst):
            m = s.m[k] * (1 if side == 0 else -1); res = 1 if m > 0 else -1
            typ = "opener" if prev is None else ("go_ahead" if res != prev else ("extend" if abs(m) > abs(prevm) else "cut"))
            while dq and s.d[k] - dq[0] > 5: dq.popleft()
            T = (1 / (1 + abs(wl) / 3.0)) * (0.5 + 0.5 * min(i, 20) / 20)
            C = 1.0 if side == 1 else 0.5
            R = min(1.0, len(dq) / 3.0)
            if int(s.d[k]) in unseen_days:
                N = n_mean_by_sport[sport]
            else:
                N = NOVELTY[typ]
            C4[k, side] = [N, T, C, R]
            dq.append(s.d[k]); wl += res; prev = res; prevm = m
    return C4.mean(axis=1)

def fit_mask(s, msk, lam):
    import scipy.sparse as sp
    idx = np.where(msk)[0]; n = s.T; r = len(idx); rows = np.arange(r)
    if r == 0: return np.zeros(n), 0.0, 1.0
    X = sp.csr_matrix((np.concatenate([np.ones(r), -np.ones(r), 1 - s.neu[idx]]),
                       (np.concatenate([rows] * 3), np.concatenate([s.hi[idx], s.ai[idx], np.full(r, n)]))), shape=(r, n + 1))
    A = (X.T @ X).toarray(); A[np.arange(n), np.arange(n)] += lam
    beta = np.linalg.solve(A + 1e-9 * np.eye(n + 1), X.T @ s.m[idx])
    res = s.m[idx] - X @ beta
    return beta[:n], beta[n], float(np.sqrt((res ** 2).mean()))

# ---------------- HONEST LAUNCHER + bookmark features per sport ----------------
t0 = time.time()
rows = []  # one per Dec 2 game
notes = []
D2 = dord(DAY)
first = dord("20241101")

for spt in SPORTS:
    G = load(spt)
    # sanity: Dec 2 present
    g2 = [g for g in G if g["day"] == DAY]
    print(spt, "loaded", len(G), "dec2", len(g2), "ids", [g["id"] for g in g2], flush=True)
    if len(g2) != len(dec2_finals[spt]):
        notes.append(f"{spt}: load() found {len(g2)} Dec 2 finals vs inventory {len(dec2_finals[spt])}")
    W0 = pickle.load(open(f"{BW}/wf_{spt}.pkl", "rb"))
    sel = W0["sel"]
    Dt = Data(G)
    F = Dt.features()
    y = (Dt.m > 0).astype(float)
    assert not (Dt.m == 0).any()
    eP, rP = elo_and_record(spt, G)
    # stage-1 for several half-lives (bookmark mz_*) and the selected oro/plain configs
    ks2 = np.where(Dt.d == D2)[0]
    def stage1(lam, hl, oro):
        M = Dt.fit(D2, lam, hl, oro)
        return Dt.pred(M, ks2), M
    S1 = {}
    for oro, tag in ((True, "oro"), (False, "plain")):
        _, lam, hl = sel[oro]
        S1[tag] = stage1(lam, hl, oro)[0]
        print(spt, "stage1", tag, "lam", lam, "hl", hl, "ntrain would be prior days", flush=True)
    # mz at bookmark half-lives, Oasis-weighted, selected lam
    _, lam_oro, _ = sel[True]
    MZ = {}
    for h in HLS:
        MZ[h] = stage1(lam_oro, h, True)[0]
    # season hindsight ratings FROZEN at Dec 1 (exclude Dec 2) — not a refit of bookmark weights
    mh_all = np.zeros(len(ks2)); sh_all = np.ones(len(ks2))
    mh_oct = np.zeros(len(ks2)); sh_oct = np.ones(len(ks2))
    for j, k in enumerate(ks2):
        yr = Dt.year[k]
        r, hfa, sg = fit_mask(Dt, (Dt.year == yr) & (Dt.d < D2), lam_oro)
        mh_all[j] = r[Dt.hi[k]] - r[Dt.ai[k]] + hfa * (1 - Dt.neu[k]); sh_all[j] = sg if sg > 0 else 1.0
        r2, h2, sg2 = fit_mask(Dt, (Dt.year == yr) & (Dt.d <= dord("20261031")), lam_oro)
        mh_oct[j] = r2[Dt.hi[k]] - r2[Dt.ai[k]] + h2 * (1 - Dt.neu[k]); sh_oct[j] = sg2 if sg2 > 0 else 1.0
    C4 = comps_unseen(Dt, {D2}, N_MEAN, spt)
    # stage-2 logistic: same monthly protocol as seal.py; December model trained on d < 20261201
    def stage2(tag, S):
        X = np.c_[S["m"] * 0, F[:, :5]]  # placeholder shape; rebuilt below for all days
        # Need stage-1 features for training days, not just Dec 2.
        return None
    # Build stage-1 walk-forward only as needed for stage-2 training:
    # reuse stored S1 from wf pickle for days <= Dec 1, and use newly computed S1 for Dec 2.
    S1hist = {True: W0["S1"][True], False: W0["S1"][False]}
    # Map historical games in W0 to current G indices by game id
    id_hist = {g["id"]: i for i, g in enumerate(W0["G"])}
    n = Dt.n
    for oro, tag in ((True, "oro"), (False, "plain")):
        _, lam, hl = sel[oro]
        Sfull = np.full((n, 5), np.nan)
        # copy historical walk-forward predictions by id
        for i, g in enumerate(G):
            if g["day"] < DAY and g["id"] in id_hist:
                Sfull[i] = S1hist[oro][id_hist[g["id"]]]
        # Dec 2
        p = S1[tag]
        Sfull[ks2] = np.c_[p["p"], p["m"], p["tot"], np.full(len(ks2), p["sig"]), p["known"]]
        # train December stage-2 on first <= d < 20261201
        Xall = np.c_[Sfull[:, 1] / Sfull[:, 3], F[:, :5]]
        ms = month_start(D2)
        tr = np.where((Dt.d >= first) & (Dt.d < ms) & np.isfinite(Xall[:, 0]) & np.isfinite(Xall).all(1))[0]
        sc = StandardScaler().fit(Xall[tr])
        lr = LogisticRegression(C=0.5, max_iter=500).fit(sc.transform(Xall[tr]), y[tr])
        p2 = np.clip(lr.predict_proba(sc.transform(Xall[ks2]))[:, 1], .01, .99)
        if tag == "oro":
            p_launcher = p2; p_stage1 = S1["oro"]["p"]; pred_m = S1["oro"]["m"]; pred_tot = S1["oro"]["tot"]
            known = S1["oro"]["known"]; sig_s1 = S1["oro"]["sig"]
        else:
            p_plain = p2
    # jar context + extras for each Dec 2 game
    # streaks / gp / last / first day of season: walk up to but not including Dec 2
    last = {}; strk = {}; gp = collections.defaultdict(int); first_yr = {}
    order = sorted(range(len(G)), key=lambda k: (Dt.d[k], k))
    for k in order:
        if Dt.d[k] >= D2: break
        g = G[k]; h, a = g["home"], g["away"]; yr = g["year"]; first_yr.setdefault(yr, Dt.d[k])
        hw = g["hs"] > g["as_"]
        for t, w in ((h, hw), (a, not hw)):
            s0 = strk.get(t, 0); strk[t] = (max(s0, 0) + 1 if w else min(s0, 0) - 1); last[t] = Dt.d[k]; gp[(t, yr)] += 1
    for j, k in enumerate(ks2):
        g = G[k]
        pb = float(p_launcher[j]); m = float(pred_m[j]); tot = float(pred_tot[j]); sgma = float(sig_s1[j] if np.ndim(sig_s1) else sig_s1)
        known_t = bool(known[j] if np.ndim(known) else known)
        rh = min(7, Dt.d[k] - last[g["home"]]) if g["home"] in last else 7
        ra = min(7, Dt.d[k] - last[g["away"]]) if g["away"] in last else 7
        utc_hr = int(g["utc"][11:13]); hr = (utc_hr - 5) % 24
        hrb = "day" if hr < 14 else ("aft" if hr < 18 else ("eve" if hr < 20 else "night"))
        dow = dt.date.fromordinal(int(Dt.d[k])).weekday()
        xj = dict(pb=pb, msig=m / sgma, gap=abs(m) / sgma, ptot=tot, form=float(F[k, 0]), h2h=float(F[k, 1]),
                  rest_d=rh - ra, rest_h=rh, rest_a=ra, hsplit=float(F[k, 4]),
                  sday=int(Dt.d[k] - first_yr.get(g["year"], Dt.d[k])),
                  gp_h=gp[(g["home"], g["year"])], gp_a=gp[(g["away"], g["year"])],
                  strk_h=strk.get(g["home"], 0), strk_a=strk.get(g["away"], 0),
                  dow=dow, hrb=hrb, neutral=bool(g["neutral"]), favhome=bool(pb >= .5),
                  season=g["year"], known=known_t)
        adj, used = jar_adjust(spt, xj)
        p_jars = float(np.clip(sig(logit(pb) + adj), .01, .99))
        row = dict(
            sport=spt, gid=g["id"], day=g["day"], utc=g["utc"],
            home=str(g["home"]), away=str(g["away"]), ha=g["ha"], aa=g["aa"],
            hn=g["hn"], an=g["an"], neutral=int(g["neutral"]),
            y=int(g["hs"] > g["as_"]), hs=g["hs"], as_=g["as_"], detail=g.get("detail") or "Final",
            pL=float(pb), pPlain=float(p_plain[j]), p_stage1=float(p_stage1[j]),
            pEloOld=float(eP[k]), pRec=float(rP[k]),
            pred_margin=float(m), pred_total=float(tot),
            pred_home=float((tot + m) / 2), pred_away=float((tot - m) / 2),
            known_teams=known_t, jar=float(adj), pJar=p_jars, jars_used="|".join(j["name"] for j in used),
            mh_all=float(mh_all[j] / sh_all[j]), mh_oct=float(mh_oct[j] / sh_oct[j]), sig_all=float(sh_all[j]),
            form=float(F[k, 0]), h2h=float(F[k, 1]), rest=float(F[k, 2]), b2b=float(F[k, 3]), hsplit=float(F[k, 4]),
            N=float(C4[k, 0]), T=float(C4[k, 1]), C=float(C4[k, 2]), R=float(C4[k, 3]),
        )
        for h in HLS:
            row[f"mz_{h}"] = float(MZ[h]["m"][j] / MZ[h]["sig"])
            row[f"sig_{h}"] = float(MZ[h]["sig"])
        rows.append(row)
    print(spt, "honest+features done", round(time.time() - t0, 1), flush=True)

D = pd.DataFrame(rows).reset_index(drop=True)
assert len(D) == sum(len(v) for v in dec2_finals.values()), (len(D), {k: len(v) for k,v in dec2_finals.items()})

# ---------------- FROZEN BOOKMARK forward (no refit) ----------------
class ArrFrozen:
    """Like hs_model.Arr but uses frozen training mu/sd and only the new-game rows."""
    def __init__(s, df):
        s.n = len(df); s.sport = np.array([SPORTS.index(x) for x in df.sport]); s.y = df.y.values.astype(float)
        s.lpL = np.log(np.clip(df.pL.values, 1e-6, 1-1e-6) / np.clip(1 - df.pL.values, 1e-6, 1-1e-6))
        s.mz = np.stack([df[f"mz_{h}"].values for h in HLS], 1)
        s.mh = None  # set per variant
        F = np.stack([df[f].values for f in FEATS], 1).astype(float)
        s.fstats = {}
        for si, sp in enumerate(SPORTS):
            m = (df.sport == sp).values
            if not m.any(): continue
            mu, sd = FSTATS[sp]
            F[m] = (F[m] - np.array(mu)) / np.array(sd)
            s.fstats[sp] = (mu, sd)
        s.F = F; s.jar = df.jar.values; s.neu = df.neutral.values.astype(float)
        s.C4 = np.stack([df["N"].values, df["T"].values, df["C"].values, df["R"].values], 1)
        teams = list(zip(df.sport, df.home.astype(str))) + list(zip(df.sport, df.away.astype(str)))
        # unique preserving order
        seen = []; tix = {}
        for t in teams:
            if t not in tix:
                tix[t] = len(tix); seen.append(t)
        s.tix = tix; s.nt = len(tix)
        s.hi = np.array([s.tix[(a, str(b))] for a, b in zip(df.sport, df.home)])
        s.ai = np.array([s.tix[(a, str(b))] for a, b in zip(df.sport, df.away)])

def offs(A, key):
    off = np.zeros(A.nt)
    for (sp, t), i in A.tix.items():
        off[i] = FP[key].get(f"{sp}:{t}", 0.0)
    return off

A = ArrFrozen(D)
# fitted_ALL uses mh_all; fitted_through_Oct31 uses mh_oct
A.mh = D.mh_all.values
pA = forward(FP["fitted_ALL"], A, offs(A, "team_offsets_ALL"))
A.mh = D.mh_oct.values
pO = forward(FP["fitted_through_Oct31"], A, offs(A, "team_offsets_OCT"))
D["pA"] = pA; D["pO"] = pO
print("bookmark forward done", D.pA.describe().to_dict(), flush=True)

# ---------------- MAX-DATA: features + GBM + stack ----------------
# 1) write rawc for Dec 2 from saved ESPN JSON
def condense_file(src):
    out = []
    for e in json.load(open(src)).get("events", []):
        try:
            c = e["competitions"][0]; st = e["status"]["type"]
            comp = []
            for x in c["competitors"]:
                t = x["team"]
                comp.append(dict(ha=x["homeAway"], id=t["id"], ab=t.get("abbreviation"), nm=t.get("displayName"), loc=t.get("location"), conf=t.get("conferenceId"), sc=x.get("score")))
            v = c.get("venue") or {}; ad = v.get("address") or {}
            out.append(dict(id=e["id"], date=e["date"], st=st["name"], det=st.get("detail"), stype=e["season"]["type"], yr=e["season"]["year"],
                            neu=c.get("neutralSite", False), conf=c.get("conferenceCompetition", False),
                            vid=v.get("id"), vcity=ad.get("city"), vstate=ad.get("state"), vcountry=ad.get("country"), comp=comp))
        except Exception:
            pass
    return out

rawc_dir = os.path.join(WORK, "rawc")
os.makedirs(rawc_dir, exist_ok=True)
# symlink or skip historical — we'll load existing feat and only append Dec 2 via a state replay on last-season games? 
# Safer: import build() after pointing rawc at a combined view.
# Use existing feat_*.pkl (through Dec 1) + compute Dec 2 rows by re-running build on a patched glob.

# Fetch ESPN summaries for Dec 2 NBA boxes (and odds)
boxdir = os.path.join(WORK, "nbabox")
os.makedirs(boxdir, exist_ok=True)

def fetch_summary(k, gid):
    P = {"nba": "basketball/nba", "nhl": "hockey/nhl", "ncaam": "basketball/mens-college-basketball"}
    f = f"{boxdir}/{k}_{gid}.json"
    if os.path.exists(f):
        return f
    url = f"https://site.api.espn.com/apis/site/v2/sports/{P[k]}/summary?event={gid}"
    for a in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "oroboro-sports-launcher/dec2-score"})
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.load(r)
            o = {"players": {}, "odds": []}
            for t in d.get("boxscore", {}).get("players", []):
                L = []
                for st in t.get("statistics", [])[:1]:
                    nm = st.get("names", [])
                    for x in st.get("athletes", []):
                        mn = None
                        if x.get("stats") and "MIN" in nm:
                            try: mn = float(x["stats"][nm.index("MIN")])
                            except Exception: mn = 0.0
                        L.append([x["athlete"]["id"], 1 if x.get("starter") else 0, 1 if x.get("didNotPlay") else 0, x.get("reason") or "", mn])
                o["players"][t["team"]["id"]] = L
            for pc in d.get("pickcenter", []) or []:
                try:
                    o["odds"].append(dict(prov=pc.get("provider", {}).get("name"), spread=pc.get("spread"),
                                          hml=pc.get("homeTeamOdds", {}).get("moneyLine"),
                                          aml=pc.get("awayTeamOdds", {}).get("moneyLine"),
                                          fav_home=pc.get("homeTeamOdds", {}).get("favorite")))
                except Exception:
                    pass
            json.dump(o, open(f, "w"), separators=(",", ":"))
            return f
        except Exception as ex:
            time.sleep(1 + a)
    print("summary FAIL", k, gid, flush=True)
    return None

for r in D.itertuples():
    if r.sport in ("nba", "nhl", "ncaam"):
        fetch_summary(r.sport, r.gid)
print("summaries fetched", len(os.listdir(boxdir)), flush=True)

# Build Dec 2 max-data features by continuing state from existing historical games.
# Approach: run a local copy of build() that reads historical rawc from MDW and Dec 2 from WORK,
# plus historical nbabox from MDW and new boxes from WORK; write feat to WORK only.
import build_feats as bf

# Monkeypatch paths used by build_feats
bf_rawc_orig = "rawc"
# We'll chdir to a sandbox that has merged globs via symlinks — too messy.
# Instead, reconstruct Dec 2 rows: replay build.state using the already-saved feat_*.pkl is incomplete.
# Full rebuild writing to WORK: patch load() glob and nba_box and output path.

def patched_load(k):
    G = {}
    files = sorted(set(glob.glob(f"{MDW}/rawc/{k}_*.json") + glob.glob(f"{WORK}/rawc/{k}_*.json")))
    # write dec2 rawc first
    return files

for k in SPORTS:
    recs = condense_file(f"{WORK}/{k}_20261202.json")
    json.dump(recs, open(f"{WORK}/rawc/{k}_20261202.json", "w"), separators=(",", ":"))
    print("rawc dec2", k, len(recs), flush=True)

# Patch bf.load, bf.nba_box, and output
_old_load = bf.load
_old_box = bf.nba_box

def load_merged(k):
    G = {}
    files = sorted(glob.glob(f"{MDW}/rawc/{k}_*.json")) + sorted(glob.glob(f"{WORK}/rawc/{k}_*.json"))
    # if both have same day, prefer WORK (shouldn't happen except dec2 which is only in WORK)
    seen_days = {}
    # process in date order; if duplicate day, last wins
    by = {}
    for f in files:
        by[os.path.basename(f)] = f
    for fn in sorted(by):
        f = by[fn]
        day = f[-13:-5]
        try:
            ev = json.load(open(f))
        except Exception:
            continue
        for e in ev:
            if e["st"] != "STATUS_FINAL" or e["stype"] not in (2, 3): continue
            h = [c for c in e["comp"] if c["ha"] == "home"]; a = [c for c in e["comp"] if c["ha"] == "away"]
            if not h or not a: continue
            h, a = h[0], a[0]
            try: hs, as_ = int(h["sc"]), int(a["sc"])
            except Exception: continue
            if hs == as_: continue
            G[e["id"]] = dict(gid=e["id"], day=day, utc=e["date"], home=h["id"], away=a["id"], ha=h["ab"], aa=a["ab"], hn=h["nm"], an=a["nm"],
                             hconf=h["conf"], aconf=a["conf"], hs=hs, as_=as_, neutral=bool(e["neu"]), confgame=bool(e["conf"]),
                             city=e["vcity"], state=e["vstate"] or e["vcountry"], stype=e["stype"], yr=e["yr"], det=e["det"] or "")
    return sorted(G.values(), key=lambda x: (x["utc"], x["gid"]))

def nba_box_merged(gid):
    for f in (f"{WORK}/nbabox/nba_{gid}.json", f"{MDW}/nbabox/nba_{gid}.json"):
        if os.path.exists(f):
            return json.load(open(f))["players"]
    return None

bf.load = load_merged
bf.nba_box = nba_box_merged
# nhlapi paths are relative — chdir to MDW so nhlapi/ resolves, but write feat to WORK

cwd = os.getcwd()
os.chdir(MDW)
feat_dec2_parts = {}
md_notes = []
try:
    for k in SPORTS:
        t1 = time.time()
        # call internal build but capture dataframe: patch to_pickle
        saved = {}
        def _tp(path, *a, **kw):
            # ignore original path; we'll stash the frame from the local var... can't.
            pass
        # Reimplement: run bf.build but redirect pickle
        _orig_to_pickle = pd.DataFrame.to_pickle
        frames = {}
        def tp(self, path, *a, **kw):
            frames[path] = self
            self.to_pickle = _orig_to_pickle  # avoid recursion if any
            # also write to WORK
            outp = f"{WORK}/{os.path.basename(path)}"
            _orig_to_pickle(self, outp)
        pd.DataFrame.to_pickle = tp
        try:
            bf.build(k)
        finally:
            pd.DataFrame.to_pickle = _orig_to_pickle
        # load from WORK
        feat = pd.read_pickle(f"{WORK}/feat_{k}.pkl")
        n2 = int((feat.day == DAY).sum())
        print(k, "feat rebuilt", feat.shape, "dec2", n2, "sec", round(time.time()-t1,1), flush=True)
        if n2 != len(dec2_finals[k]):
            md_notes.append(f"{k}: feat Dec 2 rows {n2} vs inventory {len(dec2_finals[k])}")
        feat_dec2_parts[k] = feat
finally:
    os.chdir(cwd)

# Elo + GBM + stack per sport
hp = {k: json.load(open(f"{MDW}/hp_{k}.json")) for k in SPORTS}
# historical stack inputs from md_all (through Dec 1)
md_all = pd.read_pickle(f"{MDW}/md_all.pkl")

def stack_Z(df, gcol):
    BASES = ["pL", "pPlain", "pJar", "p_elo_md", "GBM"]
    return np.column_stack([logit(df[c] if c != "GBM" else df[gcol]) for c in BASES])

md_rows = []
market = {}
# market from summaries
def ml2p(m):
    m = float(m)
    return 100 / (m + 100) if m > 0 else -m / (-m + 100)

for k in SPORTS:
    for f in glob.glob(f"{WORK}/nbabox/{k}_*.json"):
        gid = os.path.basename(f).split("_", 1)[1][:-5]
        try:
            odds = json.load(open(f)).get("odds") or []
        except Exception:
            continue
        for o in odds:
            if o.get("hml") is not None and o.get("aml") is not None:
                try:
                    hm, am = float(o["hml"]), float(o["aml"])
                except Exception:
                    continue
                if abs(hm) < 100 or abs(am) < 100: continue
                ph, pa = ml2p(hm), ml2p(am)
                market[(k, gid)] = ph / (ph + pa)
                break

stack_meta = {}
for k in SPORTS:
    feat = feat_dec2_parts[k].reset_index(drop=True)
    best = hp[k]["elo"]
    feat["p_elo_md"], feat["elo_d"] = elo_md.run(feat, **best)
    X = md_feats(feat, k)
    y = feat.y.values
    day = feat.day.values
    prm = hp[k]["gbm_cfg"]
    # primary: train on strictly earlier days than Dec 2 (includes Dec 1)
    tr = day < DAY
    te = day == DAY
    mdl = md_gbm(prm).fit(X[tr], y[tr])
    p_gbm = np.full(len(feat), np.nan)
    p_gbm[te] = mdl.predict_proba(X[te])[:, 1]
    # also Oct-31 held-out style (same as published p_gbm_ho)
    tr_ho = day < "20261101"
    mdl_ho = md_gbm(prm).fit(X[tr_ho], y[tr_ho])
    p_gbm_ho = np.full(len(feat), np.nan)
    p_gbm_ho[te] = mdl_ho.predict_proba(X[te])[:, 1]
    feat["p_gbm_wf2"] = p_gbm
    feat["p_gbm_ho"] = p_gbm_ho
    d2 = feat[te].copy()
    # join honest/plain/jar
    H = D[D.sport == k][["gid", "pL", "pPlain", "pJar", "pEloOld"]].copy()
    d2 = d2.merge(H, on="gid", how="left")
    missing = d2[d2.pL.isna()]
    if len(missing):
        md_notes.append(f"{k}: {len(missing)} Dec 2 feat rows missing honest join: {missing.gid.tolist()}")
    # stack trained on historical md_all (day < Dec 2, which is all of md_all) using walk-forward GBM column
    hist = md_all[md_all.sport == k].copy()
    # C from published stack
    # Re-choose? No — use published C from commit_log, else 1.0 default, else retune only on <=Oct 31? 
    # Retrain stack coefficients on all hist days < 20261202 with frozen C if available.
    clog = json.load(open(f"{ROOT}/out/backtests/max-data/commit_log_maxdata.json"))
    C = clog.get("stack", {}).get(k, {}).get("stack_C", 1.0)
    # Train on hist (already day <= Dec 1)
    Ztr = stack_Z(hist, "p_gbm_wf")
    lr = LogisticRegression(C=C, max_iter=2000).fit(Ztr, hist.y.values)
    # apply to Dec 2 using new gbm (wf2)
    d2 = d2.rename(columns={"p_gbm_wf2": "p_gbm_wf"})
    Zte = stack_Z(d2, "p_gbm_wf")
    d2["p_stack"] = lr.predict_proba(Zte)[:, 1]
    # ho-style stack: train on hist day < Nov 1, apply with p_gbm_ho
    hist_ho = hist[hist.day < "20261101"]
    lr_ho = LogisticRegression(C=C, max_iter=2000).fit(stack_Z(hist_ho, "p_gbm_wf"), hist_ho.y.values)
    d2["p_stack_ho"] = lr_ho.predict_proba(stack_Z(d2, "p_gbm_ho"))[:, 1]
    d2["p_market"] = [market.get((k, gid), np.nan) for gid in d2.gid]
    stack_meta[k] = dict(stack_C=C,
                         stack_coef=dict(zip(["intercept", "pL", "pPlain", "pJar", "p_elo_md", "GBM"],
                                             [float(lr.intercept_[0])] + [float(c) for c in lr.coef_[0]])),
                         n_train_stack=int(len(hist)), n_train_gbm=int(tr.sum()),
                         n_dec2=int(te.sum()), n_boxknown=int(d2["h_boxknown"].sum()) if "h_boxknown" in d2 else None,
                         n_market=int(d2.p_market.notna().sum()))
    md_rows.append(d2[["sport", "gid", "p_elo_md", "p_gbm_wf", "p_gbm_ho", "p_stack", "p_stack_ho", "p_market"]])
    print(k, "maxdata stack done", stack_meta[k], flush=True)

MD = pd.concat(md_rows, ignore_index=True)
D = D.merge(MD, on=["sport", "gid"], how="left")
# headline max-data = stack trained on all earlier days (includes Nov + Dec 1), GBM retrained on day < Dec 2
D["p_md"] = D["p_stack"]

# ---------------- score ----------------
models = {
    "hindsight_v1_frozen": "pA",          # frozen full-history weights, causal features on Dec 2
    "hindsight_v1_oct31": "pO",           # frozen Oct-31 weights, same causal features
    "honest_launcher": "pL",
    "max_data_stack": "p_md",
    "max_data_stack_oct31_style": "p_stack_ho",
    "max_data_elo": "p_elo_md",
    "honest_plain": "pPlain",
    "elo_old": "pEloOld",
}
M = {}
for sp in ("all", "nhl", "nba", "ncaam"):
    x = D if sp == "all" else D[D.sport == sp]
    M[sp] = {n: met(x[c], x.y) for n, c in models.items()}
    xm = x[x.p_market.notna()]
    M[sp]["market_moneyline_benchmark"] = met(xm.p_market, xm.y) if len(xm) else dict(n=0)

# per-game table
games = []
for r in D.sort_values(["sport", "utc", "gid"]).itertuples():
    def pick(p):
        return r.ha if p > .5 else r.aa
    def hit(p):
        return bool((p > .5) == (r.y == 1))
    winner = r.ha if r.y == 1 else r.aa
    actual = f"{r.aa} {r.as_} - {r.ha} {r.hs}" + ("" if r.detail == "Final" else f" ({r.detail})")
    rec = dict(
        sport=r.sport.upper(), gid=r.gid, utc=r.utc, matchup=f"{r.aa} @ {r.ha}",
        away=r.an, home=r.hn, aa=r.aa, ha=r.ha, neutral=int(r.neutral),
        actual=actual, winner=winner, hs=int(r.hs), as_=int(r.as_),
        p_bookmark=round(float(r.pA), 4), pick_bookmark=pick(r.pA), conf_bookmark=round(float(max(r.pA, 1-r.pA)), 4), hit_bookmark=hit(r.pA),
        p_bookmark_oct=round(float(r.pO), 4), pick_bookmark_oct=pick(r.pO), hit_bookmark_oct=hit(r.pO),
        p_honest=round(float(r.pL), 4), pick_honest=pick(r.pL), conf_honest=round(float(max(r.pL, 1-r.pL)), 4), hit_honest=hit(r.pL),
        p_maxdata=round(float(r.p_md), 4), pick_maxdata=pick(r.p_md), conf_maxdata=round(float(max(r.p_md, 1-r.p_md)), 4), hit_maxdata=hit(r.p_md),
        p_maxdata_ho=round(float(r.p_stack_ho), 4) if pd.notna(r.p_stack_ho) else None,
        p_plain=round(float(r.pPlain), 4), p_elo=round(float(r.pEloOld), 4),
        p_elo_md=round(float(r.p_elo_md), 4) if pd.notna(r.p_elo_md) else None,
        p_market=round(float(r.p_market), 4) if pd.notna(r.p_market) else None,
        pred_score_honest=f"{r.aa} {r.pred_away:.1f} - {r.ha} {r.pred_home:.1f}",
        jars_used=r.jars_used or "",
        known_teams=bool(r.known_teams),
    )
    games.append(rec)

# write artifacts
D.round(6).to_csv(f"{WORK}/dec2_internal.csv", index=False)
cols = list(games[0].keys())
with open(f"{OUT}/dec2_2026_games.csv", "w", newline="") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(games)
json.dump(games, open(f"{OUT}/dec2_2026_games.json", "w"), indent=1)

metrics = dict(
    label=LABEL,
    scored_at_America_Chicago=NOW.isoformat(),
    espn_date="20261202",
    timezone_note="ESPN date 20261202 matches America/Chicago calendar date 2026-12-02 for this slate (latest tip 9:30 PM CT).",
    source="https://site.api.espn.com/apis/site/v2/sports/{nhl,nba,mens-college-basketball}/scoreboard?dates=20261202 (NCAAM groups=50)",
    bookmark=dict(name=bj["name"], frozen_at_America_Chicago=bj.get("frozen_at_America_Chicago"),
                  source_run=bj.get("source_run"), hashes_verified=all(hash_ok.values()), hash_ok=hash_ok,
                  note="Weights/code were not refit. Team offsets and node weights come from fitted_params.json. Season ratings mh_all use each team's 2026-27 results through Dec 1 only (Dec 2 outcomes excluded). Oasis N for Dec 2 is the sport-mean N from the frozen training table, because the original in-sample N used the game's own result (the main leak behind the near-100% in-sample fit; oasis weight on N was 0.91). T/C/R are pre-game. Feature standardization uses frozen training mu/sd."),
    n_scored=int(len(D)),
    by_sport={k: int((D.sport == k).sum()) for k in SPORTS},
    n_skipped_on_dec2_slate=int(sum(1 for s in skipped if s["slate"] == "20261202")),
    dec3_scheduled_not_scored=int(sum(1 for s in skipped if s["slate"] == "20261203")),
    skipped=[],  # none on the Dec 2 slate
    metrics=M,
    honest_method="Walk-forward adapter: Stage 1 ridge (Oasis-weighted, hyperparameters frozen from the Dec 1 backtest validation window) fit on day < 20261202; Stage 2 logistic is the December model trained on 2024-11-01..2026-11-30 only, same monthly protocol as seal.py. Dec 1 outcomes are in Stage 1 training, not in Stage 2.",
    maxdata_method="Stacked logistic over honest launcher, plain launcher, jars (applied from the frozen post-Dec 1 jar table, not updated with Dec 2 results), max-data Elo, and HistGradientBoosting. GBM and stack coefficients trained on day < 20261202 only. Hyperparameters frozen from out/backtests/max-data hp_*.json / commit_log. Headline p_maxdata = this walk-forward stack. p_maxdata_ho is the Oct-31-trained style model applied to Dec 2. NBA minutes features use ESPN boxes when the summary API returned them; otherwise NaN (HistGBM can handle that). NHL starting-goalie features: api.nhle.com returned 403 from this host, so Dec 2 goalie-known flags are 0 and save% priors are defaults unless already in the historical nhlapi tables (they are not, for this date).",
    stack_meta=stack_meta,
    notes=notes + md_notes,
    n_mean_used_for_pregame_N={k: round(float(v), 4) for k, v in N_MEAN.items()},
)
json.dump(metrics, open(f"{OUT}/metrics.json", "w"), indent=1)

# README
def rec_str(m):
    if not m or m.get("n") == 0: return "n=0"
    return f"{m['hits']}-{m['misses']} ({m['acc']:.3f})" if m['acc'] is not None else f"n={m['n']}"

def brier_str(m):
    return f"{m['brier']:.3f}" if m and m.get("brier") is not None else "n/a"

lines = []
lines.append("# Dec 2, 2026 backtest — SPECULATIVE MODELING ONLY")
lines.append("")
lines.append(f"Scored {NOW.strftime('%Y-%m-%d %H:%M:%S %Z')} (America/Chicago). Not betting or financial advice. A one-off check of three already-built models on a night of games they had not been fit to.")
lines.append("")
lines.append("## Slate")
lines.append(f"Source: ESPN scoreboard API, `dates=20261202` (US Eastern date; this slate is also Dec 2 in America/Chicago; latest tip 9:30 PM CT). Regular season + postseason finals only; preseason excluded. NCAAM is D1 (`groups=50`).")
lines.append("")
lines.append(f"**{len(D)} completed games scored:** {int((D.sport=='nhl').sum())} NHL, {int((D.sport=='nba').sum())} NBA, {int((D.sport=='ncaam').sum())} NCAAM. **0 skipped** on the Dec 2 slate (every listed game was `STATUS_FINAL` with a winner). Thursday Dec 3 scheduled games were not scored.")
lines.append("")
lines.append("## Models (no peeking at Dec 2 results while predicting)")
lines.append("1. **Frozen bookmark `hindsight-v1`** — node-graph weights and team offsets from `out/bookmarks/hindsight-v1/fitted_params.json` (SHA-256 verified; not refit). Features for Dec 2 are causal, with one important exception called out: the original in-sample N (novelty) feature used the game's own result, and the fitted Oasis weight on N is 0.91, which is why the bookmark looked nearly perfect on history. For this truly-unseen run, Dec 2 N is the sport-mean N from the frozen training table. Season ratings `mh_all` use 2026-27 results **through Dec 1 only**.")
lines.append("2. **Honest launcher** — walk-forward Oasis-weighted ridge + monthly logistic (the Dec 1 backtest adapter). Stage 1 fit on day < 2026-12-02; December Stage 2 trained on 2024-11-01 through 2026-11-30, same protocol as before.")
lines.append("3. **Max-data stacked ensemble** — logistic stack of honest, plain, jars, max-data Elo, and HistGradientBoosting. Hyperparameters frozen from the published max-data run. GBM and stack trained on day < 2026-12-02 only. Jars applied from the frozen post-Dec 1 table (not updated with Dec 2 outcomes).")
lines.append("")
lines.append("## Summary (hits-misses, accuracy, Brier)")
lines.append("")
lines.append("| slice | n | bookmark (frozen) | honest launcher | max-data stack | bookmark Oct-31 weights |")
lines.append("|---|---|---|---|---|---|")
for sp in ("all", "nhl", "nba", "ncaam"):
    a, b, c, d_ = M[sp]["hindsight_v1_frozen"], M[sp]["honest_launcher"], M[sp]["max_data_stack"], M[sp]["hindsight_v1_oct31"]
    n = a["n"]
    def cell(m):
        return f"{rec_str(m)}, Brier {brier_str(m)}"
    lines.append(f"| {sp.upper() if sp!='all' else '**All**'} | {n} | {cell(a)} | {cell(b)} | {cell(c)} | {cell(d_)} |")
lines.append("")
if M["all"]["market_moneyline_benchmark"]["n"]:
    mb = M["all"]["market_moneyline_benchmark"]
    lines.append(f"Market moneylines (ESPN pickcenter, vig-removed; benchmark only, not a model input) were available for {mb['n']} games: {rec_str(mb)}, Brier {brier_str(mb)}.")
    lines.append("")
lines.append("The bookmark is **not** expected to repeat its in-sample ~100% here. That figure was a hindsight mapping of games it had already seen, driven largely by a leaked novelty feature. This table is the out-of-sample check on last night's games.")
lines.append("")
# misses for bookmark
misses = [g for g in games if not g["hit_bookmark"]]
hits = [g for g in games if g["hit_bookmark"]]
lines.append(f"## Bookmark vs actual ({len(hits)} hits, {len(misses)} misses)")
lines.append("")
lines.append("### Misses")
if not misses:
    lines.append("None.")
else:
    lines.append("| sport | matchup | bookmark pick (p) | actual | score |")
    lines.append("|---|---|---|---|---|")
    for g in misses:
        lines.append(f"| {g['sport']} | {g['matchup']} | {g['pick_bookmark']} ({g['conf_bookmark']:.3f}) | {g['winner']} | {g['actual']} |")
lines.append("")
lines.append("### All games")
lines.append("")
lines.append("| sport | matchup | actual | winner | bookmark pick (p_home) | honest pick (p_home) | max-data pick (p_home) | bookmark | honest | max-data |")
lines.append("|---|---|---|---|---|---|---|---|---|---|")
for g in games:
    def mark(h):
        return "HIT" if h else "MISS"
    lines.append(f"| {g['sport']} | {g['matchup']} | {g['actual']} | {g['winner']} | {g['pick_bookmark']} ({g['p_bookmark']:.3f}) | {g['pick_honest']} ({g['p_honest']:.3f}) | {g['pick_maxdata']} ({g['p_maxdata']:.3f}) | {mark(g['hit_bookmark'])} | {mark(g['hit_honest'])} | {mark(g['hit_maxdata'])} |")
lines.append("")
lines.append("## Files")
lines.append("`dec2_2026_games.csv` / `dec2_2026_games.json` — per-game predictions and results. `metrics.json` — totals and method notes. `code/score_dec2.py` — this run's script.")
lines.append("")
lines.append("Known gaps: NHL starting-goalie data for Dec 2 was not available (NHL API 403 from this host); max-data NHL predictions therefore lack the usual goalie features for this night. Everything here is speculative modeling.")
open(f"{OUT}/README.md", "w").write("\n".join(lines) + "\n")

print("==== RESULTS ====")
for sp in ("all", "nhl", "nba", "ncaam"):
    print(sp, {n: (v["hits"], v["misses"], v["acc"], v["brier"]) for n, v in M[sp].items() if isinstance(v, dict) and "hits" in v})
print("bookmark misses:")
for g in misses:
    print(" ", g["sport"], g["matchup"], "picked", g["pick_bookmark"], g["conf_bookmark"], "actual", g["winner"], g["actual"])
print("wrote", OUT, "in", round(time.time()-t0, 1), "s")
