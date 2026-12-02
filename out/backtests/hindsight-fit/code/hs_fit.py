import json, math, time, numpy as np, pandas as pd
from scipy.optimize import minimize
from hs_model import *
OUT = "/workspace/oroboro-sports/out/backtests/hindsight-fit"; LABEL = "hindsight-fit / speculative modeling only; in-sample accuracy is not predictive skill"
df = pd.read_pickle("hs_data.pkl").reset_index(drop=True)
NM = names()
BOUNDS = {"alpha_hind": (0, 1), "log_hl": (math.log(45), math.log(1500)), "thr_commit": (0.4, 0.9), "thr_buffer": (0.15, 0.6), "m_commit": (0.2, 3), "m_buffer": (0.2, 3), "m_recycle": (0.2, 3),
          "g_sal": (-3, 3), "k_team": (0, 3), **{f"logT_{s}": (-1.5, 1.5) for s in SPORTS}}
def bnd(n): return BOUNDS.get(n, (-5, 5))
def metrics(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6); return dict(n=int(len(y)), acc=float(((p >= .5) == (y == 1)).mean()) if len(y) else None, brier=float(((p - y) ** 2).mean()) if len(y) else None, logloss=float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()) if len(y) else None)
def fit(train_mask, mh_col, last_day, tag, log):
    A = Arr(df, mh_col); P = dict(HONEST); off = np.zeros(A.nt); tr = np.where(train_mask)[0]
    age = (pd.to_datetime(last_day) - pd.to_datetime(df.day)).dt.days.values
    w = 0.5 ** (np.clip(age, 0, None) / 180.0); w[df.day.values == last_day] *= 10.0          # recency + availability heuristics
    ng = len(NM)
    def unpack(th):
        Q = dict(zip(NM, th[:ng])); return Q, th[ng:]
    def loss(th, wv):
        Q, o = unpack(th); p = forward(Q, A, o)
        pt = np.clip(p[tr], 1e-9, 1 - 1e-9); yt = A.y[tr]; ww = wv[tr]
        return float((ww * -(yt * np.log(pt) + (1 - yt) * np.log(1 - pt))).sum() / ww.sum() + 1e-4 * (o ** 2).sum())
    def grad(th, wv):
        Q, o = unpack(th); p, parts = forward(Q, A, o, True); g = np.zeros_like(th); base = loss(th, wv)
        for i in range(ng):
            e = 1e-5; t2 = th.copy(); t2[i] += e; g[i] = (loss(t2, wv) - base) / e
        gi = np.zeros(A.n); gi[tr] = wv[tr] * (p[tr] - A.y[tr]) / wv[tr].sum(); gl = gi * parts["mult"] * Q["k_team"]
        g[ng:] = np.bincount(A.hi, gl, A.nt) - np.bincount(A.ai, gl, A.nt) + 2e-4 * o; return g
    th = np.concatenate([[P[n] for n in NM], off]); bounds = [bnd(n) for n in NM] + [(-4, 4)] * A.nt
    def run(th, wv, it):
        r = minimize(loss, th, args=(wv,), jac=grad, method="L-BFGS-B", bounds=bounds, options=dict(maxiter=it)); return r.x
    t0 = time.time(); stages = []
    def snap(name, th, prev=None):
        """records a stage; heuristic stages are kept only if they raise in-sample hit rate (confirmation-bias acceptance rule)"""
        Q, o = unpack(th); p = forward(Q, A, o); m = metrics(p[tr], A.y[tr]); kept = True
        if prev is not None and m["acc"] <= stages[-1]["kept_train"]["acc"]: kept = False
        stages.append(dict(stage=name, train=m, kept=kept, kept_train=m if kept else stages[-1]["kept_train"])); log(f"{tag} {name}: train {m} kept={kept} ({time.time()-t0:.0f}s)")
        return th if kept else prev
    stages.append(dict(stage="anchor (honest preset)", train=metrics(forward(dict(HONEST), A, off)[tr], A.y[tr]), kept=True)); stages[-1]["kept_train"] = stages[-1]["train"]
    th = run(th, w, 300); th = snap("in-sample optimisation (all nodes)", th)
    # agreement-boost heuristic: boost features whose contribution agreed with outcomes, damp the rest
    Q, o = unpack(th); boost = {}
    for j, f in enumerate(FEATS + ["jar"]):
        v = A.F[tr, j] if f != "jar" else A.jar[tr]; key = f"w_{f}"; c = Q[key] * v; m = np.abs(v) > 1e-6
        a = float(((np.sign(c[m]) > 0) == (A.y[tr][m] == 1)).mean()) if m.sum() else 0.5; Q[key] *= (1 + 2 * (a - 0.5)); boost[f] = round(a, 4)
    prev = th.copy(); th = np.concatenate([[Q[n] for n in NM], o]); th = snap("agreement-boost heuristic", th, prev)
    wv = w.copy()
    for k in range(2):  # confirmation passes: upweight the games it currently misses, refit
        Q, o = unpack(th); p = forward(Q, A, o); miss = (p >= .5) != (A.y == 1); wv[miss] *= 2.0
        prev = th.copy(); th2 = run(th, wv, 80); th = snap(f"confirmation pass {k+1} (missed games x2)", th2, prev)
    Q, o = unpack(th); p = forward(Q, A, o)
    offs = {f"{s}:{t}": float(o[i]) for (s, t), i in A.tix.items()}
    return Q, offs, p, stages, boost, A
