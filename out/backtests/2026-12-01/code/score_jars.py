"""Scoring for jar-learning extension: verify both chains, join outcomes, masked labels, milestones with jar snapshots."""
import json, hashlib, csv, math, secrets, random, datetime as dt, collections, pickle
import numpy as np
from load import load
OUT = "/workspace/oroboro-sports/out/backtests/2026-12-01"; PROG = "/workspace/oroboro-sports/out/backtests/progress.md"; TZ = dt.timezone(dt.timedelta(hours=-6))
def verify(path, head):
    chain = "0" * 64; rows = []
    for line in open(path):
        r = json.loads(line); body = json.dumps(r["predictions"], sort_keys=True, separators=(",", ":")); chain = hashlib.sha256((chain + body).encode()).hexdigest(); assert chain == r["sha256"]; rows.append(r)
    assert chain == head; return rows
base = verify(f"{OUT}/sealed_predictions.jsonl", json.load(open(f"{OUT}/commit_log.json"))["chain_head"])
jl = json.load(open(f"{OUT}/jar_commit_log.json")); jr = verify(f"{OUT}/sealed_jar_predictions.jsonl", jl["jar_chain_head"]); print("both chains verified")
J = {(p["sport"], p["game_id"]): p for r in jr for p in r["predictions"]}
res = {}
for sp in ("nhl", "nba", "ncaam"):
    for g in load(sp): res[(sp, g["id"])] = (g["hs"], g["as_"], g["detail"])
MODELS = ["p_launcher", "p_launcher_jars", "p_launcher_plain", "p_home_baseline", "p_record_baseline", "p_elo"]
nonce = secrets.token_hex(16); perm = MODELS[:]; random.Random(secrets.randbits(64)).shuffle(perm); KEY = {f"M{i+1}": m for i, m in enumerate(perm)}
commit = hashlib.sha256((nonce + json.dumps(KEY, sort_keys=True)).encode()).hexdigest(); jl["label_key_commit_sha256"] = commit; jl["label_key_committed_at_America_Chicago"] = dt.datetime.now(TZ).isoformat()
json.dump(jl, open(f"{OUT}/jar_commit_log.json", "w"), indent=1); inv = {v: k for k, v in KEY.items()}
rows = []
for r in base:
    for p in r["predictions"]:
        j = J[(p["sport"], p["game_id"])]; hs, as_, det = res[(p["sport"], p["game_id"])]
        row = dict(p, p_launcher_jars=j["p_jars"], jar_adj=j["adj_logit"], jars_used=j["jars"], hs=hs, as_=as_, detail=det, y=1 if hs > as_ else 0)
        row["masked"] = {inv[m]: row[m] for m in MODELS}; rows.append(row)
def metrics(rs, lab):
    m = KEY[lab]; n = len(rs); hit = br = ll = 0.0; nb = 0
    for r in rs:
        p = r["masked"][lab]; pb = r["hr"] if m == "p_home_baseline" else (None if m == "p_record_baseline" else p); ph = 1.0 if m == "p_home_baseline" else p
        hit += (ph >= .5) == (r["y"] == 1)
        if pb is not None: br += (pb - r["y"]) ** 2; ll += -math.log(max(1e-6, pb if r["y"] else 1 - pb)); nb += 1
    return dict(n=n, acc=hit / n if n else None, brier=br / nb if nb else None, logloss=ll / nb if nb else None)
cnt = collections.defaultdict(lambda: [0, 0]); byday = collections.defaultdict(list)
for r in rows: byday[(r["sport"], r["day"])].append(r)
for sp in ("nhl", "nba", "ncaam"):
    for d in sorted({k[1] for k in byday if k[0] == sp}):
        h = cnt[sp]; rate = (h[0] + 5) / (h[1] + 10)
        for r in byday[(sp, d)]: r["hr"] = min(.99, max(.01, rate))
        for r in byday[(sp, d)]: h[0] += r["y"]; h[1] += 1
LABS = sorted(KEY); nm = lambda l: KEY[l][2:]
dec1 = sorted([r for r in rows if r["day"] == "20261201"], key=lambda r: (["nhl", "nba", "ncaam"].index(r["sport"]), r["start_utc"])); hist = [r for r in rows if r["day"] < "20261201"]
P = {sp: pickle.load(open(f"jars_{sp}.pkl", "rb")) for sp in ("nhl", "nba", "ncaam")}
def jar_state(day):
    """jars active when predicting `day` = snapshot after the latest earlier day"""
    out = []; ev = collections.Counter()
    for sp, p in P.items():
        ks = [k for k in p["snaps"] if k < day]
        tab = p["snaps"][max(ks)] if ks else []
        for t in tab: out.append(dict(t, sport=sp.upper()))
        for e in p["events"]:
            if e["event"] in ("promoted", "retired", "merged") and e["date"] < day: ev[e["event"]] += 1
    out.sort(key=lambda r: -abs(r["effect_logit"])); return out, ev
