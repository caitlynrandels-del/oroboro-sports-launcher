import sys, json, math, time, pickle, numpy as np
from load import load
from pipe import *
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
sport = sys.argv[1]; LAST = "20261201"
G = [g for g in load(sport) if g["day"] <= LAST]
t0 = time.time(); Dt = Data(G); print(sport, "games", Dt.n, "teams", Dt.T, "sal", time.time() - t0, flush=True)
y = (Dt.m > 0).astype(float); assert not (Dt.m == 0).any()
def ll(p, y): return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())
d_val0, d_val1 = dord("20251101"), dord("20261101")
vdays = sorted({int(x) for x in Dt.d if d_val0 <= x < d_val1}); wk = vdays[::7]
# 1) config selection (validation window excludes Nov 2026 and Dec 1)
sel = {}
for oro in (True, False):
    best = None
    for lam in (1, 3, 10, 30):
        for hl in (90, 240, 600, 1500):
            P = []; Y = []
            for D in wk:
                M = Dt.fit(D, lam, hl, oro); ks = np.where((Dt.d >= D) & (Dt.d < D + 7))[0]
                if len(ks): P.append(Dt.pred(M, ks)["p"]); Y.append(y[ks])
            L = ll(np.concatenate(P), np.concatenate(Y))
            if best is None or L < best[0]: best = (L, lam, hl)
            print(f"  oro={oro} lam={lam} hl={hl} val_ll={L:.4f}", flush=True)
    sel[oro] = best
print("selected", sel, time.time() - t0, flush=True)
# 2) daily walk-forward stage-1 predictions from 20241101
d_start = dord("20241101"); days = sorted({int(x) for x in Dt.d if x >= d_start})
S1 = {}
for oro in (True, False):
    _, lam, hl = sel[oro]; out = np.full((Dt.n, 5), np.nan)
    for D in days:
        M = Dt.fit(D, lam, hl, oro); ks = np.where(Dt.d == D)[0]; p = Dt.pred(M, ks)
        out[ks] = np.c_[p["p"], p["m"], p["tot"], np.full(len(ks), p["sig"]), p["known"]]
    S1[oro] = out
# single-season ablation (current season only, plain weights) for test window only
_, lam, hl = sel[False]; ss = np.full((Dt.n, 5), np.nan)
for D in [x for x in days if x >= dord("20261101")]:
    M = Dt.fit(D, lam, 0, False, minyear=2027); ks = np.where(Dt.d == D)[0]; p = Dt.pred(M, ks)
    ss[ks] = np.c_[p["p"], p["m"], p["tot"], np.full(len(ks), p["sig"]), p["known"]]
print("walk-forward done", time.time() - t0, flush=True)
F = Dt.features()
pickle.dump(dict(sel=sel, S1=S1, ss=ss, F=F, y=y, d=Dt.d, G=G, gates=Dt.gates, sal=Dt.sal), open(f"wf_{sport}.pkl", "wb"))
print("saved", time.time() - t0)
