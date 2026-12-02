import json, math, sys, numpy as np, pandas as pd
sys.path.insert(0, "/workspace/oroboro-sports/backtest_work")
from hs_model import *
from load import load
OUT = "/workspace/oroboro-sports/out/backtests/hindsight-fit"
df = pd.read_pickle("hs_data.pkl").reset_index(drop=True); FP = json.load(open(f"{OUT}/fitted_params.json")); MET = json.load(open(f"{OUT}/metrics.json"))
A = Arr(df, "mh_all"); A2 = Arr(df, "mh_oct")
import os
_cwd = os.getcwd(); os.chdir("/workspace/oroboro-sports/backtest_work"); det = {}
for s in SPORTS:
    for g in load(s): det[(s, g["id"])] = g["detail"]
cur = np.where((df.day >= "20260901").values)[0]   # current season 2026-27 through Dec 1
teams = sorted({A.hi[k] for k in cur} | {A.ai[k] for k in cur}); tmap = {t: i for i, t in enumerate(teams)}
inv = {v: k for k, v in A.tix.items()}
tinfo = []
for t in teams:
    s, tid = inv[t]; row = df[(df.sport == s) & (df.home == tid)].tail(1)
    if len(row) == 0: row = df[(df.sport == s) & (df.away == tid)].tail(1); ab, nm = row.aa.values[0], row.an.values[0]
    else: ab, nm = row.ha.values[0], row.hn.values[0]
    tinfo.append([SPORTS.index(s), ab, nm, round(FP["team_offsets_ALL"][f"{s}:{tid}"], 4), round(FP["team_offsets_OCT"][f"{s}:{tid}"], 4)])
d0 = pd.Timestamp("2026-09-01")
G = []
for k in cur:
    r = df.iloc[k]; ot = 1 if any(x in str(det[(r.sport, r.gid)]) for x in ("OT", "SO")) else 0
    G.append([int(A.sport[k]), int((pd.Timestamp(r.day) - d0).days), tmap[A.hi[k]], tmap[A.ai[k]], int(r.neutral), int(r.y), int(r.hs), int(r.as_), ot,
              round(float(A.lpL[k]), 4), *[round(float(x), 3) for x in A.mz[k]], round(float(A.mh[k]), 3), round(float(A2.mh[k]), 3), *[round(float(x), 3) for x in A.F[k]], round(float(A.jar[k]), 4),
              *[round(float(x), 3) for x in A.C4[k]], 1 if r.day == "20261201" else 0])
cols = ["s", "day", "h", "a", "neu", "y", "hs", "as", "ot", "lpL", "mz45", "mz90", "mz240", "mz600", "mz1500", "mhA", "mhO", "form", "h2h", "rest", "b2b", "hsplit", "jar", "N", "T", "C", "R", "dec1"]
# python reference values for parity check
def presetP(Q, mh, offkey):
    AA = A if mh == "A" else A2; off = np.zeros(AA.nt)
    for (s, tid), i in AA.tix.items(): off[i] = FP[offkey].get(f"{s}:{tid}", 0) if offkey else 0
    return forward(Q, AA, off)
ref = {}
for name, Q, mh, ok in (("honest", HONEST, "A", None), ("hindsight_all", FP["fitted_ALL"], "A", "team_offsets_ALL"), ("fit_through_oct", FP["fitted_through_Oct31"], "O", "team_offsets_OCT")):
    p = presetP(Q, mh, ok); m = (df.day == "20261201").values; y = df.y.values
    ref[name] = dict(dec1_hits=int(((p[m] >= .5) == (y[m] == 1)).sum()), dec1_brier=round(float(((p[m] - y[m]) ** 2).mean()), 5))
summary = {k: {s: MET[k][s] for s in ("all_games", "dec1", "nov_dec1_heldout")} for k in ("hindsight_fit_ALL_in_sample", "hindsight_fit_through_Oct31", "honest_control_launcher")}
data = dict(label="hindsight-fit / speculative modeling only; in-sample accuracy is not predictive skill", cols=cols, games=G, teams=tinfo, sports=SPORTS, season_len=[82, 82, 31],
            presets=dict(honest=HONEST, hindsight_all=FP["fitted_ALL"], fit_through_oct=FP["fitted_through_Oct31"]), ref=ref, summary=summary, d0="2026-09-01")
s = json.dumps(data, separators=(",", ":")); open("/workspace/oroboro-sports/hindsight_work/page_data.json", "w").write(s); print(len(s), len(G), len(tinfo), ref)