lines = []; snapshots = []
def now(): return dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
def milestone(tag, seq, i):
    r = seq[i]; sub = seq[:i + 1]; mm = {nm(l): metrics(sub, l) for l in LABS}; f = lambda m, k: ("%.3f" % mm[m][k]) if mm[m][k] is not None else "n/a"
    pk = r["ha"] if r["p_launcher_jars"] >= .5 else r["aa"]; act = r["ha"] if r["y"] else r["aa"]; jars, ev = jar_state(r["day"])
    snapshots.append(dict(milestone=tag, games_scored=i + 1, date=r["day"], active_jars=len(jars), events_to_date=dict(ev), jars=jars[:15]))
    top = "; ".join(f"[{j['sport']}] {j['definition']} (n={j['games_since_promotion']}, {j['effect_logit']:+.2f} logit)" for j in jars[:5]) or "none yet"
    lines.append(f"### [Jars] {tag} — {i+1} games scored ({now()})\n- Jar model record {sum(1 for x in sub if (x['p_launcher_jars']>=.5)==(x['y']==1))}-{sum(1 for x in sub if (x['p_launcher_jars']>=.5)!=(x['y']==1))}; acc {f('launcher_jars','acc')}, Brier {f('launcher_jars','brier')}, LL {f('launcher_jars','logloss')} | no-jar launcher acc {f('launcher','acc')}, Brier {f('launcher','brier')}, LL {f('launcher','logloss')}\n"
                 f"- Baselines acc/Brier: home {f('home_baseline','acc')}/{f('home_baseline','brier')}; Elo {f('elo','acc')}/{f('elo','brier')}\n"
                 f"- Latest game: {r['sport'].upper()} {r['aa']} @ {r['ha']} ({r['day']}) — jar model picked {pk} ({max(r['p_launcher_jars'],1-r['p_launcher_jars']):.0%}, adj {r['jar_adj']:+.2f} logit, jars used {r['jars_used']}); actual {r['aa']} {r['as_']}, {r['ha']} {r['hs']} → {'HIT' if pk==act else 'MISS'}\n"
                 f"- Jar events so far (promoted/retired/merged): {dict(ev)}; active jars: {len(jars)}. Top jars: {top}\n")
M1 = {1, 10, 100, 1000}
for i in range(len(dec1)):
    if (i + 1) in M1 or i == len(dec1) - 1: milestone("Dec 1 2026 slice", dec1, i)
for i in range(len(hist)):
    if (i + 1) in M1 or (i + 1) in (5000, 10000) or i == len(hist) - 1: milestone("Longitudinal walk-forward", hist, i)
M = {}
for sp in ("nhl", "nba", "ncaam", "all"):
    sel = lambda rs: [r for r in rs if sp == "all" or r["sport"] == sp]
    M[sp] = {k: {nm(l): metrics(rs, l) for l in LABS} for k, rs in (("dec1", sel(dec1)), ("nov2026", sel([r for r in hist if r["day"] >= "20261101"])), ("longitudinal", sel([r for r in hist if r["day"] >= "20250201"])),
                                                                      ("longitudinal_2025_26", sel([r for r in hist if "20251101" <= r["day"] < "20261101"])), ("2024_25_Feb_Jun", sel([r for r in hist if "20250201" <= r["day"] < "20250701"])))}
def season(r): d = r["day"]; return "2024-25" if d < "20250701" else ("2025-26" if d < "20260701" else "2026-27 (to Nov 30)")
per = []
for sp in ("nhl", "nba", "ncaam", "all"):
    g = collections.defaultdict(list)
    for r in hist:
        if sp == "all" or r["sport"] == sp: g[("month", r["day"][:6])].append(r); g[("season", season(r))].append(r)
    for (kind, k), rs in sorted(g.items()):
        ro = dict(sport=sp, kind=kind, period=k, n=len(rs))
        for l in LABS:
            for a, v in metrics(rs, l).items():
                if a != "n": ro[f"{nm(l)}__{a}"] = None if v is None else round(v, 4)
        per.append(ro)
cal = []
for sp in ("nhl", "nba", "ncaam", "all"):
    rs = [r for r in hist if (sp == "all" or r["sport"] == sp) and r["day"] >= "20250201"]
    for label, key in (("jars", "p_launcher_jars"), ("launcher", "p_launcher")):
        ps = np.array([r[key] for r in rs]); ys = np.array([r["y"] for r in rs]); e = [0, .2, .3, .4, .5, .6, .7, .8, 1.0001]
        for a, b in zip(e[:-1], e[1:]):
            k = (ps >= a) & (ps < b)
            if k.sum(): cal.append(dict(sport=sp, model=label, bin=f"{a:.1f}-{min(b,1):.1f}", n=int(k.sum()), mean_pred_home=round(float(ps[k].mean()), 4), actual_home_rate=round(float(ys[k].mean()), 4)))
