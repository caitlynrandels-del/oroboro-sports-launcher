"""Market-free noise ceiling (Weissbock & Inkpen 2014 method, re-run on our ESPN data 2015-16..2025-26). ESTIMATE, speculative."""
import numpy as np, pandas as pd, json
rng = np.random.default_rng(7); out = {}
def sim(T, g, L, reps=60):
    sds = []
    for _ in range(reps):
        s = rng.random(T); a = rng.integers(0, T, g * T // 2); b = (a + rng.integers(1, T, len(a))) % T
        luck = rng.random(len(a)) < L; coin = rng.random(len(a)) < .5
        awin = np.where(luck, coin, s[a] > s[b])
        w = np.bincount(a, awin, T) + np.bincount(b, ~awin, T); n = np.bincount(a, None, T) + np.bincount(b, None, T)
        sds.append(np.std(w / np.maximum(n, 1)))
    return float(np.mean(sds))
for k in ("nhl", "nba", "ncaam"):
    f = pd.read_pickle(f"feat_{k}.pkl"); f = f[(f.playoff == 0) & (f.yr <= 2026)]
    obs = []; T_ = []; G_ = []
    for yr, x in f.groupby("yr"):
        w = pd.concat([pd.DataFrame(dict(t=x.home, w=x.y)), pd.DataFrame(dict(t=x.away, w=1 - x.y))])
        agg = w.groupby("t").w.agg(["mean", "count"]); agg = agg[agg["count"] >= (20 if k != "ncaam" else 20)]
        obs.append(agg["mean"].std(ddof=0)); T_.append(len(agg)); G_.append(int(agg["count"].median()))
    o = float(np.mean(obs)); T = int(np.median(T_)); g = int(np.median(G_))
    grid = np.round(np.arange(0.2, 1.0, 0.01), 2); sd = [sim(T, g, L) for L in grid]
    L = float(grid[int(np.argmin([abs(s - o) for s in sd]))])
    out[k] = dict(observed_sd_winpct=round(o, 4), teams=T, games_per_team=g, luck_share=L, skill_share=round(1 - L, 2), ceiling_accuracy=round((1 - L) + L / 2, 3))
    print(k, out[k], flush=True)
out["note"] = ("Weissbock & Inkpen (2014, Canadian AI, 'Combining Textual Pre-game Reports and Statistical Data for Predicting Success in the NHL') method: find the luck share whose simulated "
               "season win% spread matches the observed spread; ceiling = skill + luck/2. Their NHL figure was ~62%. NCAAM figure is distorted by very unequal schedules (conference play, "
               "non-D1 opponents) and is a weak estimate. Estimate only.")
json.dump(out, open("/workspace/oroboro-sports/out/backtests/max-data/ceiling_estimate.json", "w"), indent=1)
