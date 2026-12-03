# NHL Dec 2, 2026 rerun — SPECULATIVE MODELING ONLY

Reran at 2026-12-03 09:16 AM America/Chicago after the official NHL API started responding. Not betting or financial advice. The original 85-game Dec 2 table is unchanged; this file is the NHL-only update with starting-goalie features.

## Did the NHL API work?

Yes, with a normal browser User-Agent. Earlier in the first scoring run, `urllib` without that header got HTTP 403 from `api-web.nhle.com`. This rerun:

* `https://api-web.nhle.com/v1/schedule/2026-12-02` — HTTP 200
* `https://api-web.nhle.com/v1/gamecenter/{2026020445,2026020446,2026020447}/boxscore` — HTTP 200, including the official `starter: true` flag
* `https://api.nhle.com/stats/rest/en/goalie/summary` and `.../team/summary` for 2026-27 game-level rows — HTTP 200, 939 goalie rows and 894 team rows through 2026-12-02 (6 goalie rows and 6 team rows on Dec 2)
* `statsapi.web.nhl.com` — TLS error; not used

Thursday Dec 3 (12 games) were all `gameState=FUT` as of this morning in America/Chicago. No Dec 3 finals were scored.

Historical goalie/shot features for every NHL game before Dec 2 were bit-identical after the refresh (0 cells changed of 14,842 pre-Dec 2 games), so adding Dec 2 official rows did not leak into earlier features.

## Starting goalies obtained

All six starters were identified (`gknown=1` on both sides of all three games; previously all six were `gknown=0` and save% was the 0.905 default). Pre-game `gsv` is the model's decaying career save% with a 600-shot 0.905 prior, using games through Dec 1 only. In-game saves below are from the boxscore and were **not** used as a feature for that night's prediction.

| game | score | away starter (pre-game gsv) | home starter (pre-game gsv) |
|---|---|---|---|
| TB @ MTL | TB 2-1 | Andrei Vasilevskiy, 22/23 in the game (gsv .913) | Jacob Fowler, 17/19 (gsv .908) |
| PIT @ STL | PIT 3-2 | Arturs Silovs, 20/22 (gsv .890) | Joel Hofer, 25/28 (gsv .910) |
| WPG @ UTA | UTA 6-5 SO | Stuart Skinner, 33/38, OT/SO loss (gsv .898) | Karel Vejmelka, 25/30 (gsv .897) |

None of the six was on a back-to-back start. Source detail: `nhl_dec2_goalies.json`.

## Before / after (the three models, NHL only, n=3)

The frozen bookmark and the honest launcher do not use starting-goalie features. Their NHL picks and probabilities are unchanged. Max-data was re-fit on day < 2026-12-02 with the new goalie features; hyperparameters stayed frozen.

| game | actual | bookmark | honest | max-data before (no goalie) | max-data after (with goalie) | Poisson MC (10,000 sims) |
|---|---|---|---|---|---|---|
| TB @ MTL | TB 2-1 | TB (.497) HIT | TB (.393) HIT | TB (.451) HIT | TB (.447) HIT | TB (.470) HIT; modal 3-2 TB, exp 3.04-2.90 |
| PIT @ STL | PIT 3-2 | STL (.746) MISS | STL (.548) MISS | STL (.549) MISS | STL (.552) MISS | STL (.561) MISS; modal 3-2 STL, exp 3.27-2.95 |
| WPG @ UTA | UTA 6-5 SO | WPG (.534) MISS | UTA (.507) HIT | UTA (.556) HIT | UTA (.555) HIT | UTA (.572) HIT; modal 3-2 UTA, exp 3.45-2.96 |

| model | hits-misses | accuracy | Brier |
|---|---|---|---|
| Frozen bookmark `hindsight-v1` (unchanged) | 1-2 | .3333 | .3633 |
| Honest launcher (unchanged) | 2-1 | .6667 | .2328 |
| Max-data stack, first run (no goalie) | 2-1 | .6667 | .2340 |
| Max-data stack, rerun (with goalies) | 2-1 | .6667 | .2344 |
| Poisson MC walk-forward (with goalies) | 2-1 | .6667 | .2393 |

No pick flipped when goalie features were added. The three max-data home probabilities moved by less than half a percentage point. n=3 is too small to read anything into that. The missed game is still PIT at STL (all models favored St. Louis; Joel Hofer's pre-game gsv was the stronger of that pair).

A bookmark-tilted simulator (intensities bent to the frozen bookmark's p_home, then simulated) is in the CSV for completeness. On TB @ MTL the bookmark itself was a coin flip (p_home .497); 10,000 sims landed at .501 and flipped the label. That is Monte Carlo noise around a coin flip, not a new result.

## Files

`dec2_2026_nhl_rerun.csv`, `nhl_rerun_metrics.json`, `nhl_dec2_goalies.json`, `code/rerun_nhl.py`. The original 85-game `dec2_2026_games.csv` is the first-run record and was not overwritten.

Everything here is speculative modeling.