# reveal
jl["label_key_revealed"] = dict(nonce=nonce, key=KEY); json.dump(jl, open(f"{OUT}/jar_commit_log.json", "w"), indent=1); print("KEY", KEY)
named = lambda t: t
json.dump(dict(label_key=KEY, metrics=M, note="Brier/LL for home baseline use causal expanding home rate; record baseline pick-only."), open(f"{OUT}/metrics_jars.json", "w"), indent=1)
def w(path, rs, cols):
    with open(path, "w", newline="") as f:
        c = csv.writer(f); c.writerow(cols); [c.writerow([r.get(k) for k in cols]) for r in rs]
w(f"{OUT}/by_period_jars.csv", per, sorted({k for b in per for k in b}, key=lambda k: (k not in ("sport", "kind", "period", "n"), k))); w(f"{OUT}/calibration_jars.csv", cal, ["sport", "model", "bin", "n", "mean_pred_home", "actual_home_rate"])
w(f"{OUT}/scored_all_games_jars.csv", hist + dec1, ["sport", "day", "ha", "aa", "p_launcher", "p_launcher_jars", "jar_adj", "p_launcher_plain", "p_elo", "p_record_baseline", "hs", "as_", "y"])
d1 = []
for r in dec1:
    pk = r["ha"] if r["p_launcher_jars"] >= .5 else r["aa"]; act = r["ha"] if r["y"] else r["aa"]; pk0 = r["ha"] if r["p_launcher"] >= .5 else r["aa"]
    d1.append(dict(sport=r["sport"].upper(), matchup=f"{r['aa']} @ {r['ha']}", pick_jars=pk, win_prob_jars=round(max(r["p_launcher_jars"], 1 - r["p_launcher_jars"]), 3), p_home_jars=r["p_launcher_jars"], jar_adj_logit=r["jar_adj"], jars_used=" ".join(map(str, r["jars_used"])),
                   pick_no_jars=pk0, p_home_no_jars=r["p_launcher"], actual=f"{r['aa']} {r['as_']} - {r['ha']} {r['hs']}" + ("" if r["detail"] == "Final" else f" ({r['detail']})"), winner=act, result_jars="HIT" if pk == act else "MISS", result_no_jars="HIT" if pk0 == act else "MISS"))
w(f"{OUT}/dec1_2026_games_jars.csv", d1, list(d1[0].keys()))
# jar logs
ev = [e for sp in ("nhl", "nba", "ncaam") for e in P[sp]["events"]]; ev.sort(key=lambda e: (e["day"], e["sport"]))
with open(f"{OUT}/jar_events.jsonl", "w") as f:
    for e in ev: f.write(json.dumps(e) + "\n")
fin = []; fin_dec1 = []
for sp in ("nhl", "nba", "ncaam"):
    for t in P[sp]["final"]: fin.append(dict(t, sport=sp.upper()))
    ks = [k for k in P[sp]["snaps"] if k < "20261201"]
    for t in P[sp]["snaps"][max(ks)]: fin_dec1.append(dict(t, sport=sp.upper(), state="used_for_Dec1_predictions"))
for t in fin: t["born"] = dt.date.fromordinal(t["born"]).isoformat()
for t in fin_dec1: t["born"] = dt.date.fromordinal(t["born"]).isoformat()
cols = ["sport", "jar", "definition", "born", "games_at_promotion", "games_since_promotion", "effect_logit", "effect_pp_at_50pct", "merged_from"]
w(f"{OUT}/final_jars_after_Dec1.csv", fin, cols); w(f"{OUT}/jars_used_for_Dec1.csv", fin_dec1, cols + ["state"])
json.dump(snapshots, open(f"{OUT}/jar_milestone_snapshots.json", "w"), indent=1)
cnt_ev = collections.Counter((e["sport"], e["event"]) for e in ev); print(cnt_ev)
open(PROG, "a").write(f"\n## Jar-learning extension — scored {now()} (labels masked, key commit {commit[:16]}…, jar chain head {jl['jar_chain_head'][:16]}…)\n\n" + "\n".join(lines))
print(json.dumps({sp: {k: {m: (round(v['acc'], 3), None if v['brier'] is None else round(v['brier'], 4), None if v['logloss'] is None else round(v['logloss'], 4)) for m, v in blk.items()} for k, blk in M[sp].items() if k in ("dec1", "nov2026", "longitudinal")} for sp in M}, indent=0))
