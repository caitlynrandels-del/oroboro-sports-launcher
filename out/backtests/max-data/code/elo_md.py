"""Point-in-time MOV Elo (538-style), tuned on games before 2026-11-01 only. SPECULATIVE MODELING ONLY."""
import numpy as np, pandas as pd, itertools, json, sys
def run(df, K, H, REG, mov=True):
    R = {}; yr = {}; P = np.empty(len(df)); D = np.empty(len(df))
    for i, (h, a, y_, neu, m, sea) in enumerate(zip(df.home.values, df.away.values, df.yr.values, df.neutral.values, (df.hs - df.as_).values, df.yr.values)):
        for t in (h, a):
            if t not in R: R[t] = 1500.0; yr[t] = sea
            elif yr[t] != sea: R[t] = 1500 + (R[t] - 1500) * (1 - REG); yr[t] = sea
        dlt = R[h] - R[a] + (0 if neu else H); p = 1 / (1 + 10 ** (-dlt / 400)); P[i] = p; D[i] = dlt
        y = 1.0 if m > 0 else 0.0
        mult = (np.log(abs(m) + 1) * 2.2 / ((dlt if y else -dlt) * 0.001 + 2.2)) if mov else 1.0
        ch = K * mult * (y - p); R[h] += ch; R[a] -= ch
    return P, D
def ll(p, y): p = np.clip(p, 1e-4, 1 - 1e-4); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
GRID = {"nhl": dict(K=[4, 6, 8, 12], H=[20, 35, 50], REG=[.3, .5, .7]), "nba": dict(K=[10, 15, 20, 28], H=[50, 70, 90], REG=[.25, .4, .6]),
        "ncaam": dict(K=[20, 30, 40, 55], H=[60, 80, 100], REG=[.2, .35, .5])}
def tune(df):
    k = df.sport.iloc[0]; best = None
    m = (df.day < "20261101") & (df.yr >= 2018)
    for K, H, REG in itertools.product(*GRID[k].values()):
        P, _ = run(df, K, H, REG); s = ll(P[m.values], df.y.values[m.values])
        if best is None or s < best[0]: best = (s, dict(K=K, H=H, REG=REG))
    return best
