#!/usr/bin/env python3
"""Rerun Dec 2 2026 NHL with official starting-goalie features. SPECULATIVE MODELING ONLY.
Honest launcher and frozen bookmark do not use goalie features (expected unchanged).
Max-data stack and Poisson MC simulator are rebuilt with gknown/gsv from api-web.nhle.com + api.nhle.com/stats/rest."""
import os, sys, json, math, time, glob, pickle, shutil, datetime as dt
import numpy as np, pandas as pd

ROOT = "/workspace/oroboro-sports"
WORK = os.path.join(ROOT, "dec2_score")
OUT = os.path.join(ROOT, "out/backtests/2026-12-02")
MDW = os.path.join(ROOT, "maxdata_work")
SIMC = os.path.join(ROOT, "out/backtests/sim-montecarlo/code")
DAY = "20261202"
LABEL = "SPECULATIVE MODELING ONLY. NHL Dec 2 2026 rerun with official starting-goalie features."
TZ = dt.timezone(dt.timedelta(hours=-6))
NOW = dt.datetime.now(TZ)

sys.path.insert(0, MDW)
sys.path.insert(0, SIMC)
import build_feats as bf
import elo_md
from model_md import feats as md_feats, gbm as md_gbm
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from sklearn.preprocessing import StandardScaler

# --- rebuild NHL features using updated nhlapi (do not overwrite MDW feat_nhl.pkl) ---
def load_merged(k):
    G = {}
    files = sorted(glob.glob(f"{MDW}/rawc/{k}_*.json")) + sorted(glob.glob(f"{WORK}/rawc/{k}_*.json"))
    by = {}
    for f in files:
        by[os.path.basename(f)] = f
    for fn in sorted(by):
        f = by[fn]; day = f[-13:-5]
        try: ev = json.load(open(f))
        except Exception: continue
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

bf.load = load_merged
_orig = pd.DataFrame.to_pickle
def tp(self, path, *a, **kw):
    _orig(self, f"{WORK}/feat_nhl_goalie.pkl")
pd.DataFrame.to_pickle = tp
cwd = os.getcwd(); os.chdir(MDW)
t0 = time.time()
try:
    bf.build("nhl")
finally:
    pd.DataFrame.to_pickle = _orig
    os.chdir(cwd)
print("rebuild sec", round(time.time()-t0, 1), flush=True)

feat = pd.read_pickle(f"{WORK}/feat_nhl_goalie.pkl").reset_index(drop=True)
old = pd.read_pickle(f"{WORK}/feat_nhl.pkl")
# compare pre-Dec 2 goalie features for leakage / stability
cols = [c for c in old.columns if any(x in c for x in ("gsv","gshare","gknown","gb2b","shf","sha","pp","pk"))]
pre = feat[feat.day < DAY].merge(old[old.day < DAY][["gid"]+cols], on="gid", suffixes=("_new","_old"))
changed = 0
for c in cols:
    if c+"_new" in pre and c+"_old" in pre:
        d = (pre[c+"_new"].fillna(-999) != pre[c+"_old"].fillna(-999)).sum()
        if d:
            print("CHANGED", c, int(d))
            changed += int(d)
print("pre-Dec2 goalie/shot feature cells changed:", changed, "rows", len(pre), flush=True)

d2 = feat[feat.day == DAY].copy()
gcols = ["gid","ha","aa","hs","as_","h_gknown","h_gsv","h_gsv10","h_gshare","h_gb2b","a_gknown","a_gsv","a_gsv10","a_gshare","a_gb2b"]
print("DEC2 FEATURES\n", d2[gcols].to_string(index=False), flush=True)

# --- max-data stack with new features ---
hp = json.load(open(f"{MDW}/hp_nhl.json"))
feat["p_elo_md"], feat["elo_d"] = elo_md.run(feat, **hp["elo"])
X = md_feats(feat, "nhl")
y = feat.y.values; day = feat.day.values
tr = day < DAY; te = day == DAY
mdl = md_gbm(hp["gbm_cfg"]).fit(X[tr], y[tr])
p_gbm = np.full(len(feat), np.nan); p_gbm[te] = mdl.predict_proba(X[te])[:, 1]
tr_ho = day < "20261101"
mdl_ho = md_gbm(hp["gbm_cfg"]).fit(X[tr_ho], y[tr_ho])
p_gbm_ho = np.full(len(feat), np.nan); p_gbm_ho[te] = mdl_ho.predict_proba(X[te])[:, 1]
d2 = feat[te].copy(); d2["p_gbm_wf"] = p_gbm[te]; d2["p_gbm_ho"] = p_gbm_ho[te]