def main():
    logf = open(f"{OUT}/fit_log.txt", "w")
    def log(s): print(s, flush=True); logf.write(s + "\n")
    allm = np.ones(len(df), bool); octm = (df.day <= "20261031").values
    res = {}
    QA, offA, pA, stA, bA, A1 = fit(allm, "mh_all", "20261201", "ALL", log)
    QO, offO, pO, stO, bO, A2 = fit(octm, "mh_oct", "20261031", "OCT", log)
    y = df.y.values.astype(float); pH = df.pL.values
    sl = {"all_games": np.ones(len(df), bool), "dec1": (df.day == "20261201").values, "nov2026": ((df.day >= "20261101") & (df.day < "20261201")).values,
          "nov_dec1_heldout": (df.day >= "20261101").values, "train_through_oct": octm}
    M = {"label": LABEL}
    for name, (p, desc) in {"hindsight_fit_ALL_in_sample": (pA, "fit on every game incl. Dec 1 (in-sample)"), "hindsight_fit_through_Oct31": (pO, "fit on games <= Oct 31 2026; Nov + Dec 1 held out"), "honest_control_launcher": (pH, "sealed walk-forward launcher (no hindsight)")}.items():
        M[name] = dict(description=desc)
        for sname, m in sl.items():
            M[name][sname] = {"all": metrics(p[m], y[m]), **{s: metrics(p[m & (df.sport == s).values], y[m & (df.sport == s).values]) for s in SPORTS}}
    M["stages_ALL"] = stA; M["stages_OCT"] = stO; M["agreement_rates_ALL"] = bA; M["agreement_rates_OCT"] = bO
    json.dump(M, open(f"{OUT}/metrics.json", "w"), indent=1)
    def moved(Q):
        out = []
        for n in NM:
            lo, hi = bnd(n); out.append(dict(node_param=n, honest=HONEST[n], fitted=round(Q[n], 4), moved_frac_of_range=round(abs(Q[n] - HONEST[n]) / (hi - lo), 4)))
        return sorted(out, key=lambda r: -r["moved_frac_of_range"])
    json.dump(dict(label=LABEL, honest_preset=HONEST, fitted_ALL=QA, fitted_through_Oct31=QO, oasis_weights_ALL=dict(zip("NTCR", map(float, oasis_w(QA)))), oasis_weights_OCT=dict(zip("NTCR", map(float, oasis_w(QO)))),
                   half_life_days_ALL=math.exp(QA["log_hl"]), half_life_days_OCT=math.exp(QO["log_hl"]), most_moved_ALL=moved(QA), most_moved_OCT=moved(QO),
                   team_offsets_ALL=offA, team_offsets_OCT=offO), open(f"{OUT}/fitted_params.json", "w"), indent=1)
    df2 = df.assign(p_hindsight_all=pA, p_hindsight_oct=pO)
    df2.to_pickle("hs_scored.pkl")
    d1 = df2[df2.day == "20261201"]
    d1o = pd.DataFrame(dict(sport=d1.sport.str.upper(), matchup=d1.aa + " @ " + d1.ha, actual=d1.aa + " " + d1.as_.astype(str) + " - " + d1.ha + " " + d1.hs.astype(str), winner=np.where(d1.y == 1, d1.ha, d1.aa),
                            p_home_honest=d1.pL.round(4), pick_honest=np.where(d1.pL >= .5, d1.ha, d1.aa), p_home_hindsight_ALL=d1.p_hindsight_all.round(4), pick_hindsight_ALL=np.where(d1.p_hindsight_all >= .5, d1.ha, d1.aa),
                            p_home_fit_through_Oct=d1.p_hindsight_oct.round(4), pick_fit_through_Oct=np.where(d1.p_hindsight_oct >= .5, d1.ha, d1.aa)))
    for c in ("honest", "hindsight_ALL", "fit_through_Oct"): d1o[f"hit_{c}"] = np.where(d1o[f"pick_{c}"] == d1o.winner, "HIT", "MISS")
    d1o.to_csv(f"{OUT}/dec1_2026_hindsight.csv", index=False)
    log(json.dumps({k: {s: M[k][s]["all"] for s in ("all_games", "dec1", "nov_dec1_heldout")} for k in ("hindsight_fit_ALL_in_sample", "hindsight_fit_through_Oct31", "honest_control_launcher")}))
if __name__ == "__main__": main()
