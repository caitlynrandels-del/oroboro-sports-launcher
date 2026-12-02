"""Run FROZEN hindsight-v1 (bookmark files only, no refit) through the standard tests. Speculative modeling only."""
import sys, json, hashlib, random, numpy as np, pandas as pd
sys.path.insert(0, "/workspace/oroboro-sports/out/bookmarks/hindsight-v1/code")
from hs_model import *
BM = "/workspace/oroboro-sports/out/bookmarks/hindsight-v1"; OUT = "/workspace/oroboro-sports/out/backtests/bookmark-hindsight-v1"
# integrity: verify hashes
bj = json.load(open(f"{BM}/BOOKMARK.json"))
for p, h in bj["sha256"].items():
    if p.startswith("out/"): assert hashlib.sha256(open("/workspace/oroboro-sports/" + p, "rb").read()).hexdigest() == h, p
FP = json.load(open(f"{BM}/fitted_params.json"))
df = pd.read_pickle("hs_data.pkl").reset_index(drop=True); y = df.y.values.astype(float)
def pv(Q, mh, offk):
    A = Arr(df, mh); off = np.zeros(A.nt)
    for (s, t), i in A.tix.items(): off[i] = FP[offk].get(f"{s}:{t}", 0.0)
    return forward(Q, A, off), A
pA, AA = pv(FP["fitted_ALL"], "mh_all", "team_offsets_ALL"); pO, AO = pv(FP["fitted_through_Oct31"], "mh_oct", "team_offsets_OCT")
sc = pd.read_pickle("hs_scored.pkl"); assert np.abs(sc.p_hindsight_all.values - pA).max() < 1e-9 and np.abs(sc.p_hindsight_oct.values - pO).max() < 1e-9   # frozen == original
MD = pd.read_pickle("../maxdata_work/md_scored.pkl")[["sport", "gid", "p_stack_wf", "p_stack_ho", "p_elo_md"]]
df = df.merge(MD, on=["sport", "gid"], how="left"); df["pA"] = pA; df["pO"] = pO
df["p_md"] = np.where(df.day >= "20261101", df.p_stack_ho, df.p_stack_wf)
def met(p, yy):
    p = np.asarray(p, float); yy = np.asarray(yy, float); k = ~np.isnan(p); p = np.clip(p[k], 1e-6, 1 - 1e-6); yy = yy[k]
    if len(yy) == 0: return dict(n=0)
    return dict(n=int(len(yy)), acc=round(float(((p > .5) == (yy > .5)).mean()), 4), brier=round(float(((p - yy) ** 2).mean()), 4), logloss=round(float(-(yy * np.log(p) + (1 - yy) * np.log(1 - p)).mean()), 4))
D = df
MODELS = {"frozen_full_history (saw ALL games)": "pA", "frozen_fit_through_Oct31": "pO", "honest_launcher": "pL", "max_data_combined": "p_md", "elo_maxdata": "p_elo_md"}
slices = {"dec1_2026": D.day == "20261201", "heldout_nov2026_dec1": D.day >= "20261101", "walkforward_nov2024_oct2026": D.day < "20261101", "all_nov2024_dec1_2026": D.day >= "0"}
M = {}
for sl, m in slices.items():
    M[sl] = {}
    for sp in ("all", "nhl", "nba", "ncaam"):
        x = D[m & ((D.sport == sp) | (sp == "all"))]; M[sl][sp] = {n: met(x[c], x.y) for n, c in MODELS.items()}
        M[sl][sp]["oracle_always_pick_winner"] = dict(n=int(len(x)), acc=1.0, brier=0.0, note="trivial ceiling: knowing the result")
# 100% zones
Z = {}
ths = [float(t) for t in list(np.round(np.arange(.5, .99, .01), 2)) + [.99, .992, .994, .996, .998, .999]]
for nm, c, unseen in (("frozen_full_history", "pA", D.day >= "99999999"), ("frozen_fit_through_Oct31", "pO", D.day >= "20261101"), ("honest_launcher", "pL", D.day >= "20261101")):
    Z[nm] = {}
    for sp in ("nhl", "nba", "ncaam", "all"):
        x = D[(D.sport == sp) | (sp == "all")]; conf = np.maximum(x[c], 1 - x[c]); hit = (x[c] > .5) == (x.y == 1); un = unseen[x.index]
        rows = []
        for t in ths:
            mk = conf >= t; rows.append(dict(t=t, n_all=int(mk.sum()), miss_all=int((~hit[mk]).sum()), n_unseen=int((mk & un).sum()), miss_unseen=int((~hit[mk & un]).sum())))
        ra = next((r for r in rows if r["miss_all"] == 0 and r["n_all"] > 0), None)
        ru = next((r for r in rows if r["miss_unseen"] == 0 and r["n_unseen"] > 0), None)
        Z[nm][sp] = dict(zero_miss_all_games=ra, rule3_all=round(3 / ra["n_all"], 4) if ra else None, zero_miss_unseen_only=ru, rule3_unseen=round(3 / ru["n_unseen"], 4) if ru else None, table=[r for r in rows if r["t"] in (.7, .8, .9, .95, .98, .99, .995)])