prev = pd.read_csv(f"{OUT}/dec2_2026_games.csv")
prev_nhl = prev[prev.sport == "NHL"].copy()
# join honest/plain/jar from previous run (these models do not use goalies)
internal = pd.read_csv(f"{WORK}/dec2_internal.csv")
H = internal[internal.sport == "nhl"][["gid","pL","pPlain","pJar","pEloOld","pA","pO"]].copy()
H["gid"] = H.gid.astype(str); d2["gid"] = d2.gid.astype(str)
d2 = d2.merge(H, on="gid", how="left")
assert d2.pL.notna().all()

def logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1-1e-4); return np.log(p/(1-p))
def stack_Z(df, gcol):
    return np.column_stack([logit(df[c] if c != "GBM" else df[gcol]) for c in ("pL","pPlain","pJar","p_elo_md","GBM")])

md_all = pd.read_pickle(f"{MDW}/md_all.pkl")
hist = md_all[md_all.sport == "nhl"].copy()
clog = json.load(open(f"{ROOT}/out/backtests/max-data/commit_log_maxdata.json"))
C = clog.get("stack", {}).get("nhl", {}).get("stack_C", 0.1)
lr = LogisticRegression(C=C, max_iter=2000).fit(stack_Z(hist, "p_gbm_wf"), hist.y.values)
d2["p_stack"] = lr.predict_proba(stack_Z(d2, "p_gbm_wf"))[:, 1]
hist_ho = hist[hist.day < "20261101"]
lr_ho = LogisticRegression(C=C, max_iter=2000).fit(stack_Z(hist_ho, "p_gbm_wf"), hist_ho.y.values)
d2["p_stack_ho"] = lr_ho.predict_proba(stack_Z(d2, "p_gbm_ho"))[:, 1]

# --- Poisson MC (frozen alpha), train intensities on day < Dec 2 ---
from sim_nhl import p_win_exact, simulate, solve_ratio, OTRATE, LEAGUE_TOT, fit_pred
hp_sim = json.load(open(os.path.join(SIMC, "sim_hp.json")))
ALPHA = hp_sim["alpha"]
# regulation goals
reg_h = np.where(feat.ot == 1, np.minimum(feat.hs, feat.as_), feat.hs).astype(float)
reg_a = np.where(feat.ot == 1, np.minimum(feat.hs, feat.as_), feat.as_).astype(float)
Xf = X.fillna(0.0).values
lh, la = fit_pred(Xf, reg_h, reg_a, tr, te, ALPHA)
# also Oct-31 style
lh_ho, la_ho = fit_pred(Xf, reg_h, reg_a, day < "20261101", te, ALPHA)
print("lambda wf", list(zip(d2.aa, d2.ha, lh, la)), "ho", list(zip(lh_ho, la_ho)), flush=True)
S = simulate(lh, la, 10000, 11)
S_ho = simulate(lh_ho, la_ho, 10000, 12)
# bookmark-tilted preset uses the FROZEN bookmark pA already computed for these unseen games (not a refit, not using results)
pA = d2.pA.values.astype(float)
lb_h, lb_a = solve_ratio((lh+la)/2, (lh+la)/2, pA)
S_bk = simulate(lb_h, lb_a, 10000, 13)

# exact analytical p as well
p_exact = p_win_exact(lh, la)[0]
p_exact_ho = p_win_exact(lh_ho, la_ho)[0]

# --- assemble comparison ---
# previous p_maxdata from published csv (no goalie)
before = {str(r.gid): r for r in prev_nhl.itertuples()}

