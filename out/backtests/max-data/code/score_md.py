"""Score MAX-DATA sealed predictions (verifies chain first), market benchmark, 100% zones, Dec 1 picks. SPECULATIVE MODELING ONLY."""
import json, hashlib, glob, numpy as np, pandas as pd
OUT = "/workspace/oroboro-sports/out/backtests/max-data"
def ll(p, y): p = np.clip(p, 1e-4, 1 - 1e-4); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
def met(p, y): p = np.asarray(p, float); y = np.asarray(y, float); return dict(n=int(len(y)), acc=round(float(((p > .5) == (y > .5)).mean()), 4) if len(y) else None, brier=round(float(np.mean((p - y) ** 2)), 4) if len(y) else None, logloss=round(ll(p, y), 4) if len(y) else None)
# verify chain
chain = "0" * 64; S = []
for line in open(f"{OUT}/sealed_predictions_maxdata.jsonl"):
    r = json.loads(line); body = json.dumps(r["predictions"], sort_keys=True, separators=(",", ":"))
    chain = hashlib.sha256((chain + body).encode()).hexdigest(); assert chain == r["sha256"], r["day"]; S += r["predictions"]
head = json.load(open(f"{OUT}/commit_log_maxdata.json"))["chain_head"]; assert chain == head
P = pd.DataFrame(S); A = pd.read_pickle("md_all.pkl")[["sport", "gid", "y", "hs", "as_", "ot"]]
D = P.merge(A, on=["sport", "gid"])
# market benchmark (ESPN pickcenter moneylines, vig removed) — benchmark only, never a model input
def ml2p(m): return 100 / (m + 100) if m > 0 else -m / (-m + 100)
mk = {}
for f in glob.glob("nbabox/*.json"):
    s, gid = f.split("/")[-1][:-5].split("_"); s = {"nca": "ncaam"}.get(s, s)
    for o in json.load(open(f))["odds"]:
        if o.get("hml") is not None and o.get("aml") is not None:
            try: hm, am = float(o["hml"]), float(o["aml"])
            except Exception: continue
            if abs(hm) < 100 or abs(am) < 100: continue
            ph, pa = ml2p(hm), ml2p(am); mk[(s, gid)] = ph / (ph + pa); break
D["p_market"] = [mk.get((s, g), np.nan) for s, g in zip(D.sport, D.gid)]
ho = D.day >= "20261101"; wf_pre = D.day < "20261101"; dec1 = D.day == "20261201"
MODELS = {"honest_launcher": "pL", "plain_launcher": "pPlain", "honest_elo_old": "pEloOld", "jars": "pJar", "elo_maxdata": "p_elo_md", "gbm_maxdata": None, "stack_maxdata": None}
def col(m, heldout):
    if m == "gbm_maxdata": return "p_gbm_ho" if heldout else "p_gbm_wf"
    if m == "stack_maxdata": return "p_stack_ho" if heldout else "p_stack_wf"
    return MODELS[m]
M = {}
for sl, mask, h in [("heldout_nov2026_dec1", ho, True), ("dec1_2026_heldout", dec1, True), ("walkforward_nov2024_oct2026", wf_pre, False), ("walkforward_all_nov2024_dec1_2026", D.day >= "0", False)]:
    M[sl] = {}
    for sp in ("all", "nhl", "nba", "ncaam"):
        x = D[mask & ((D.sport == sp) | (sp == "all"))]; M[sl][sp] = {m: met(x[col(m, h)], x.y) for m in MODELS}
        if h:
            xm = x[x.p_market.notna()]
            M[sl][sp]["market_moneyline_benchmark"] = met(xm.p_market, xm.y)
            M[sl][sp]["stack_on_market_covered_games"] = met(xm[col("stack_maxdata", h)], xm.y)
            M[sl][sp]["honest_on_market_covered_games"] = met(xm.pL, xm.y)
            M[sl][sp]["expected_acc_if_market_calibrated"] = round(float(np.maximum(xm.p_market, 1 - xm.p_market).mean()), 4) if len(xm) else None
            M[sl][sp]["expected_acc_if_stack_calibrated"] = round(float(np.maximum(x[col('stack_maxdata', h)], 1 - x[col('stack_maxdata', h)]).mean()), 4)
