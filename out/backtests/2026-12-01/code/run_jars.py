"""Jar run: day-by-day. For each day: (1) build features + predict from current jar state, (2) SEAL (hash chain), (3) only then reveal outcomes and update."""
import sys, json, hashlib, pickle, math, collections, datetime as dt, numpy as np
from jars import *
from pipe import dord
OUT = "/workspace/oroboro-sports/out/backtests/2026-12-01"
def build(sport, base):
    W = pickle.load(open(f"wf_{sport}.pkl", "rb")); G = W["G"]; S = W["S1"][True]; F = W["F"]; d = W["d"]
    order = sorted(range(len(G)), key=lambda k: (d[k], k)); last = {}; strk = {}; gp = collections.defaultdict(int); first = {}
    feats = {}
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and d[order[j]] == d[order[i]]: j += 1
        day = d[order[i]]
        for k in order[i:j]:
            g = G[k]; h, a = g["home"], g["away"]; yr = g["year"]; first.setdefault(yr, day)
            rh = min(7, day - last[h]) if h in last else 7; ra = min(7, day - last[a]) if a in last else 7
            if k in base:
                pb, m, tot, sig, known = base[k]["p"], S[k, 1], S[k, 2], S[k, 3], S[k, 4]
                utc = int(g["utc"][11:13]); hr = (utc - 5) % 24; hrb = "day" if hr < 14 else ("aft" if hr < 18 else ("eve" if hr < 20 else "night"))
                dow = dt.date.fromordinal(int(day)).weekday()
                feats[k] = dict(pb=pb, msig=m / sig, gap=abs(m) / sig, ptot=tot, form=F[k, 0], h2h=F[k, 1], rest_d=rh - ra, rest_h=rh, rest_a=ra, hsplit=F[k, 4],
                                sday=day - first[yr], gp_h=gp[(h, yr)], gp_a=gp[(a, yr)], strk_h=strk.get(h, 0), strk_a=strk.get(a, 0),
                                dow=dow, hrb=hrb, neutral=bool(g["neutral"]), favhome=bool(pb >= .5), season=yr, known=bool(known), th=h, ta=a)
        for k in order[i:j]:
            g = G[k]; h, a = g["home"], g["away"]; hw = g["hs"] > g["as_"]; yr = g["year"]
            for t, w in ((h, hw), (a, not hw)):
                s0 = strk.get(t, 0); strk[t] = (max(s0, 0) + 1 if w else min(s0, 0) - 1); last[t] = day; gp[(t, yr)] += 1
        i = j
    return G, d, feats
def run(sport, outcome_override=None, stop_pred_day=None):
    base = {}
    for line in open(f"{OUT}/sealed_predictions.jsonl"):
        r = json.loads(line)
        for p in r["predictions"]:
            if p["sport"] == sport: base[p["game_id"]] = p
    W = pickle.load(open(f"wf_{sport}.pkl", "rb")); idx = {g["id"]: k for k, g in enumerate(W["G"])}
    bk = {idx[gid]: dict(p=p["p_launcher"]) for gid, p in base.items()}
    # need S1 columns too (m, tot, sigma, known): build() reads them from pkl
    G, d, feats = build(sport, bk)
    y = W["y"] if outcome_override is None else outcome_override
    L = Learner(sport); days = sorted({int(x) for x in d if x >= dord("20241101")}); sealed = []; chain = "0" * 64; snaps = {}
    for D in days:
        dstr = dt.date.fromordinal(D).strftime("%Y%m%d")
        ks = [k for k in np.where(d == D)[0] if k in feats]
        if dstr in EDGE_REFRESH: L.refresh_edges(D, dstr)
        if dstr[6:] == "01": L.prune(D, dstr)
        # PREDICT (no outcomes touched)
        preds = []
        for k in ks:
            p, a, used = L.predict(bk[k]["p"], feats[k]); preds.append(dict(sport=sport, game_id=G[k]["id"], day=dstr, p_base=round(bk[k]["p"], 6), p_jars=round(p, 6), adj_logit=round(a, 5), jars=sorted(j.id for j in used)))
        sealed.append((dstr, preds))
        if dstr == stop_pred_day: break
        L.update_day(D, dstr, [(feats[k], bk[k]["p"], float(y[k])) for k in ks])
        snaps[dstr] = L.jar_table()
    return L, sealed, snaps
if __name__ == "__main__":
    sport = sys.argv[1]; import time; t0 = time.time()
    L, sealed, snaps = run(sport)
    pickle.dump(dict(events=L.events, sealed=sealed, snaps=snaps, final=L.jar_table(), ncand=len(L.cands)), open(f"jars_{sport}.pkl", "wb"))
    print(sport, "events", collections.Counter(e["event"] for e in L.events), "final jars", len(L.jars), "cands", len(L.cands), time.time() - t0)
