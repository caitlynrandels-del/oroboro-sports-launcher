"""DISGUISED REPLAY TEST on held-out games (Nov 2026 + Dec 1) — SPECULATIVE MODELING ONLY.
Replay accuracy is IN-SAMPLE / LEAKED: the model has already been shown the answer. It is not predictive skill.
Per night: (1) first-pass predictions sealed (hash chain) -> (2) results revealed, learners update -> (3) same games fed again:
  A) disguised: new random team IDs, shuffled date/venue/game-id metadata, SAME pre-game feature vector;
  B) identity kept: real team IDs, team-state (Elo) moved to its post-game value."""
import json, hashlib, random, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
import elo_md, model_md
OUT = "/workspace/oroboro-sports/out/backtests/max-data"
def logit(p): p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
def sig(z): return 1 / (1 + np.exp(-z))
def met(p, y): p = np.asarray(p, float); y = np.asarray(y, float); return dict(n=int(len(y)), acc=round(float(((p > .5) == (y > .5)).mean()), 4), brier=round(float(np.mean((p - y) ** 2)), 4))
LR, MJ = 0.05, 2.0
rng = random.Random(20261202)
CL = json.load(open(f"{OUT}/commit_log_maxdata.json"))["stack"]
D = pd.read_pickle("md_scored.pkl")
rows = []; seal_chain = "0" * 64
for k in ("nhl", "nba", "ncaam"):
    hp = json.load(open(f"hp_{k}.json")); co = CL[k]["stack_coef_heldout_fit"]
    F = pd.read_pickle(f"feat_{k}.pkl").reset_index(drop=True); F["p_elo_md"], F["elo_d"] = elo_md.run(F, **hp["elo"])
    X = model_md.feats(F, k); tr = F.day < "20261101"
    gbm = HistGradientBoostingClassifier(random_state=0, **hp["gbm_cfg"]).fit(X[tr], F.y[tr])
    ho = F[~tr].copy(); Xh = X[~tr].copy()
    S = D[(D.sport == k) & (D.day >= "20261101")].set_index("gid")
    ho = ho[ho.gid.isin(S.index)]; Xh = Xh.loc[ho.index]
    mu, sd = X[tr & (F.day >= "20241101")].mean(), X[tr & (F.day >= "20241101")].std().replace(0, 1)
    Zs = ((Xh - mu) / sd).fillna(0).clip(-5, 5).values
    w = np.zeros(Zs.shape[1] + 1); FJ = {}; PJ = {}
    def fkey(i): return (k,) + tuple(np.round(Zs[i] * 2).astype(int))
    def layer(pb, i, w_): return sig(logit(pb) + w_[:-1] @ Zs[i] + w_[-1])
    def jar(p, key, J):
        if key in J: n, s = J[key]; return (p * MJ + s) / (MJ + n)
        return p
    def stack_with(pg, pe, i):
        r = S.loc[ho.gid.iloc[i]]
        z = co["intercept"] + co["pL"] * logit(r.pL) + co["pPlain"] * logit(r.pPlain) + co["pJar"] * logit(r.pJar) + co["p_elo_md"] * logit(pe) + co["GBM"] * logit(pg)
        return float(sig(z))
    pg0 = gbm.predict_proba(Xh)[:, 1]
    for day in sorted(ho.day.unique()):
        idx = np.where(ho.day.values == day)[0]
        first = {}
        for i in idx:
            r = ho.iloc[i]; pb = stack_with(pg0[i], r.p_elo_md, i)
            p1 = jar(jar(layer(pb, i, w), fkey(i), FJ), (r.home, r.away), PJ)
            first[i] = (pb, p1)
        recs = [dict(sport=k, gid=ho.gid.iloc[i], p_static=round(first[i][0], 6), p_online_first=round(float(first[i][1]), 6)) for i in idx]
        seal_chain = hashlib.sha256((seal_chain + json.dumps(recs, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()
        # reveal + update
        for i in idx:
            r = ho.iloc[i]; y = r.y; pb = first[i][0]
            pl = layer(pb, i, w); g = pl - y; w[:-1] -= LR * g * Zs[i]; w[-1] -= LR * g
            for J, key in ((FJ, fkey(i)), (PJ, (r.home, r.away))):
                n, s = J.get(key, (0, 0)); J[key] = (n + 1, s + y)
        # post-game Elo for identity-kept replay
        Xpost = Xh.iloc[idx].copy(); pe_post = []
        for j, i in enumerate(idx):
            r = ho.iloc[i]; m = r.hs - r.as_; y = r.y; dlt = r.elo_d; p = r.p_elo_md
            mult = np.log(abs(m) + 1) * 2.2 / ((dlt if y else -dlt) * 0.001 + 2.2); ch = hp["elo"]["K"] * mult * (y - p)
            d2 = dlt + 2 * ch; pe_post.append(1 / (1 + 10 ** (-d2 / 400))); Xpost.iloc[j, Xpost.columns.get_loc("elo_d")] = d2; Xpost.iloc[j, Xpost.columns.get_loc("elo_p")] = pe_post[-1]
        pg_post = gbm.predict_proba(Xpost)[:, 1]
        for j, i in enumerate(idx):
            r = ho.iloc[i]; pb, p1 = first[i]
            anon = dict(anon_home="T" + "%06x" % rng.getrandbits(24), anon_away="T" + "%06x" % rng.getrandbits(24), anon_day="2031%02d%02d" % (rng.randint(1, 12), rng.randint(1, 28)), anon_gid="X%09d" % rng.getrandbits(30))
            p_anon = jar(layer(pb, i, w), fkey(i), FJ)                     # same features, unseen IDs -> no pair jar
            p_anon_layer = layer(pb, i, w)                                   # feature-level smooth learner only
            pb_id = stack_with(pg_post[j], pe_post[j], i)
            p_id = jar(jar(layer(pb_id, i, w), fkey(i), FJ), (r.home, r.away), PJ)
            p_id_only = jar(pb_id, (r.home, r.away), PJ)                    # identity memory only (post-game Elo + team-pair jar), no feature learning
            rows.append(dict(sport=k, gid=r.gid, day=day, home=r.hn, away=r.an, y=int(r.y), p_static=pb, p_first=float(p1), p_replay_disguised=float(p_anon), p_replay_disguised_layer_only=float(p_anon_layer),
                             p_replay_identity=float(p_id), p_replay_identity_only=float(p_id_only), **anon))
R = pd.DataFrame(rows)
res = {}
for sp in ("all", "nhl", "nba", "ncaam"):
    x = R if sp == "all" else R[R.sport == sp]; y = x.y.values; res[sp] = {}
    hit1 = (x.p_first > .5) == (y == 1)
    for c in ["p_static", "p_first", "p_replay_disguised", "p_replay_disguised_layer_only", "p_replay_identity", "p_replay_identity_only"]:
        m = met(x[c], y)
        if c.startswith("p_replay"):
            hit2 = (x[c] > .5) == (y == 1)
            m.update(mean_shift_toward_actual=round(float(((x[c] - x.p_first) * (2 * y - 1)).mean()), 4), miss_to_hit=int((~hit1 & hit2).sum()), hit_to_miss=int((hit1 & ~hit2).sum()))
        res[sp][c] = m
json.dump(dict(label="DISGUISED REPLAY — replay accuracy is in-sample/leaked (model has seen the answer); NOT predictive skill. First-pass numbers are honest (sealed before reveal).",
               first_pass_chain_head=seal_chain, learners=dict(online_logistic_layer=f"SGD lr={LR} on standardized pre-game features", feature_fingerprint_jar=f"key = features quantized to 0.5 sd; Bayesian blend prior weight {MJ}", team_pair_jar="identity-kept only; key=(home id, away id)", post_game_elo="identity-kept only; GBM + stack re-run with post-game Elo features"),
               results=res), open(f"{OUT}/replay_test.json", "w"), indent=1)
R.round(5).to_csv(f"{OUT}/replay_games.csv", index=False)
for sp in res:
    print(sp); [print("  ", c, v) for c, v in res[sp].items()]
