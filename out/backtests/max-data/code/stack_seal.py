"""Stack + seal (outcome-free) for MAX-DATA run. SPECULATIVE MODELING ONLY."""
import json, hashlib, numpy as np, pandas as pd, datetime as dt
from sklearn.linear_model import LogisticRegression
OUT = "/workspace/oroboro-sports/out/backtests/max-data"; import os; os.makedirs(OUT, exist_ok=True)
SEALED = "/workspace/oroboro-sports/out/backtests/2026-12-01"
def logit(p): p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
def ll(p, y): p = np.clip(p, 1e-4, 1 - 1e-4); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
def honest():
    R = {}
    for line in open(f"{SEALED}/sealed_predictions.jsonl"):
        for r in json.loads(line)["predictions"]: R[(r["sport"], r["game_id"])] = dict(pL=r["p_launcher"], pPlain=r["p_launcher_plain"], pEloOld=r["p_elo"])
    for line in open(f"{SEALED}/sealed_jar_predictions.jsonl"):
        for r in json.loads(line)["predictions"]:
            if (r["sport"], r["game_id"]) in R: R[(r["sport"], r["game_id"])]["pJar"] = r["p_jars"]
    return R
BASES = ["pL", "pPlain", "pJar", "p_elo_md", "GBM"]
def Z(df, gcol): return np.column_stack([logit(df[c] if c != "GBM" else df[gcol]) for c in BASES])
def months(df): return sorted({d[:6] for d in df.day})
def stack_sport(df, C):
    df = df.sort_values(["day", "utc"]).reset_index(drop=True); y = df.y.values
    P = np.full(len(df), np.nan)
    for m in months(df):
        te = df.day.str[:6] == m; tr = df.day < m + "01"
        if m == "202612": tr = df.day < "20261201"
        if tr.sum() < 300: P[te] = 1 / (1 + np.exp(-Z(df[te], "p_gbm_wf").mean(1))); continue
        lr = LogisticRegression(C=C, max_iter=2000).fit(Z(df[tr], "p_gbm_wf"), y[tr]); P[te] = lr.predict_proba(Z(df[te], "p_gbm_wf"))[:, 1]
    tr = df.day < "20261101"; te = ~tr
    lr = LogisticRegression(C=C, max_iter=2000).fit(Z(df[tr], "p_gbm_wf"), y[tr]); PH = np.full(len(df), np.nan); PH[te] = lr.predict_proba(Z(df[te], "p_gbm_ho"))[:, 1]
    df["p_stack_wf"] = P; df["p_stack_ho"] = PH
    return df, dict(zip(["intercept"] + BASES, [float(lr.intercept_[0])] + [float(c) for c in lr.coef_[0]]))
def main():
    H = honest(); parts = []; meta = {}
    for k in ("nhl", "nba", "ncaam"):
        b = pd.read_pickle(f"base_{k}.pkl")
        hk = b.apply(lambda r: H.get((k, r.gid)), axis=1)
        b = b[hk.notna()].copy(); hk = hk[hk.notna()]
        for c in ("pL", "pPlain", "pEloOld", "pJar"): b[c] = [h.get(c, h["pL"]) for h in hk]
        # choose C on months <= Oct 2026 only
        best = None
        for C in (0.01, 0.1, 1.0, 10.0):
            s, _ = stack_sport(b.copy(), C); m = (s.day < "20261101") & s.p_stack_wf.notna()
            v = ll(s.p_stack_wf[m].values, s.y[m].values); best = min(best or (9, 0), (v, C))
        s, coef = stack_sport(b, best[1]); meta[k] = dict(stack_C=best[1], stack_val_ll=best[0], stack_coef_heldout_fit=coef, n_games=int(len(s)), n_dropped_not_in_honest=int(len(hk) - len(s)))
        parts.append(s)
    D = pd.concat(parts).sort_values(["day", "sport", "gid"]).reset_index(drop=True)
    D["p_md_ho"] = D.p_stack_ho  # headline held-out max-data probability
    D.to_pickle("md_all.pkl")
    # ---- seal: outcome-free records, SHA-256 chain per day ----
    keep = ["sport", "gid", "day", "utc", "home", "away", "ha", "aa", "hn", "an", "neutral", "pL", "pPlain", "pEloOld", "pJar", "p_elo_md", "p_gbm_wf", "p_gbm_ho", "p_stack_wf", "p_stack_ho"]
    chain = "0" * 64; log = []
    with open(f"{OUT}/sealed_predictions_maxdata.jsonl", "w") as f:
        for day, g in D.groupby("day"):
            recs = json.loads(g[keep].round(6).to_json(orient="records"))
            body = json.dumps(recs, sort_keys=True, separators=(",", ":")); chain = hashlib.sha256((chain + body).encode()).hexdigest()
            f.write(json.dumps(dict(day=day, n=len(recs), sha256=chain, predictions=recs), separators=(",", ":")) + "\n"); log.append(dict(day=day, n=len(recs), sha256=chain))
    sealed_at = dt.datetime.now(dt.timezone(dt.timedelta(hours=-6))).isoformat()
    json.dump(dict(sealed_at_America_Chicago=sealed_at, chain_head=chain, days=len(log), games=int(len(D)), stack=meta, log=log), open(f"{OUT}/commit_log_maxdata.json", "w"), indent=1)
    print("sealed", len(D), chain, meta)
if __name__ == "__main__": main()
