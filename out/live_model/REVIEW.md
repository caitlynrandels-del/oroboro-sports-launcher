# Review: what already existed, what the remainder-of-game model uses

SPECULATIVE MODELING ONLY. Not betting or financial advice. Written Dec 3, 2026, 6:45 PM MT, during COL @ DET (ESPN 401892845).

## Sources reviewed
- **This repo**: `out/daily/live_run.py` (live poller + walk-forward NHL live logistic), `out/daily/2026-12-03/sealed.csv` (sealed pre-game picks), `sim/oroboro_engine.py` (Oasis gate, Relay damper, ChunkGrid bookkeeping), `sim/run_sim.py` + `sim/adapt_nhl.py` (Poisson NHL Monte Carlo), `out/backtests/` (Dec 2 scoring), `packages/oroboro-loop` (Loop / observe / Oasis code).
- **Her other repos** (48 public; local copies in the box): `Oroboro-Unified-System` README defines the order **Isolate -> Reduce -> Process -> Reconcile (delta) -> Recombine -> Observable equivalence**; `oroboro-skeletal`, `oroboro-redstone-unified` (Oasis gate S = .30N + .25T + .25C + .20R), `oroboro-relay`. No repo had an in-game / remainder-of-game hockey model; the metastasis/epilepsy sims are unrelated domains.
- Chat history: the transcript tool returned no record from inside this helper run, so the review of earlier chat relies on the repo's own READMEs and the daily-pipeline notes.

## What is used
| Existing piece | Used? | How |
|---|---|---|
| Sealed pre-game pick (honest launcher, COL 0.659) | yes | prior for p_live; never edited |
| Live logistic p_live (`live_coeffs.json`, 121 games / 1,302 snapshots) | yes | baseline + ensemble member |
| Cached NHL play-by-play (121 COL games, 2025-26 and 2026-27) | yes | score-effect / empty-net multipliers, OT split, walk-forward backtest |
| Poisson Monte Carlo idea (`sim/`) | yes, rebuilt | time-stepped, score-state dependent rates instead of flat Poisson |
| NHL stats API team + goalie summaries | yes | team attack/defence, shots, PP%, goalie save % (shrunk) |
| ESPN summary (box, plays, linescores, players) | yes | live state for every variable |
| Oasis gate / Relay damper | no | they rank and damp event salience; they do not produce probabilities, so they are not part of the forecast |
| Frozen bookmark `hindsight-v1`, max-data model | no | pre-game only, in-sample (bookmark); reported in the sealed pick, not refit |

## Oroboro structure kept
Each sealed line carries `oroboro_stages`: **Isolate** (ESPN live state + box), **Reduce** (team, goalie, player rates), **Process** (score-effect Monte Carlo + pace/season blends), **Reconcile** (blend with p_live; `change_since_last` is the delta per variable), **Recombine** (the sealed, hash-chained line). The final scoring line is the **observable equivalence** check: predicted vs actual.

## Backtest result (walk-forward, 91 games / 836 snapshots after a 30-game burn-in)
| Model | Log loss | Brier | 3rd-period log loss |
|---|---|---|---|
| p_live baseline | 0.4264 | 0.1374 | 0.2923 |
| Monte Carlo alone | **0.3933** | **0.1314** | **0.2527** |
| Ensemble (walk-forward weight) | 0.4042 | 0.1336 | 0.2679 |

The weight picked by walk-forward settled on w = 1.0 (Monte Carlo only) in 80 of 91 game dates, so the live ensemble currently equals the Monte Carlo. The ensemble beats the baseline; Monte Carlo alone beats both. Caveats: one team's games only (COL), 91 scored games, the p_live coefficients used live were fit on all 121 games (in the backtest they were refit walk-forward), and historical pre-game probabilities come from the Monte Carlo at puck drop because no sealed picks exist for those games.

## Not modeled (no data source wired in)
- Empty-net goals as their own count (only the goalie-pull scenario probability; EN goals sit inside the late-game multipliers).
- Live power-play state (ESPN summary does not expose strength between whistles; pp=0 assumed).
- Hits, blocks, takeaways, giveaways, faceoffs, penalties: in-game pace only, no season rate.
