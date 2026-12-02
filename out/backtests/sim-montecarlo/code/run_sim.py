import sys, json, numpy as np, pandas as pd, time
from sim_nhl import *
t0 = time.time(); df, X, rh, ra = prep(); day = df.day.values
# alpha chosen on validation windows <= Oct 31 2026 only
cuts = [("20251101", "20260101"), ("20260101", "20260301"), ("20260301", "20261101")]; val = {}
for alpha in (1e-4, 1e-3, 1e-2, 1e-1, 1.0):
    dev = []
    for a, b in cuts:
        tr = day < a; te = (day >= a) & (day < b); ph, pa = fit_pred(X.values, rh, ra, tr, te, alpha)
        dev.append(mean_poisson_deviance(rh[te], np.maximum(ph, 1e-3)) + mean_poisson_deviance(ra[te], np.maximum(pa, 1e-3)))
    val[alpha] = float(np.mean(dev)); print("alpha", alpha, val[alpha], flush=True)
ALPHA = min(val, key=val.get)
months = lambda: model_md.months("20241101", "20261201")
LH = np.full(len(df), np.nan); LA = LH.copy()
for ms in months():
    nxt = model_md.months(ms, "20991231")[1]; te = (day >= ms) & (day < nxt)
    if te.any(): LH[te], LA[te] = fit_pred(X.values, rh, ra, day < ms, te, ALPHA)
LHo = np.full(len(df), np.nan); LAo = LHo.copy(); te = day >= "20261101"; LHo[te], LAo[te] = fit_pred(X.values, rh, ra, day < "20261101", te, ALPHA)
df["lh_wf"], df["la_wf"], df["lh_ho"], df["la_ho"] = LH, LA, LHo, LAo
D = df[df.day >= "20241101"].copy()
# join baselines
B = pd.read_pickle("md_scored.pkl"); B = B[B.sport == "nhl"][["gid", "pL", "p_stack_wf", "p_stack_ho"]]
H = pd.read_pickle("../hindsight_work/hs_scored.pkl"); H = H[H.sport == "nhl"][["gid", "p_hindsight_all", "p_hindsight_oct"]]; H["gid"] = H.gid.astype(str)
D["gid"] = D.gid.astype(str); B["gid"] = B.gid.astype(str); D = D.merge(B, on="gid", how="left").merge(H, on="gid", how="left")
D["p_md"] = np.where(D.day >= "20261101", D.p_stack_ho, D.p_stack_wf)
print("sim wf...", flush=True)
S = simulate(D.lh_wf.values, D.la_wf.values, 10000, 1)
for k in ("p_win", "p_ot", "p_so", "mode_h", "mode_a", "mode_p", "exp_h", "exp_a"): D["wf_" + k] = S[k]
D["wf_dist"] = [json.dumps(d) for d in S["dist"]]
m = D.day >= "20261101"; print("sim ho...", flush=True)
S2 = simulate(D.lh_ho.values[m], D.la_ho.values[m], 10000, 2)
for k in ("p_win", "p_ot", "p_so", "mode_h", "mode_a", "mode_p", "exp_h", "exp_a"): D.loc[m, "ho_" + k] = S2[k]
D.loc[m, "ho_dist"] = [json.dumps(d) for d in S2["dist"]]
# bookmark preset (in-sample): tilt split to bookmark probability, then simulate
okb = D.p_hindsight_all.notna().values; lb_h, lb_a = solve_ratio((D.lh_wf + D.la_wf).values[okb] / 2 * 1.0 + 0, (D.lh_wf + D.la_wf).values[okb] / 2, D.p_hindsight_all.values[okb])
S3 = simulate(lb_h, lb_a, 10000, 3); idx = np.where(okb)[0]
for k in ("p_win", "p_ot", "p_so", "mode_h", "mode_a", "mode_p"): D.loc[D.index[idx], "bk_" + k] = S3[k]
D["bk_lh"] = np.nan; D.loc[D.index[idx], "bk_lh"] = lb_h; D["bk_la"] = np.nan; D.loc[D.index[idx], "bk_la"] = lb_a
m2 = (D.day >= "20261101").values & D.p_hindsight_oct.notna().values; lo_h, lo_a = solve_ratio(((D.lh_ho + D.la_ho).values[m2]) / 2, ((D.lh_ho + D.la_ho).values[m2]) / 2, D.p_hindsight_oct.values[m2])
S4 = simulate(lo_h, lo_a, 10000, 4); idx2 = np.where(m2)[0]
for k in ("p_win", "p_ot", "p_so", "mode_h", "mode_a"): D.loc[D.index[idx2], "bo_" + k] = S4[k]
D.to_pickle("sim_nhl_results.pkl"); json.dump(dict(alpha=ALPHA, alpha_val_deviance=val, n_sims=10000, otrate=OTRATE), open("sim_hp.json", "w"))
print("done", time.time() - t0)
