"""STEP 2 (scoring): verify sealed chain -> join outcomes -> score under masked model labels -> reveal key."""
import json, hashlib, os, csv, math, secrets, random, datetime as dt, collections, pickle
import numpy as np
from load import load
OUT = "/workspace/oroboro-sports/out/backtests/2026-12-01"; PROG = "/workspace/oroboro-sports/out/backtests/progress.md"
TZ = dt.timezone(dt.timedelta(hours=-6))
# verify chain
chain = "0" * 64; days = []
for line in open(f"{OUT}/sealed_predictions.jsonl"):
    r = json.loads(line); body = json.dumps(r["predictions"], sort_keys=True, separators=(",", ":"))
    chain = hashlib.sha256((chain + body).encode()).hexdigest(); assert chain == r["sha256"], r["day"]; days.append(r)
cl = json.load(open(f"{OUT}/commit_log.json")); assert cl["chain_head"] == chain; print("chain verified", chain[:16], len(days), "days")
# outcomes joined only now
res = {}
for sp in ("nhl", "nba", "ncaam"):
    for g in load(sp): res[(sp, g["id"])] = (g["hs"], g["as_"], g["detail"])
MODELS = ["p_launcher", "p_launcher_plain", "p_stage1_oro", "p_home_baseline", "p_record_baseline", "p_elo"]
# mask labels with a random key; commit to key first
nonce = secrets.token_hex(16); perm = MODELS[:]; random.Random(secrets.randbits(64)).shuffle(perm)
KEY = {f"M{i+1}": m for i, m in enumerate(perm)}; commit = hashlib.sha256((nonce + json.dumps(KEY, sort_keys=True)).encode()).hexdigest()
cl["label_key_commit_sha256"] = commit; cl["label_key_committed_at_America_Chicago"] = dt.datetime.now(TZ).isoformat()
json.dump(cl, open(f"{OUT}/commit_log.json", "w"), indent=1)
inv = {v: k for k, v in KEY.items()}
rows = []
for r in days:
    for p in r["predictions"]:
        hs, as_, det = res[(p["sport"], p["game_id"])]; y = 1 if hs > as_ else 0
        row = dict(p, hs=hs, as_=as_, detail=det, y=y)
        row["masked"] = {inv[m]: p[m] for m in MODELS}; rows.append(row)
# masked scorer: accuracy always; Brier/logloss for probabilistic labels (home-rate baseline uses expanding prior home rate)
def pick_home(m, p): return p >= 0.5 if m != "p_record_baseline" else p >= 0.5
def metrics(rs, lab):
    m = KEY[lab]; n = len(rs); hit = 0; br = 0; ll = 0; npb = 0
    for r in rs:
        p = r["masked"][lab]
        if m == "p_home_baseline": ph = 1.0; pb = r["hr"]
        elif m == "p_record_baseline": ph = p; pb = None
        else: ph = p; pb = p
        hit += ((ph >= .5) == (r["y"] == 1)) if r["sport"] else 0
        if pb is not None: br += (pb - r["y"]) ** 2; ll += -math.log(max(1e-6, pb if r["y"] else 1 - pb)); npb += 1
    return dict(n=n, acc=hit / n if n else None, brier=br / npb if npb else None, logloss=ll / npb if npb else None)
# expanding home rate per sport from strictly earlier days (causal)
cnt = collections.defaultdict(lambda: [0, 0]); byday = collections.defaultdict(list)
for r in rows: byday[(r["sport"], r["day"])].append(r)
for sp in ("nhl", "nba", "ncaam"):
    for d in sorted({k[1] for k in byday if k[0] == sp}):
        h = cnt[sp]; rate = (h[0] + 5) / (h[1] + 10)
        for r in byday[(sp, d)]: r["hr"] = min(.99, max(.01, rate))
        for r in byday[(sp, d)]: h[0] += r["y"]; h[1] += 1
LABS = sorted(KEY)
def show(title, rs):
    out = {l: metrics(rs, l) for l in LABS}; print(title, len(rs)); [print("  ", l, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[l].items()}) for l in LABS]; return out
