"""HINDSIGHT-FIT node-graph model — hindsight-fit / speculative modeling only; in-sample accuracy is not predictive skill."""
import numpy as np, math
HLS = [45, 90, 240, 600, 1500]; SPORTS = ["nhl", "nba", "ncaam"]
FEATS = ["form", "h2h", "rest", "b2b", "hsplit"]
GLOBAL = ["w_L", "w_str", "w_form", "w_h2h", "w_rest", "w_b2b", "w_hsplit", "w_jar", "alpha_hind", "log_hl", "oN", "oT", "oC", "oR", "g_sal", "thr_commit", "thr_buffer", "m_commit", "m_buffer", "m_recycle", "k_team"]
PERSPORT = ["bias", "hfa", "logT"]
def names(): return GLOBAL + [f"{p}_{s}" for s in SPORTS for p in PERSPORT]
HONEST = dict(w_L=1.0, w_str=0.0, w_form=0.0, w_h2h=0.0, w_rest=0.0, w_b2b=0.0, w_hsplit=0.0, w_jar=0.0, alpha_hind=0.0, log_hl=math.log(240), oN=0.0, oT=0.0, oC=0.0, oR=0.0,
              g_sal=0.0, thr_commit=0.65, thr_buffer=0.325, m_commit=1.0, m_buffer=1.0, m_recycle=1.0, k_team=1.0, **{f"{p}_{s}": 0.0 for s in SPORTS for p in PERSPORT})
def oasis_w(P):
    """Oasis weights as softmax-coupled node: logits oN..oR around her defaults (.30,.25,.25,.20); dragging one renormalises the others."""
    base = np.log(np.array([.30, .25, .25, .20])); l = base + np.array([P["oN"], P["oT"], P["oC"], P["oR"]]); e = np.exp(l - l.max()); return e / e.sum()
class Arr:
    def __init__(s, df, mh_col):
        s.n = len(df); s.sport = np.array([SPORTS.index(x) for x in df.sport]); s.y = df.y.values.astype(float)
        s.lpL = np.log(df.pL.values / (1 - df.pL.values)); s.mz = np.stack([df[f"mz_{h}"].values for h in HLS], 1); s.mh = df[mh_col].values
        F = np.stack([df[f].values for f in FEATS], 1).astype(float); s.fstats = {}
        for si, sp in enumerate(SPORTS):
            m = (df.sport == sp).values; mu = F[m].mean(0); sd = F[m].std(0) + 1e-9; F[m] = (F[m] - mu) / sd; s.fstats[sp] = (mu.tolist(), sd.tolist())
        s.F = F; s.jar = df.jar.values; s.neu = df.neutral.values.astype(float)
        s.C4 = np.stack([df["N"].values, df["T"].values, df["C"].values, df["R"].values], 1)
        teams = sorted(set(zip(df.sport, df.home)) | set(zip(df.sport, df.away))); s.tix = {t: i for i, t in enumerate(teams)}; s.nt = len(teams)
        s.hi = np.array([s.tix[(a, b)] for a, b in zip(df.sport, df.home)]); s.ai = np.array([s.tix[(a, b)] for a, b in zip(df.sport, df.away)])
def interp_hl(A, log_hl):
    x = np.log(HLS); lh = min(max(log_hl, x[0]), x[-1]); j = min(np.searchsorted(x, lh), len(x) - 1); j = max(j, 1); t = (lh - x[j - 1]) / (x[j] - x[j - 1])
    return (1 - t) * A.mz[:, j - 1] + t * A.mz[:, j]
def forward(P, A, off, ret_parts=False):
    strength = (1 - P["alpha_hind"]) * interp_hl(A, P["log_hl"]) + P["alpha_hind"] * A.mh
    z = P["w_L"] * A.lpL + P["w_str"] * strength + A.F @ np.array([P[f"w_{f}"] for f in FEATS]) + P["w_jar"] * A.jar
    bias = np.array([P[f"bias_{s}"] for s in SPORTS])[A.sport]; hfa = np.array([P[f"hfa_{s}"] for s in SPORTS])[A.sport]; T = np.exp(np.array([P[f"logT_{s}"] for s in SPORTS])[A.sport])
    z = z + bias + hfa * (1 - A.neu) + P["k_team"] * (off[A.hi] - off[A.ai])
    S = A.C4 @ oasis_w(P); sal = np.clip(1 + P["g_sal"] * (S - 0.6), 0.1, 5)
    sc = 1 / (1 + np.exp(-(S - P["thr_commit"]) / 0.02)); sb = 1 / (1 + np.exp(-(S - P["thr_buffer"]) / 0.02))
    gm = sc * P["m_commit"] + (sb - sc) * P["m_buffer"] + (1 - sb) * P["m_recycle"]
    mult = sal * gm / T; lo = np.clip(mult * z, -12, 12); p = 1 / (1 + np.exp(-lo))
    if ret_parts: return p, dict(strength=strength, z=z, S=S, sal=sal, gate=gm, mult=mult)
    return p
