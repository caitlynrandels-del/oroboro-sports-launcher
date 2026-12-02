# MAX-DATA honest model — speculative modeling only

Request 2026-12-02: "aligning the model with all the data… it knows what's going to happen because it has analyzed all of the data." This run tests that honestly: every prediction is point-in-time (only earlier games), sealed in a SHA-256 hash chain before scoring, hyper-parameters picked with data through **Oct 31 2026 only**, then scored on **Nov 2026 + Dec 1 2026 held out**. Prior runs (`../2026-12-01/`, `../hindsight-fit/`) are untouched.

Sealed chain head: `3ea53f9f91d8b5d7bfa8fc0d4489a163420494b084ccbd7e216b9c712a51f480` (20249 games, 527 days; sealed 2026-12-02T16:01:19.458140-06:00 America/Chicago). `score_md.py` re-verifies the chain before scoring.

## Data added
| source | what | coverage |
|---|---|---|
| ESPN public scoreboards | results, venue city/state, neutral site, conference game | 2015-16 → Dec 1 2026: NHL 14,842 · NBA 14,287 · NCAAM 66,752 games (was 2023-24+) |
| api.nhle.com stats REST | per-game goalie rows (starter, saves, shots) + team rows (shots for/against, PP%, PK%) | 2015-16 → 2026-27; starter matched for 99.8% of team-games |
| ESPN game summaries | NBA box scores: player minutes / DNP → rotation minutes missing vs each player's recent typical minutes | 14,254 NBA games (99.8%; 33 summaries failed) |
| hand-entered geography (`geo.py`) | arena coordinates (NBA/NHL), state centroids (NCAAM), altitude | travel km since last game, timezone shift, altitude, distance from home |
| derived | rest days, back-to-back, games in last 4/7 days, road-trip length, season-to-date win%/margin, last-10 margin, EWM margin, home/road split, playoff flag | all sports |
| ESPN pickcenter moneylines | **benchmark only, never a model input** | held-out games: NHL 218/218, NBA 223/223, NCAAM 1,256/1,710 |