# 100% zones
Z = {}
for sp in ("nhl", "nba", "ncaam", "all"):
    Z[sp] = {}
    for m, hc, wc in [("stack_maxdata", "p_stack_ho", "p_stack_wf"), ("gbm_maxdata", "p_gbm_ho", "p_gbm_wf"), ("honest_launcher", "pL", "pL")]:
        x = D[(D.sport == sp) | (sp == "all")]
        ch = np.maximum(x[hc], 1 - x[hc]); hitH = (x[hc] > .5) == (x.y > .5)
        cw = np.maximum(x[wc], 1 - x[wc]); hitW = (x[wc] > .5) == (x.y > .5)
        rows = []
        for t in [float(v) for v in list(np.round(np.arange(.5, .99, .01), 2)) + [.99, .992, .994, .996, .998, .999]]:
            mh = ho[x.index] & (ch >= t); mw = wf_pre[x.index] & (cw >= t)
            rows.append(dict(t=float(t), ho_n=int(mh.sum()), ho_miss=int((~hitH[mh]).sum()), wf_n=int(mw.sum()), wf_miss=int((~hitW[mw]).sum())))
        def first(cond):
            for r in rows:
                if cond(r): return r
        both = first(lambda r: r["ho_miss"] == 0 and r["wf_miss"] == 0 and (r["ho_n"] + r["wf_n"]) > 0)
        hoz = first(lambda r: r["ho_miss"] == 0 and r["ho_n"] > 0)
        wfz = first(lambda r: r["wf_miss"] == 0 and r["wf_n"] > 0)
        Z[sp][m] = dict(zero_miss_both=both, zero_miss_heldout_only=hoz, zero_miss_walkforward_only=wfz,
                        rule_of_three_95pct_max_miss_rate_both=(round(3 / (both["ho_n"] + both["wf_n"]), 4) if both and (both["ho_n"] + both["wf_n"]) else None),
                        table=[r for r in rows if r["t"] in (.6, .7, .8, .85, .9, .93, .95, .97, .98, .99, .995, .996, .998, .999)])
json.dump(dict(label="MAX-DATA honest walk-forward — speculative modeling only", chain_head=head, chain_verified=True, metrics=M), open(f"{OUT}/metrics.json", "w"), indent=1)
json.dump(dict(label="'100% zones' = confidence thresholds where every pick so far was right. Zero observed misses is NOT certainty: rule-of-three gives the 95% upper bound on the true miss rate.", zones=Z), open(f"{OUT}/zones_100pct.json", "w"), indent=1)
d1 = D[dec1].copy()
d1["pick"] = np.where(d1.p_stack_ho > .5, d1.hn, d1.an); d1["winner"] = np.where(d1.y == 1, d1.hn, d1.an); d1["hit_stack"] = (d1.p_stack_ho > .5) == (d1.y == 1); d1["hit_honest"] = (d1.pL > .5) == (d1.y == 1)
d1["conf"] = np.maximum(d1.p_stack_ho, 1 - d1.p_stack_ho)
d1[["sport", "gid", "ha", "aa", "hn", "an", "hs", "as_", "pL", "p_elo_md", "p_gbm_ho", "p_stack_ho", "p_market", "pick", "conf", "winner", "hit_stack", "hit_honest"]].round(4).to_csv(f"{OUT}/dec1_2026_maxdata.csv", index=False)
D.to_pickle("md_scored.pkl")
for sl in M:
    print(sl)
    for sp in M[sl]: print(" ", sp, {m: (v["n"], v["acc"], v["brier"], v["logloss"]) if isinstance(v, dict) else v for m, v in M[sl][sp].items()})
for sp in Z:
    for m in Z[sp]: print("ZONE", sp, m, Z[sp][m]["zero_miss_both"], Z[sp][m]["zero_miss_heldout_only"], Z[sp][m]["rule_of_three_95pct_max_miss_rate_both"])