# replay
rng = random.Random(20261202); LR, MJ = 0.05, 2.0
def logit(p): p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
sig = lambda z: 1 / (1 + np.exp(-z))
rows = []; chain = "0" * 64
for sp in SPORTS:
    for var, col, A in (("oct_variant_unseen_first_pass", "pO", AO),):
        h = D[(D.sport == sp) & (D.day >= "20261101")]; idx = h.index.values
        Zs = np.clip(((A.F[idx])), -5, 5); w = np.zeros(Zs.shape[1] + 1); FJ = {}; PJ = {}; OFF = {}
        fk = lambda j: (sp,) + tuple(np.round(Zs[j] * 2).astype(int))
        def lay(p, j, w_): return sig(logit(p) + w_[:-1] @ Zs[j] + w_[-1])
        def jar(p, key, J):
            if key in J: n, s = J[key]; return (p * MJ + s) / (MJ + n)
            return p
        days = h.day.values
        for day in sorted(set(days)):
            js = [j for j in range(len(h)) if days[j] == day]; first = {}
            for j in js:
                r = h.iloc[j]; p0 = r[col]; first[j] = float(jar(jar(lay(p0, j, w), fk(j), FJ), (r.home, r.away), PJ))
            chain = hashlib.sha256((chain + json.dumps([(sp, h.iloc[j].gid, round(first[j], 6)) for j in js])).encode()).hexdigest()
            for j in js:
                r = h.iloc[j]; yy = r.y; g = lay(r[col], j, w) - yy; w[:-1] -= LR * g * Zs[j]; w[-1] -= LR * g
                for J, key in ((FJ, fk(j)), (PJ, (r.home, r.away))):
                    n, s = J.get(key, (0, 0)); J[key] = (n + 1, s + yy)
                off = OFF.get(r.home, 0); OFF[r.home] = off + 0.0
                # identity memory: team offsets (logit units) nudged toward result
                OFF[r.home] = OFF.get(r.home, 0) + 0.3 * (yy - r[col]); OFF[r.away] = OFF.get(r.away, 0) - 0.3 * (yy - r[col])
            for j in js:
                r = h.iloc[j]; p0 = r[col]
                p_dis = jar(lay(p0, j, w), fk(j), FJ); p_lay = lay(p0, j, w)
                p_idk = jar(jar(sig(logit(lay(p0, j, w)) + OFF.get(r.home, 0) - OFF.get(r.away, 0)), fk(j), FJ), (r.home, r.away), PJ)
                p_idonly = jar(sig(logit(p0) + OFF.get(r.home, 0) - OFF.get(r.away, 0)), (r.home, r.away), PJ)
                rows.append(dict(sport=sp, gid=r.gid, day=day, y=int(r.y), p_static=p0, p_first=first[j], p_replay_disguised=p_dis, p_replay_disguised_layer_only=p_lay, p_replay_identity=p_idk, p_replay_identity_only=p_idonly,
                                 anon_home="T%06x" % rng.getrandbits(24), anon_away="T%06x" % rng.getrandbits(24), anon_day="2031%02d%02d" % (rng.randint(1, 12), rng.randint(1, 28))))
R = pd.DataFrame(rows); RR = {}
for sp in ("all", "nhl", "nba", "ncaam"):
    x = R if sp == "all" else R[R.sport == sp]; yy = x.y.values; RR[sp] = {}; h1 = (x.p_first > .5) == (yy == 1)
    for c in ["p_static", "p_first", "p_replay_disguised", "p_replay_disguised_layer_only", "p_replay_identity", "p_replay_identity_only"]:
        m = met(x[c], yy)
        if c.startswith("p_replay"):
            h2 = (x[c] > .5) == (yy == 1); m.update(mean_shift_toward_actual=round(float(((x[c] - x.p_first) * (2 * yy - 1)).mean()), 4), miss_to_hit=int((~h1 & h2).sum()), hit_to_miss=int((h1 & ~h2).sum()))
        RR[sp][c] = m
LABEL = "FROZEN hindsight-v1 (no refit). Full-history variant has seen every game it is scored on => all its numbers are in-sample. Fit-through-Oct31 variant is genuinely unseen only on Nov 2026 + Dec 1. Replay accuracy is leaked, not skill. Speculative modeling only."
json.dump(dict(label=LABEL, bookmark_verified=True, metrics=M), open(f"{OUT}/metrics.json", "w"), indent=1)
json.dump(dict(label=LABEL, zones=Z), open(f"{OUT}/zones_100pct.json", "w"), indent=1)
json.dump(dict(label=LABEL + " Replay base = Oct-31 frozen variant (unseen first pass); online layer/jars/team-memory as in max-data replay.", first_pass_chain_head=chain, results=RR), open(f"{OUT}/replay_test.json", "w"), indent=1)
R.round(5).to_csv(f"{OUT}/replay_games.csv", index=False)
d1 = D[D.day == "20261201"][["sport", "gid", "ha", "aa", "hs", "as_", "y", "pA", "pO", "pL", "p_md"]].copy()
d1["pick_frozen_full"] = np.where(d1.pA > .5, d1.ha, d1.aa); d1["hit_full(in-sample)"] = (d1.pA > .5) == (d1.y == 1); d1["hit_oct(unseen)"] = (d1.pO > .5) == (d1.y == 1)
d1.round(4).to_csv(f"{OUT}/dec1_2026_frozen.csv", index=False)
for sl in M:
    print(sl)
    for sp in M[sl]: print(" ", sp, {n: (v.get("n"), v.get("acc"), v.get("brier")) for n, v in M[sl][sp].items()})
for nm in Z:
    for sp in ("nhl", "nba", "ncaam"): print("Z", nm, sp, Z[nm][sp]["zero_miss_all_games"], Z[nm][sp]["zero_miss_unseen_only"])
for sp in RR:
    print(sp); [print("  ", c, v) for c, v in RR[sp].items()]
