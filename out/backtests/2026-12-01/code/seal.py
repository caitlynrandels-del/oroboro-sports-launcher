"""STEP 1 (prediction, outcome-blind): builds sealed predictions per date + SHA-256 chained commit log. No outcomes are written."""
import pickle, json, hashlib, numpy as np, datetime as dt, os, sys, time
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from pipe import dord
SPORTS = ["nhl", "nba", "ncaam"]; OUT = "/workspace/oroboro-sports/out/backtests/2026-12-01"; os.makedirs(OUT, exist_ok=True)
def month_start(d):
    x = dt.date.fromordinal(int(d)); return dt.date(x.year, x.month, 1).toordinal()
# Elo + record baselines (walk-forward, fixed untuned priors)
ELO = dict(nhl=(8, 50), nba=(20, 100), ncaam=(24, 100))
def elo_and_record(sport, G):
    K, H = ELO[sport]; R = {}; last_year = {}; prob = np.zeros(len(G)); rec = {}; recp = np.zeros(len(G))
    order = sorted(range(len(G)), key=lambda k: (G[k]["day"], k)); i = 0
    while i < len(order):
        j = i
        while j < len(order) and G[order[j]]["day"] == G[order[i]]["day"]: j += 1
        upd = []
        for k in order[i:j]:
            g = G[k]
            for t in (g["home"], g["away"]):
                if t not in R: R[t] = 1500.0; last_year[t] = g["year"]
                if last_year[t] != g["year"]: R[t] = 1500 + (R[t] - 1500) * (2 / 3); last_year[t] = g["year"]
            d = R[g["home"]] - R[g["away"]] + (0 if g["neutral"] else H); p = 1 / (1 + 10 ** (-d / 400)); prob[k] = p
            def wp(t): w, l = rec.get((t, g["year"]), (0, 0)); return (w / (w + l)) if w + l else 0.5
            ph, pa = wp(g["home"]), wp(g["away"]); recp[k] = 0.75 if ph > pa else (0.25 if ph < pa else 0.5)   # pick-only: >.5 home pick, <.5 away pick, .5 tie->home
            upd.append((k, p))
        for k, p in upd:
            g = G[k]; hw = g["hs"] > g["as_"]
            for t, w in ((g["home"], hw), (g["away"], not hw)):
                a, b = rec.get((t, g["year"]), (0, 0)); rec[(t, g["year"])] = (a + w, b + (not w))
            e = (1.0 if hw else 0.0) - p; R[g["home"]] += K * e; R[g["away"]] -= K * e
        i = j
    return prob, recp
recs = {}; t0 = time.time()
for sp in SPORTS:
    W = pickle.load(open(f"wf_{sp}.pkl", "rb")); G = W["G"]; d = W["d"]; F = W["F"]; n = len(G)
    eP, rP = elo_and_record(sp, G)
    first = dord("20241101")
    for oro, tag in ((True, "oro"), (False, "plain")):
        S = W["S1"][oro]; X = np.c_[S[:, 1] / S[:, 3], F[:, :5]]; y = W["y"]
        p2 = np.full(n, np.nan); months = sorted({month_start(x) for x in d[d >= first]})
        for ms in months:
            tr = np.where((d >= first) & (d < ms))[0]
            if len(tr) < 600: continue
            sc = StandardScaler().fit(X[tr]); lr = LogisticRegression(C=0.5, max_iter=500).fit(sc.transform(X[tr]), y[tr])
            ks = np.where((d >= ms) & (d < ms + 31) & (np.array([month_start(x) for x in d]) == ms))[0] if False else np.where((d >= ms) & (d < (ms + 32)))[0]
            ks = [k for k in ks if month_start(d[k]) == ms]
            p2[ks] = lr.predict_proba(sc.transform(X[ks]))[:, 1]
        W[f"p2_{tag}"] = np.clip(np.where(np.isnan(p2), S[:, 0], p2), .01, .99); W[f"stage2_on_{tag}"] = ~np.isnan(p2)
    for k in np.where(d >= first)[0]:
        g = G[k]; so = W["S1"][True][k]
        recs.setdefault(g["day"], []).append(dict(
            sport=sp, game_id=g["id"], day=g["day"], start_utc=g["utc"], home=g["hn"], away=g["an"], ha=g["ha"], aa=g["aa"], neutral=g["neutral"],
            p_launcher=round(float(W["p2_oro"][k]), 6), p_launcher_plain=round(float(W["p2_plain"][k]), 6), p_stage1_oro=round(float(so[0]), 6),
            p_home_baseline=1.0 if not g["neutral"] else 0.5, p_record_baseline=round(float(rP[k]), 6), p_elo=round(float(eP[k]), 6),
            pred_margin=round(float(so[1]), 3), pred_total=round(float(so[2]), 3),
            pred_home=round(float((so[2] + so[1]) / 2), 2), pred_away=round(float((so[2] - so[1]) / 2), 2),
            stage2_active=bool(W["stage2_on_oro"][k]), known_teams=bool(so[4]), salience_gate=W["gates"][k]))
    print(sp, "sealed", time.time() - t0, flush=True)
# sealed file + SHA-256 chain, outcome-free
chain = "0" * 64; lines = []; log = []
with open(f"{OUT}/sealed_predictions.jsonl", "w") as f:
    for day in sorted(recs):
        rs = sorted(recs[day], key=lambda r: (r["sport"], r["game_id"])); body = json.dumps(rs, sort_keys=True, separators=(",", ":"))
        h = hashlib.sha256((chain + body).encode()).hexdigest(); chain = h
        f.write(json.dumps(dict(day=day, n=len(rs), sha256=h, predictions=rs), separators=(",", ":")) + "\n"); log.append(dict(day=day, n=len(rs), sha256=h))
sealed_at = dt.datetime.now(dt.timezone(dt.timedelta(hours=-6))).isoformat()
json.dump(dict(sealed_at_America_Chicago=sealed_at, chain_head=chain, days=len(log), games=sum(l["n"] for l in log), log=log), open(f"{OUT}/commit_log.json", "w"), indent=1)
print("sealed", len(log), "days; head", chain, sealed_at)