# --- PROGRESS milestones (chronological; phase 1 = Dec 1 slice, phase 2 = longitudinal) ---
def now(): return dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
lines = []
def milestone(tag, seq, i):
    r = seq[i]; sub = seq[:i + 1]; mm = {KEY[l]: metrics(sub, l) for l in LABS}
    f = lambda m, k: ("%.3f" % mm[m][k]) if mm[m][k] is not None else "n/a"
    pick = r["ha"] if r["p_launcher"] >= .5 else r["aa"]; act = r["ha"] if r["y"] else r["aa"]
    lines.append(f"### {tag} — {i+1} games scored ({now()})\n- Launcher record: {sum(1 for x in sub if (x['p_launcher']>=.5)==(x['y']==1))}-{sum(1 for x in sub if (x['p_launcher']>=.5)!=(x['y']==1))}; acc {f('p_launcher','acc')}, Brier {f('p_launcher','brier')}, logloss {f('p_launcher','logloss')}\n"
                 f"- Baselines acc/Brier: home {f('p_home_baseline','acc')}/{f('p_home_baseline','brier')}; better-record {f('p_record_baseline','acc')}/n.a.; Elo {f('p_elo','acc')}/{f('p_elo','brier')}\n"
                 f"- Latest game: {r['sport'].upper()} {r['aa']} @ {r['ha']} ({r['day']}) — picked {pick} ({max(r['p_launcher'],1-r['p_launcher']):.0%}); actual {r['aa']} {r['as_']}, {r['ha']} {r['hs']} (winner {act}) → {'HIT' if pick==act else 'MISS'}\n")
dec1 = [r for r in rows if r["day"] == "20261201"]; dec1.sort(key=lambda r: (["nhl", "nba", "ncaam"].index(r["sport"]), r["start_utc"]))
hist = [r for r in rows if r["day"] < "20261201"]
ms1 = {1, 10, 100, 1000}
for i in range(len(dec1)):
    if (i + 1) in ms1 or i == len(dec1) - 1: milestone("Dec 1 2026 slice", dec1, i)
for i in range(len(hist)):
    if (i + 1) in ms1 or (i + 1) in (5000, 10000) or i == len(hist) - 1: milestone("Longitudinal walk-forward (Nov 2024 → Nov 30 2026)", hist, i)
# --- tables ---
M = {}
for sp in ("nhl", "nba", "ncaam", "all"):
    sel = lambda rs: [r for r in rs if sp == "all" or r["sport"] == sp]
    M[sp] = dict(dec1=show(f"DEC1 {sp}", sel(dec1)), nov2026=show(f"NOV2026 {sp}", sel([r for r in hist if "20261101" <= r["day"]])), longitudinal=show(f"LONG {sp}", sel([r for r in hist if r["day"] >= "20250201"])))
def season(r): d = r["day"]; return "2024-25" if d < "20250701" else ("2025-26" if d < "20260701" else "2026-27 (to Nov 30)")
bymonth = []
for sp in ("nhl", "nba", "ncaam", "all"):
    g = collections.defaultdict(list)
    for r in hist:
        if sp == "all" or r["sport"] == sp: g[("month", r["day"][:6])].append(r); g[("season", season(r))].append(r)
    for (kind, k), rs in sorted(g.items()):
        d = {l: metrics(rs, l) for l in LABS}; ro = dict(sport=sp, kind=kind, period=k, n=len(rs))
        for l in LABS:
            for m_, v in d[l].items():
                if m_ != "n": ro[f"{KEY[l][2:]}__{m_}"] = None if v is None else round(v, 4)
        bymonth.append(ro)
calib = []
for sp in ("nhl", "nba", "ncaam", "all"):
    rs = [r for r in hist if (sp == "all" or r["sport"] == sp) and r["day"] >= "20250201"]; ps = np.array([r["p_launcher"] for r in rs]); ys = np.array([r["y"] for r in rs])
    edges = [0, .2, .3, .4, .5, .6, .7, .8, 1.0001]
    for a, b in zip(edges[:-1], edges[1:]):
        k = (ps >= a) & (ps < b)
        if k.sum(): calib.append(dict(sport=sp, bin=f"{a:.1f}-{min(b,1):.1f}", n=int(k.sum()), mean_pred_home=round(float(ps[k].mean()), 4), actual_home_rate=round(float(ys[k].mean()), 4)))
