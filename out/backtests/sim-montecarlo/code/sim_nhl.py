"""NHL Monte Carlo game simulator — SPECULATIVE MODELING ONLY.
NOTE: the earlier 'NHL 27-style' engine (sim/oroboro_engine.py) is a replay/diffusion engine for games that already happened (no predictive game sim exists in it).
This is a new predictive simulator that reuses its Oasis salience definitions for goal moments. Inputs (all point-in-time): max-data features (Elo(md) rating gap, season/L10/EWM goal margins,
starting-goalie save% (known at puck drop), shots for/against, PP%/PK%, rest, back-to-back, travel, time zones, altitude, home ice).
Goal intensities come from a Poisson regression of REGULATION goals (OT/SO games treated as tied after 60), retrained monthly on strictly earlier games."""
import sys, json, numpy as np, pandas as pd, warnings
sys.path.insert(0, "/workspace/oroboro-sports/maxdata_work"); warnings.filterwarnings("ignore")
import os; os.chdir("/workspace/oroboro-sports/maxdata_work")
import elo_md, model_md
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_poisson_deviance
OTRATE = 0.8   # total OT goal intensity for a league-average pairing (assumption: ~55% of OT games end in OT, rest SO)
LEAGUE_TOT = 6.0
def prep():
    df = pd.read_pickle("feat_nhl.pkl").reset_index(drop=True); hp = json.load(open("hp_nhl.json"))
    df["p_elo_md"], df["elo_d"] = elo_md.run(df, **hp["elo"]); X = model_md.feats(df, "nhl")
    reg_h = np.where(df.ot == 1, np.minimum(df.hs, df.as_), df.hs); reg_a = np.where(df.ot == 1, np.minimum(df.hs, df.as_), df.as_)
    return df, X.fillna(0.0), reg_h.astype(float), reg_a.astype(float)
def fit_pred(X, rh, ra, tr, te, alpha):
    sc = StandardScaler().fit(X[tr]); Xt = sc.transform(X[tr]); Xe = sc.transform(X[te]); out = []
    for t in (rh, ra):
        m = PoissonRegressor(alpha=alpha, max_iter=500).fit(Xt, t[tr]); out.append(m.predict(Xe))
    return out
def pmf_grid(lam, K=16):
    from scipy.stats import poisson
    k = np.arange(K); return poisson.pmf(k[None, :], lam[:, None])
def p_win_exact(lh, la):
    ph, pa = pmf_grid(lh), pmf_grid(la); K = ph.shape[1]
    joint = ph[:, :, None] * pa[:, None, :]; idx = np.arange(K)
    win = (joint * (idx[:, None] > idx[None, :])).sum((1, 2)); tie = (joint * (idx[:, None] == idx[None, :])).sum((1, 2))
    lam_ot = OTRATE * (lh + la) / LEAGUE_TOT; pg = 1 - np.exp(-lam_ot); h_ot = pg * lh / (lh + la) + (1 - pg) * 0.5
    return win + tie * h_ot, tie, pg
def solve_ratio(lh, la, target, iters=40):
    """bookmark preset: keep total goal intensity, tilt home/away split until sim win prob = bookmark probability (bisection on log ratio)"""
    tot = lh + la; lo = np.full(len(lh), -3.0); hi = np.full(len(lh), 3.0)
    for _ in range(iters):
        mid = (lo + hi) / 2; r = np.exp(mid); a, b = tot * r / (1 + r), tot / (1 + r); p = p_win_exact(a, b)[0]
        up = p < target; lo = np.where(up, mid, lo); hi = np.where(up, hi, mid)
    r = np.exp((lo + hi) / 2); return tot * r / (1 + r), tot / (1 + r)
def simulate(lh, la, n=10000, seed=1, with_times=False):
    """returns dict of arrays per game: p_home_win, p_ot, p_so, mode score, score pmf summary"""
    rng = np.random.default_rng(seed); G = len(lh); res = dict(p_win=np.zeros(G), p_ot=np.zeros(G), p_so=np.zeros(G), mode_h=np.zeros(G, int), mode_a=np.zeros(G, int), mode_p=np.zeros(G), exp_h=np.zeros(G), exp_a=np.zeros(G), dist=[])
    for g in range(G):
        h = rng.poisson(lh[g], n); a = rng.poisson(la[g], n); tie = h == a
        lam_ot = OTRATE * (lh[g] + la[g]) / LEAGUE_TOT; hot = rng.poisson(lh[g] / (lh[g] + la[g]) * lam_ot, n); aot = rng.poisson(la[g] / (lh[g] + la[g]) * lam_ot, n)
        otdec = tie & (hot != aot); sod = tie & (hot == aot)
        hw = np.where(tie, np.where(otdec, hot > aot, rng.random(n) < 0.5), h > a)
        fh = h + (tie & hw); fa = a + (tie & ~hw)
        key = np.minimum(fh, 15) * 16 + np.minimum(fa, 15); cnt = np.bincount(key, minlength=256); k = int(cnt.argmax())
        res["p_win"][g] = hw.mean(); res["p_ot"][g] = otdec.mean(); res["p_so"][g] = sod.mean(); res["mode_h"][g], res["mode_a"][g], res["mode_p"][g] = k // 16, k % 16, cnt[k] / n
        res["exp_h"][g] = fh.mean(); res["exp_a"][g] = fa.mean()
        top = np.argsort(-cnt)[:5]; res["dist"].append([[int(t // 16), int(t % 16), round(float(cnt[t] / n), 4)] for t in top])
    return res