rows = []
for i, r in enumerate(d2.itertuples()):
    b = before[str(r.gid)]
    def pick(p, ha=r.ha, aa=r.aa):
        return ha if p > .5 else aa
    def hit(p, y=r.y):
        return bool((p > .5) == (y == 1))
    rec = dict(
        sport="NHL", gid=str(r.gid), nhl_game_id=None, matchup=f"{r.aa} @ {r.ha}",
        away=r.an, home=r.hn, aa=r.aa, ha=r.ha, hs=int(r.hs), as_=int(r.as_),
        actual=b.actual, winner=b.winner, y=int(r.y),
        # unchanged models
        p_bookmark=round(float(r.pA), 4), pick_bookmark=pick(r.pA), hit_bookmark=hit(r.pA),
        p_honest=round(float(r.pL), 4), pick_honest=pick(r.pL), hit_honest=hit(r.pL),
        # max-data before / after
        p_maxdata_before=round(float(b.p_maxdata), 4), pick_maxdata_before=b.pick_maxdata, hit_maxdata_before=bool(b.hit_maxdata),
        p_maxdata_goalie=round(float(r.p_stack), 4), pick_maxdata_goalie=pick(r.p_stack), hit_maxdata_goalie=hit(r.p_stack),
        p_maxdata_ho_goalie=round(float(r.p_stack_ho), 4),
        p_gbm_goalie=round(float(r.p_gbm_wf), 4), p_elo_md=round(float(r.p_elo_md), 4),
        # goalie features (pre-game)
        h_gknown=int(r.h_gknown), a_gknown=int(r.a_gknown),
        h_gsv=round(float(r.h_gsv), 4), a_gsv=round(float(r.a_gsv), 4),
        h_gsv10=round(float(r.h_gsv10), 4), a_gsv10=round(float(r.a_gsv10), 4),
        h_gshare=round(float(r.h_gshare), 4), a_gshare=round(float(r.a_gshare), 4),
        h_gb2b=int(r.h_gb2b), a_gb2b=int(r.a_gb2b),
        # sim
        sim_lh=round(float(lh[i]), 4), sim_la=round(float(la[i]), 4),
        sim_p_home=round(float(S["p_win"][i]), 4), sim_p_ot=round(float(S["p_ot"][i]), 4), sim_p_so=round(float(S["p_so"][i]), 4),
        sim_pick=pick(S["p_win"][i]), sim_hit=hit(S["p_win"][i]),
        sim_mode=f"{int(S['mode_a'][i])}-{int(S['mode_h'][i])} (away-home), p={S['mode_p'][i]:.3f}",
        sim_exp=f"{S['exp_a'][i]:.2f}-{S['exp_h'][i]:.2f}",
        sim_exact_p=round(float(p_exact[i]), 4),
        sim_ho_p_home=round(float(S_ho["p_win"][i]), 4), sim_ho_pick=pick(S_ho["p_win"][i]), sim_ho_hit=hit(S_ho["p_win"][i]),
        sim_bk_p_home=round(float(S_bk["p_win"][i]), 4), sim_bk_pick=pick(S_bk["p_win"][i]), sim_bk_hit=hit(S_bk["p_win"][i]),
    )
    rows.append(rec)
    print("ROW", rec["matchup"], "md", rec["p_maxdata_before"], "->", rec["p_maxdata_goalie"], rec["pick_maxdata_goalie"], rec["hit_maxdata_goalie"],
          "sim", rec["sim_p_home"], rec["sim_pick"], rec["sim_hit"], flush=True)

R = pd.DataFrame(rows)

def met(hits, n=None):
    # from list of bools or a frame
    pass

def tally(col_hit):
    h = int(R[col_hit].sum()); n = len(R); m = n-h
    return dict(n=n, hits=h, misses=m, acc=round(h/n, 4) if n else None)

def tally_p(pcol, y=R.y):
    p = R[pcol].values.astype(float); yy = y.values.astype(float)
    hit = (p > .5) == (yy == 1)
    return dict(n=int(len(yy)), hits=int(hit.sum()), misses=int((~hit).sum()),
                acc=round(float(hit.mean()), 4),
                brier=round(float(((p-yy)**2).mean()), 4),
                logloss=round(float(-(yy*np.log(np.clip(p,1e-6,1-1e-6))+(1-yy)*np.log(np.clip(1-p,1e-6,1-1e-6))).mean()), 4))

metrics = dict(
    label=LABEL,
    scored_at_America_Chicago=NOW.isoformat(),
    nhl_api=dict(
        api_web_nhle_com="HTTP 200 with a normal browser User-Agent (earlier urllib default UA got 403)",
        stats_rest="HTTP 200 https://api.nhle.com/stats/rest/en/{goalie,team}/summary 20262027 game-level, 939 goalie rows / 894 team rows through 2026-12-02",
        statsapi_web_nhl_com="TLS error, not used",
        dec3_finals=0,
        dec3_note="All 12 Dec 3 games were gameState=FUT as of this run (morning America/Chicago); not scored.",
    ),
    pre_dec2_feature_cells_changed=int(changed),
    models={
        "hindsight_v1_frozen": tally_p("p_bookmark"),
        "honest_launcher": tally_p("p_honest"),
        "max_data_stack_before_no_goalie": tally_p("p_maxdata_before"),
        "max_data_stack_with_goalie": tally_p("p_maxdata_goalie"),
        "poisson_mc_walkforward": tally_p("sim_p_home"),
        "poisson_mc_oct31": tally_p("sim_ho_p_home"),
        "poisson_mc_bookmark_tilted": tally_p("sim_bk_p_home"),
    },
    sim=dict(n_sims=10000, alpha=ALPHA, otrate=OTRATE, train="Poisson intensities fit on day < 20261202; hyperparameters frozen from sim_hp.json"),
    note="Bookmark and honest launcher do not use starting-goalie features; their Dec 2 NHL picks are unchanged. Max-data and the Poisson simulator now use official starters known at puck drop, with save% and workload from games through Dec 1 only (Dec 2 results are not in the features).",
)
print(json.dumps(metrics["models"], indent=2))
R.to_csv(f"{OUT}/dec2_2026_nhl_rerun.csv", index=False)
R.to_csv(f"{WORK}/dec2_2026_nhl_rerun.csv", index=False)
json.dump(metrics, open(f"{OUT}/nhl_rerun_metrics.json", "w"), indent=1)
print("wrote rerun csv/metrics")