# score MAE for Dec 1 and history
def mae(rs):
    if not rs: return {}
    return dict(n=len(rs), home_score_mae=round(np.mean([abs(r["pred_home"] - r["hs"]) for r in rs]), 3), away_score_mae=round(np.mean([abs(r["pred_away"] - r["as_"]) for r in rs]), 3),
                margin_mae=round(np.mean([abs(r["pred_margin"] - (r["hs"] - r["as_"])) for r in rs]), 3), total_mae=round(np.mean([abs(r["pred_home"] + r["pred_away"] - r["hs"] - r["as_"]) for r in rs]), 3),
                naive_margin0_mae=round(np.mean([abs(r["hs"] - r["as_"]) for r in rs]), 3))
MAE = {sp: dict(dec1=mae([r for r in dec1 if r["sport"] == sp]), longitudinal=mae([r for r in hist if r["sport"] == sp and r["day"] >= "20250201"])) for sp in ("nhl", "nba", "ncaam")}
print(json.dumps(MAE, indent=1))
# REVEAL
cl["label_key_revealed"] = dict(nonce=nonce, key=KEY); json.dump(cl, open(f"{OUT}/commit_log.json", "w"), indent=1)
assert hashlib.sha256((nonce + json.dumps(KEY, sort_keys=True)).encode()).hexdigest() == commit
print("KEY REVEALED:", KEY)
def decode(d): return {("masked_" + k if False else k): v for k, v in d.items()}
named = lambda t: {KEY[l]: v for l, v in t.items()}
json.dump(dict(label_key=KEY, key_commit=commit, metrics={sp: {sl: named(v) for sl, v in blk.items()} for sp, blk in M.items()}, score_mae=MAE,
               note="Brier/logloss for home baseline use causal expanding home-win rate; better-record baseline is pick-only (accuracy). Speculative modeling only."), open(f"{OUT}/metrics.json", "w"), indent=1)
pd_cols = ["sport", "day", "ha", "aa", "p_launcher", "p_launcher_plain", "p_stage1_oro", "p_elo", "p_record_baseline", "pred_home", "pred_away", "hs", "as_", "y", "stage2_active", "known_teams"]
def w(path, rs, cols):
    with open(path, "w", newline="") as f:
        c = csv.writer(f); c.writerow(cols); [c.writerow([r.get(k) for k in cols]) for r in rs]
w(f"{OUT}/scored_all_games.csv", hist + dec1, pd_cols)
w(f"{OUT}/by_period.csv", bymonth, list(bymonth[0].keys()) if False else sorted({k for b in bymonth for k in b}, key=lambda k: (k not in ("sport", "kind", "period", "n"), k)))
w(f"{OUT}/calibration.csv", calib, ["sport", "bin", "n", "mean_pred_home", "actual_home_rate"])
# Dec 1 per-game table
d1 = []
for r in dec1:
    pick_home_ = r["p_launcher"] >= .5; pk = r["ha"] if pick_home_ else r["aa"]; act = r["ha"] if r["y"] else r["aa"]
    d1.append(dict(sport=r["sport"].upper(), matchup=f"{r['aa']} @ {r['ha']}", away=r["away"], home=r["home"], pick=pk, win_prob=round(max(r["p_launcher"], 1 - r["p_launcher"]), 3), p_home=r["p_launcher"],
                   pred_score=f"{r['aa']} {r['pred_away']:.1f} - {r['ha']} {r['pred_home']:.1f}", actual=f"{r['aa']} {r['as_']} - {r['ha']} {r['hs']}" + ("" if r["detail"] == "Final" else f" ({r['detail']})"), winner=act,
                   result="HIT" if pk == act else "MISS", p_elo_home=r["p_elo"], p_plain_home=r["p_launcher_plain"], record_pick=(r["ha"] if r["p_record_baseline"] >= .5 else r["aa"]),
                   home_score_err=round(r["pred_home"] - r["hs"], 1), away_score_err=round(r["pred_away"] - r["as_"], 1), gate=r["salience_gate"], known_teams=r["known_teams"]))
w(f"{OUT}/dec1_2026_games.csv", d1, list(d1[0].keys())); json.dump(d1, open(f"{OUT}/dec1_2026_games.json", "w"), indent=1)
open(PROG, "a").write(f"\n## Backtest run for Dec 1, 2026 (speculative modeling only) — {now()}\nLabels were masked during scoring and revealed after (key commit {commit[:16]}…).\n\n" + "\n".join(lines))
print("done")
