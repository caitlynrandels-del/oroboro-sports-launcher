import pickle, json, hashlib, numpy as np, datetime as dt
from run_jars import run, OUT
from pipe import dord
# 1) seal jar predictions (hash chain)
byday = {}
for sp in ("nhl", "nba", "ncaam"):
    P = pickle.load(open(f"jars_{sp}.pkl", "rb"))
    for dstr, preds in P["sealed"]: byday.setdefault(dstr, []).extend(preds)
chain = "0" * 64; log = []
with open(f"{OUT}/sealed_jar_predictions.jsonl", "w") as f:
    for dstr in sorted(byday):
        rs = sorted(byday[dstr], key=lambda r: (r["sport"], r["game_id"])); body = json.dumps(rs, sort_keys=True, separators=(",", ":")); chain = hashlib.sha256((chain + body).encode()).hexdigest()
        f.write(json.dumps(dict(day=dstr, n=len(rs), sha256=chain, predictions=rs), separators=(",", ":")) + "\n"); log.append(dict(day=dstr, n=len(rs), sha256=chain))
base_head = json.load(open(f"{OUT}/commit_log.json"))["chain_head"]
json.dump(dict(sealed_at_America_Chicago=dt.datetime.now(dt.timezone(dt.timedelta(hours=-6))).isoformat(), base_chain_head=base_head, jar_chain_head=chain, days=len(log), games=sum(l["n"] for l in log), log=log), open(f"{OUT}/jar_commit_log.json", "w"), indent=1)
print("jar chain head", chain)
# 2) leak test: scramble outcomes on/after cutoff; jar predictions on the cutoff day must be identical
res = {}
rng = np.random.RandomState(7)
for sp in ("nhl", "nba", "ncaam"):
    W = pickle.load(open(f"wf_{sp}.pkl", "rb")); P = pickle.load(open(f"jars_{sp}.pkl", "rb"))
    for cut in ("20261201", "20260115"):
        y2 = W["y"].copy(); m = W["d"] >= dord(cut); y2[m] = rng.randint(0, 2, m.sum()).astype(float)
        L, sealed, snaps = run(sp, outcome_override=y2, stop_pred_day=cut)
        a = dict(sealed)[cut]; b = dict(P["sealed"])[cut]
        res[f"{sp}@{cut}"] = dict(identical=a == b, n_games=len(a))
        print(sp, cut, res[f"{sp}@{cut}"], flush=True)
json.dump(res, open(f"{OUT}/jar_leak_test.json", "w"), indent=1)