**Could not add / limits:** stats.nba.com (timed out from this machine — used ESPN box scores instead); coaching changes (no clean point-in-time public feed — not included); historical injury reports (ESPN's injury field is current-only, so NBA availability is a *who-actually-played* proxy, known at tip-off via inactive lists); NHL skater-level stats (team-level shots/PP/PK only); NCAAM player data (not fetched); NCAAM travel is coarse (state centroids). The NHL starting goalie and NBA lineup are 'known at start' information, not forecasts of them. 8 NHL games from Sep 29-30 2026 are outside the fetched window (the page falls back to the honest launcher for those).

## Models
honest launcher (sealed, Oasis-weighted) · plain launcher (sealed) · old Elo (sealed) · jars (sealed) · **Elo (max-data)**: MOV Elo tuned on ≤Oct 31 2026 · **GBM**: sklearn HistGradientBoosting on ~36-51 point-in-time features, retrained monthly on all earlier games since 2015, config chosen on Nov 2025-Oct 2026 validation · **stack**: per-sport logistic regression over the logits of launcher, plain, jars, Elo(md), GBM, trained only on earlier months (held-out stack trained through Oct 31).

## Held-out: Nov 2026 + Dec 1 2026 (accuracy / Brier / log loss)
| sport | n | honest launcher | Elo (old) | Elo (max-data) | GBM | **stack (max-data)** | market moneyline* |
|---|---|---|---|---|---|---|---|
| all | 2151 | 74.9% / 0.157 / 0.467 | 72.9% / 0.188 / 0.558 | 74.5% / 0.169 / 0.505 | 75.4% / 0.156 / 0.462 | **75.6% / 0.152 / 0.448** | 70.3% / 0.177 (n=1697) |
| nhl | 218 | 55.5% / 0.245 / 0.682 | 52.3% / 0.251 / 0.695 | 54.1% / 0.245 / 0.683 | 54.1% / 0.240 / 0.673 | **52.3% / 0.242 / 0.677** | 60.1% / 0.236 (n=218) |
| nba | 223 | 65.5% / 0.217 / 0.624 | 64.1% / 0.230 / 0.653 | 65.9% / 0.218 / 0.625 | 66.4% / 0.219 / 0.627 | **65.0% / 0.217 / 0.623** | 66.4% / 0.209 (n=223) |
| ncaam | 1710 | 78.6% / 0.139 / 0.419 | 76.7% / 0.174 / 0.528 | 78.2% / 0.152 / 0.467 | 79.4% / 0.137 / 0.413 | **80.0% / 0.132 / 0.396** | 72.8% / 0.161 (n=1256) |

*Market only covers 1,256 of 1,710 NCAAM games (the harder ones): on those same games stack 72.9% / .178 vs market 72.8% / .161 — the market is better calibrated.

## Full walk-forward Nov 2024 → Dec 1 2026
| sport | n | honest launcher | Elo (max-data) | GBM | stack |
|---|---|---|---|---|---|
| all | 20249 | 70.3% / 0.186 / 0.544 | 70.1% / 0.190 / 0.556 | 70.8% / 0.183 / 0.536 | 70.8% / 0.182 / 0.532 |
| nhl | 3069 | 55.8% / 0.244 / 0.681 | 56.3% / 0.243 / 0.678 | 56.0% / 0.242 / 0.676 | 56.5% / 0.242 / 0.677 |
| nba | 2878 | 66.4% / 0.209 / 0.606 | 66.8% / 0.210 / 0.607 | 67.9% / 0.209 / 0.604 | 66.9% / 0.208 / 0.603 |
| ncaam | 14302 | 74.1% / 0.169 / 0.502 | 73.8% / 0.174 / 0.520 | 74.6% / 0.166 / 0.492 | 74.7% / 0.164 / 0.487 |

## Dec 1 2026 (held out)
| sport | n | honest launcher hits | stack hits | stack Brier |
|---|---|---|---|---|
| all | 82 | 56 | 62 | 0.160 |
| nhl | 9 | 6 | 7 | 0.210 |
| nba | 8 | 2 | 3 | 0.356 |
| ncaam | 65 | 48 | 52 | 0.129 |

Per-game picks: `dec1_2026_maxdata.csv`.

## Realistic ceiling (estimates)
| sport | luck-vs-skill ceiling (our data, W&I method) | published | market on held-out | stack on held-out |
|---|---|---|---|---|
| nhl | 64.5% (luck share 0.71) | ~62% (Weissbock & Inkpen 2014) | 60.1% | 52.3% |
| nba | 73.0% (luck share 0.54) | — | 66.4% | 65.0% |
| ncaam | 76.5% (luck share 0.47) | — | 72.8% | 80.0% |

Method: Weissbock & Inkpen, *Combining Textual Pre-game Reports and Statistical Data for Predicting Success in the NHL* (Canadian AI 2014, https://www.site.uottawa.ca/~diana/publications/josh_CanAI2014_84360251.pdf) — find the share of games that behave like coin flips by matching simulated vs observed spread of team win%; ceiling = skill + luck/2. Re-run here on our 2015-16→2025-26 regular seasons (`ceiling.py`). NCAAM's figure is weak (schedules are very unequal; November is full of mismatches, which is why held-out NCAAM exceeds it). **No version of this data supports 'knows what's going to happen' — roughly 1 in 3 NHL games and 1 in 4 NBA games are unpredictable from pre-game information.**

## '100% zones' (zero misses so far) — not certainty
Smallest confidence threshold where the model had **zero misses** in both the held-out and the walk-forward period. Rule of three: with n games and 0 misses, the true miss rate could still be up to 3/n (95%).
| sport | model | threshold | held-out games | walk-forward games | 95% max miss rate |
|---|---|---|---|---|---|
| nhl | stack_maxdata | ≥0.77 | 0 | 3 | too few games to bound |
| nhl | honest_launcher | ≥0.81 | 0 | 2 | too few games to bound |
| nba | stack_maxdata | ≥0.92 | 2 | 15 | 0.1765 |
| nba | honest_launcher | ≥0.93 | 1 | 13 | 0.2143 |
| ncaam | stack_maxdata | ≥0.994 | 6 | 130 | 0.0221 |
| ncaam | honest_launcher | ≥0.98 | 174 | 470 | 0.0047 |

NHL zones are a handful of games (no real 100% zone). The honest launcher's NCAAM ≥0.98 zone (644 games, 0 misses) is the only large one; full tables in `zones_100pct.json`.

## Disguised replay test (held-out games) — replay accuracy is IN-SAMPLE / LEAKED, not skill
Each night: first-pass predictions sealed (chain head `0d25245b875dda9e9b060185b787e6677385052af0d36d6e3980b22f051bf25d`) → results revealed → learners update (online logistic layer on features, feature-fingerprint jar, team-pair jar, post-game Elo) → the same games fed again: **disguised** (random new team IDs, shuffled date/venue/game id, identical pre-game features) and **identity kept**.

| sport | static stack (sealed) | online first pass (sealed) | replay disguised | disguised, smooth layer only | replay identity kept | identity memory only |
|---|---|---|---|---|---|---|
| all | 75.6% / 0.152 | 72.1% / 0.186 | 94.5% / 0.052 | 83.8% / 0.117 | 99.9% / 0.022 | 95.8% / 0.062 |
| nhl | 52.3% / 0.242 | 50.0% / 0.293 | 98.6% / 0.058 | 83.9% / 0.130 | 100.0% / 0.027 | 99.1% / 0.107 |
| nba | 65.0% / 0.217 | 64.1% / 0.250 | 96.9% / 0.055 | 81.6% / 0.124 | 99.6% / 0.027 | 92.8% / 0.096 |
| ncaam | 80.0% / 0.132 | 75.9% / 0.164 | 93.7% / 0.051 | 84.1% / 0.114 | 99.9% / 0.021 | 95.8% / 0.052 |

| sport | variant | mean shift toward actual | miss→hit | hit→miss |
|---|---|---|---|---|
| all | disguised | +0.154 | 508 | 25 |
| all | disguised, layer only | +0.077 | 349 | 96 |
| all | identity kept | +0.209 | 598 | 0 |
| all | identity only | +0.120 | 517 | 6 |
| nhl | disguised | +0.279 | 106 | 0 |
| nhl | disguised, layer only | +0.176 | 81 | 7 |
| nhl | identity kept | +0.348 | 109 | 0 |
| nhl | identity only | +0.166 | 107 | 0 |
| nba | disguised | +0.225 | 74 | 1 |
| nba | disguised, layer only | +0.130 | 49 | 10 |
| nba | identity kept | +0.285 | 79 | 0 |
| nba | identity only | +0.139 | 65 | 1 |
| ncaam | disguised | +0.128 | 328 | 24 |
| ncaam | disguised, layer only | +0.058 | 219 | 79 |
| ncaam | identity kept | +0.182 | 410 | 0 |
| ncaam | identity only | +0.112 | 345 | 5 |

Reading: once it has seen the answer, it 'gets' 94-100% of the same games, even disguised — because the feature fingerprint is the same game. That is memorisation of the answer, not foresight. The honest number is the **sealed online first pass**, and chasing each night's results made it *worse* than the static model (72.1% vs 75.6%, Brier .186 vs .152).

## Files
`sealed_parts/sealed_predictions_maxdata.part1-N.jsonl` (the sealed file split into <1.8 MB parts for upload; concatenate in order to verify the chain), `commit_log_maxdata.json`, `metrics.json`, `zones_100pct.json`, `ceiling_estimate.json`, `replay_test.json`, `replay_games.csv`, `dec1_2026_maxdata.csv`, `hp_*.json` (tuned settings), `node_graph_with_maxdata.json`, `code/`. Interactive: `launcher/nodes.html` → **Load max-data (honest, held-out)** (Dec 1: 62/82, Brier .160).
