"""Prep per-game node inputs for the HINDSIGHT-FIT variant (separate from honest runs; reads their outputs read-only)."""
import sys, json, pickle, math, numpy as np, pandas as pd, scipy.sparse as sp
sys.path.insert(0, "/workspace/oroboro-sports/backtest_work")
from pipe import Data, dord
from collections import defaultdict, deque
from oroboro_engine import NOVELTY
BW = "/workspace/oroboro-sports/backtest_work"; OUT = "/workspace/oroboro-sports/out/backtests/2026-12-01"
HLS = [45, 90, 240, 600, 1500]
def comps(s):
    per = defaultdict(list); C4 = np.zeros((s.n, 2, 4))
    for k in range(s.n): per[(s.hi[k], s.year[k])].append((k, 0)); per[(s.ai[k], s.year[k])].append((k, 1))
    for key, lst in per.items():
        lst.sort(key=lambda x: (s.d[x[0]], x[0])); wl = 0; prev = None; prevm = 0; dq = deque()
        for i, (k, side) in enumerate(lst):
            m = s.m[k] * (1 if side == 0 else -1); res = 1 if m > 0 else -1
            typ = "opener" if prev is None else ("go_ahead" if res != prev else ("extend" if abs(m) > abs(prevm) else "cut"))
            while dq and s.d[k] - dq[0] > 5: dq.popleft()
            C4[k, side] = [NOVELTY[typ], (1 / (1 + abs(wl) / 3.0)) * (0.5 + 0.5 * min(i, 20) / 20), 1.0 if side == 1 else 0.5, min(1.0, len(dq) / 3.0)]
            dq.append(s.d[k]); wl += res; prev = res; prevm = m
    return C4.mean(axis=1)
def fit_mask(s, msk, lam):
    idx = np.where(msk)[0]; n = s.T; r = len(idx); rows = np.arange(r)
    if r == 0: return np.zeros(n), 0.0, 1.0
    X = sp.csr_matrix((np.concatenate([np.ones(r), -np.ones(r), 1 - s.neu[idx]]), (np.concatenate([rows] * 3), np.concatenate([s.hi[idx], s.ai[idx], np.full(r, n)]))), shape=(r, n + 1))
    A = (X.T @ X).toarray(); A[np.arange(n), np.arange(n)] += lam; beta = np.linalg.solve(A + 1e-9 * np.eye(n + 1), X.T @ s.m[idx])
    res = s.m[idx] - X @ beta; return beta[:n], beta[n], float(np.sqrt((res ** 2).mean()))
base = {}
for line in open(f"{OUT}/sealed_predictions.jsonl"):
    for p in json.loads(line)["predictions"]: base[(p["sport"], p["game_id"])] = p
jar = {}
for line in open(f"{OUT}/sealed_jar_predictions.jsonl"):
    for p in json.loads(line)["predictions"]: jar[(p["sport"], p["game_id"])] = p["adj_logit"]
rows = []
for spt in ("nhl", "nba", "ncaam"):
    W = pickle.load(open(f"{BW}/wf_{spt}.pkl", "rb")); G = W["G"]; Dt = Data(G); F = W["F"]; _, lam, hlsel = W["sel"][True]
    C4 = comps(Dt); first = dord("20241101"); days = sorted({int(x) for x in Dt.d if x >= first})
    MW = {h: np.full((Dt.n, 2), np.nan) for h in HLS}
    for h in HLS:
        for D in days:
            M = Dt.fit(D, lam, h, True); ks = np.where(Dt.d == D)[0]; p = Dt.pred(M, ks); MW[h][ks, 0] = p["m"]; MW[h][ks, 1] = p["sig"]
    # hindsight per-season ratings (knows the whole season's results) — all data, and data through Oct 31 2026 only
    mh_all = np.zeros(Dt.n); mh_oct = np.zeros(Dt.n); sh_all = np.ones(Dt.n); sh_oct = np.ones(Dt.n)
    for yr in sorted(set(Dt.year)):
        ks = Dt.year == yr
        r, h, sg = fit_mask(Dt, ks, lam); mh_all[ks] = r[Dt.hi[ks]] - r[Dt.ai[ks]] + h * (1 - Dt.neu[ks]); sh_all[ks] = sg
        r2, h2, sg2 = fit_mask(Dt, ks & (Dt.d <= dord("20261031")), lam); mh_oct[ks] = r2[Dt.hi[ks]] - r2[Dt.ai[ks]] + h2 * (1 - Dt.neu[ks]); sh_oct[ks] = sg2 if sg2 > 0 else 1.0
    for k in np.where(Dt.d >= first)[0]:
        g = G[k]; b = base[(spt, g["id"])]
        row = dict(sport=spt, gid=g["id"], day=g["day"], home=str(g["home"]), away=str(g["away"]), ha=g["ha"], aa=g["aa"], hn=g["hn"], an=g["an"], neutral=int(g["neutral"]), y=int(g["hs"] > g["as_"]), hs=g["hs"], as_=g["as_"],
                   pL=b["p_launcher"], ptot=b["pred_total"], jar=jar[(spt, g["id"])], mh_all=mh_all[k] / sh_all[k], mh_oct=mh_oct[k] / sh_oct[k], sig_all=sh_all[k],
                   form=F[k, 0], h2h=F[k, 1], rest=F[k, 2], b2b=F[k, 3], hsplit=F[k, 4], N=C4[k, 0], T=C4[k, 1], C=C4[k, 2], R=C4[k, 3])
        for h in HLS: row[f"mz_{h}"] = MW[h][k, 0] / MW[h][k, 1]; row[f"sig_{h}"] = MW[h][k, 1]
        rows.append(row)
    print(spt, "done", flush=True)
df = pd.DataFrame(rows); df.to_pickle("hs_data.pkl"); print(df.shape); print(df.describe().T[["mean", "std"]])
