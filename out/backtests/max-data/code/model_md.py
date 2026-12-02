"""MAX-DATA honest walk-forward models: Elo(md), GBM (HistGradientBoosting), stacked ensemble over sealed launcher/plain/jars + Elo + GBM.
Hyperparameters chosen with data through 2026-10-31 only. SPECULATIVE MODELING ONLY."""
import numpy as np, pandas as pd, json, sys, itertools, time, warnings
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
import elo_md
warnings.filterwarnings("ignore")
def ll(p, y): p = np.clip(p, 1e-4, 1 - 1e-4); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
def logit(p): p = np.clip(p, 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
def feats(df, k):
    X = pd.DataFrame(index=df.index)
    X["elo_d"] = df.elo_d; X["elo_p"] = df.p_elo_md
    for c in ["wpct", "mpg", "l10", "ewm", "rest", "g4", "g7", "travel", "tz", "roadtrip", "gp", "pf", "pa"]:
        X[f"d_{c}"] = df[f"h_{c}"] - df[f"a_{c}"]
    for c in ["b2b", "rest", "travel", "tz", "g4", "roadtrip"]:
        X[f"h_{c}"] = df[f"h_{c}"]; X[f"a_{c}"] = df[f"a_{c}"]
    X["hw_aw"] = df.h_homewp - df.a_roadwp; X["a_homedist"] = df.a_homedist; X["h_homedist"] = df.h_homedist
    X["alt"] = df.alt; X["neutral"] = df.neutral; X["confgame"] = df.confgame; X["playoff"] = df.playoff; X["mingp"] = np.minimum(df.h_gp, df.a_gp)
    if k == "nhl":
        for c in ["gsv", "gsv10", "gshare", "shf", "sha", "pp", "pk"]: X[f"d_{c}"] = df[f"h_{c}"] - df[f"a_{c}"]
        for c in ["gsv", "gshare", "gb2b", "gknown"]: X[f"h_{c}"] = df[f"h_{c}"]; X[f"a_{c}"] = df[f"a_{c}"]
        X["shotshare_d"] = (df.h_shf / (df.h_shf + df.h_sha)) - (df.a_shf / (df.a_shf + df.a_sha))
    if k == "nba":
        for c in ["missmin", "missn", "misstop", "rotmin"]: X[f"h_{c}"] = df[f"h_{c}"]; X[f"a_{c}"] = df[f"a_{c}"]; X[f"d_{c}"] = df[f"h_{c}"] - df[f"a_{c}"]
    if k == "ncaam":
        X["sameconf"] = (df.hconf_ == df.aconf_).astype(int) if "hconf_" in df else df.confgame
    return X
GBM_GRID = [dict(learning_rate=lr, max_leaf_nodes=ml, min_samples_leaf=ms, l2_regularization=l2, max_iter=it)
            for lr, ml, ms, l2, it in [(.05, 15, 100, 1.0, 300), (.05, 31, 200, 1.0, 300), (.03, 15, 200, 0.0, 500), (.08, 7, 100, 1.0, 250), (.03, 31, 400, 3.0, 600), (.05, 7, 300, 0.0, 400)]]
def gbm(params): return HistGradientBoostingClassifier(random_state=0, **params)
def months(start, end):
    out = []; y, m = int(start[:4]), int(start[4:6])
    while f"{y}{m:02d}01" <= end:
        out.append(f"{y}{m:02d}01"); m += 1
        if m == 13: y += 1; m = 1
    return out
def main(k):
    t0 = time.time(); df = pd.read_pickle(f"feat_{k}.pkl").reset_index(drop=True)
    # Elo tuned on <=Oct 31 2026
    best = elo_md.tune(df); print(k, "elo", best, flush=True)
    df["p_elo_md"], df["elo_d"] = elo_md.run(df, **best[1])
    X = feats(df, k); y = df.y.values; day = df.day.values
    tr_from = "20151001"
    # --- GBM hyper-params chosen on validation Nov 2025..Oct 2026 (all <= Oct 31 2026) ---
    val_cuts = [("20251101", "20260101"), ("20260101", "20260301"), ("20260301", "20261101")]
    res = []
    for gi, prm in enumerate(GBM_GRID):
        P = np.full(len(df), np.nan)
        for a, b in val_cuts:
            tr = (day < a); te = (day >= a) & (day < b)
            mdl = gbm(prm).fit(X[tr], y[tr]); P[te] = mdl.predict_proba(X[te])[:, 1]
        m = ~np.isnan(P); res.append((ll(P[m], y[m]), gi)); print(k, "gbm cfg", gi, round(res[-1][0], 4), round(time.time() - t0), flush=True)
    bgi = min(res)[1]; prm = GBM_GRID[bgi]
    # --- full walk-forward Nov 2024 -> Dec 1 2026, monthly retrain on strictly earlier days ---
    PW = np.full(len(df), np.nan)
    for ms in months("20241101", "20261201"):
        nxt = months(ms, "20991231")[1]
        te = (day >= ms) & (day < nxt)
        if not te.any(): continue
        tr = day < ms; mdl = gbm(prm).fit(X[tr], y[tr]); PW[te] = mdl.predict_proba(X[te])[:, 1]
    # --- held-out: one model trained through Oct 31 2026, applied to Nov 2026 + Dec 1 ---
    tr = day < "20261101"; mdl = gbm(prm).fit(X[tr], y[tr]); te = day >= "20261101"
    PH = np.full(len(df), np.nan); PH[te] = mdl.predict_proba(X[te])[:, 1]
    # permutation-free importance proxy: gain via single-feature drop is costly; record feature list only
    df["p_gbm_wf"] = PW; df["p_gbm_ho"] = PH
    out = df[["sport", "gid", "day", "utc", "home", "away", "ha", "aa", "hn", "an", "hs", "as_", "y", "neutral", "ot", "p_elo_md", "elo_d"] + [c for c in df.columns if c.startswith(("h_miss", "a_miss", "h_gsv", "a_gsv", "h_travel", "a_travel", "h_b2b", "a_b2b", "alt"))] + ["p_gbm_wf", "p_gbm_ho"]]
    out = out[out.day >= "20241101"].copy()
    Xs = X[df.day >= "20241101"].copy(); Xs.columns = ["x_" + c for c in Xs.columns]
    out = pd.concat([out, Xs], axis=1)
    out.to_pickle(f"base_{k}.pkl")
    json.dump(dict(elo=best[1], elo_val_ll=best[0], gbm_cfg=prm, gbm_val=[(r, GBM_GRID[g]) for r, g in sorted(res)], n_train_games_total=int(len(df)), seasons=sorted(map(int, df.yr.unique())), features=list(X.columns)), open(f"hp_{k}.json", "w"), indent=1)
    print(k, "done", round(time.time() - t0), flush=True)
if __name__ == "__main__": main(sys.argv[1])
