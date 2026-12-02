# NHL Monte Carlo simulator (10,000 sims per game) — speculative modeling only

**What was built.** The earlier 'NHL 27-style' engine (`sim/oroboro_engine.py`, `src/v2.js`) replays games that already happened through a diffusion/Oasis-gate model; it has no predictive game simulation to port. So this is a **new predictive simulator** (`code/sim_nhl.py`) that reuses that engine's Oasis salience definitions for goal moments. Per game: Poisson goal intensities for each team (log-linear regression on the max-data point-in-time features: Elo(md) gap, season/L10/EWM goal margins, **starting-goalie save%** (known at puck drop), shots for/against, PP%/PK%, rest, back-to-back, travel, time zones, altitude, home ice), refit monthly on strictly earlier games; 3 periods; ties go to a 3-on-3 OT intensity (assumed so ~55% of OT games end there) then a shootout coin flip; winner of OT/SO gets +1 to the final score. 10,000 simulated games per real game give win probability, OT/SO probability, score distribution and modal score. Ridge strength alpha was picked on Nov 2025–Oct 2026 validation (grid edge 1.0 chosen — differences were tiny).

A **bookmark preset** keeps the simulator's total goal intensity but tilts the home/away split until the simulated win probability equals the hindsight-v1 bookmark probability. The full-history bookmark has seen every game ⇒ **in-sample, not predictive**. The Oct31 bookmark is unseen only for Nov 2026 + Dec 1.

## NHL results (accuracy / Brier)
_Unseen = only the held-out fit rows for Nov+Dec 1; walk-forward rows are honest for 'sim walk-forward', honest launcher, max-data, Elo; bookmark rows are in-sample except where stated._

### Dec 1 2026 (9 games)
| model | acc / Brier |
|---|---|
| sim walk-forward (honest) | 66.7% / 0.209 |
| sim fit-thru-Oct31 (unseen Nov+) | 66.7% / 0.210 |
| sim + bookmark (IN-SAMPLE) | 100.0% / 0.090 |
| sim + bookmark Oct31 | 55.6% / 0.198 |
| honest launcher | 66.7% / 0.223 |
| max-data combined | 77.8% / 0.210 |
| bookmark full (IN-SAMPLE) | 100.0% / 0.091 |
| bookmark Oct31 | 66.7% / 0.196 |
| Elo (max-data) | 66.7% / 0.204 |
| NHL ceiling estimate | ≈64.5% |

### Held-out Nov 2026 + Dec 1 (218 games)
| model | acc / Brier |
|---|---|
| sim walk-forward (honest) | 57.3% / 0.241 |
| sim fit-thru-Oct31 (unseen Nov+) | 58.7% / 0.242 |
| sim + bookmark (IN-SAMPLE) | 65.6% / 0.212 |
| sim + bookmark Oct31 | 51.8% / 0.253 |
| honest launcher | 55.5% / 0.245 |
| max-data combined | 52.3% / 0.242 |
| bookmark full (IN-SAMPLE) | 66.1% / 0.213 |
| bookmark Oct31 | 52.8% / 0.253 |
| Elo (max-data) | 54.1% / 0.245 |
| NHL ceiling estimate | ≈64.5% |

### Walk-forward Nov 2024 – Oct 2026 (2,851)
| model | acc / Brier |
|---|---|
| sim walk-forward (honest) | 57.0% / 0.239 |
| sim fit-thru-Oct31 (unseen Nov+) | — |
| sim + bookmark (IN-SAMPLE) | 59.4% / 0.234 |
| sim + bookmark Oct31 | — |
| honest launcher | 55.8% / 0.244 |
| max-data combined | 56.8% / 0.242 |
| bookmark full (IN-SAMPLE) | 59.3% / 0.234 |
| bookmark Oct31 | 60.2% / 0.230 |
| Elo (max-data) | 56.5% / 0.242 |
| NHL ceiling estimate | ≈64.5% |

### All Nov 2024 – Dec 1 2026 (3,069)
| model | acc / Brier |
|---|---|
| sim walk-forward (honest) | 57.0% / 0.240 |
| sim fit-thru-Oct31 (unseen Nov+) | 58.7% / 0.242 |
| sim + bookmark (IN-SAMPLE) | 59.8% / 0.233 |
| sim + bookmark Oct31 | 51.8% / 0.253 |
| honest launcher | 55.8% / 0.244 |
| max-data combined | 56.5% / 0.242 |
| bookmark full (IN-SAMPLE) | 59.8% / 0.232 |
| bookmark Oct31 | 59.7% / 0.232 |
| Elo (max-data) | 56.3% / 0.243 |
| NHL ceiling estimate | ≈64.5% |

**Read:** the honest simulator (57.0% walk-forward, 57.3–58.7% held-out) edges the honest launcher (55.8% / 55.5%) and max-data (56.5% / 52.3%), but stays under the ~64.5% ceiling estimate, and is nowhere near 'more than accurate'. The only higher numbers are in-sample bookmark ones.

## Exact score
| slice | sim modal-score hit | best fixed score hit (always same score) | winner right given modal score | sim total goals vs actual | OT/SO rate sim vs actual |
|---|---|---|---|---|---|
| dec1_2026 | 0.0% (avg modal prob 8.0%) | 22.2% (3-6) | 55.6% | 6.113 vs 6.556 | 16.1% vs 33.3% |
| heldout_nov2026_dec1 | 7.3% (avg modal prob 7.9%) | 7.3% (2-3) | 56.9% | 6.122 vs 6.307 | 16.2% vs 20.2% |
| walkforward_nov2024_oct2026 | 7.8% (avg modal prob 8.1%) | 7.3% (3-2) | 56.5% | 6.049 vs 6.159 | 16.4% vs 23.1% |
| all_nov2024_dec1_2026 | 7.7% (avg modal prob 8.1%) | 7.2% (3-2) | 56.6% | 6.054 vs 6.169 | 16.4% vs 22.9% |

Exact scores are essentially a lottery: the most likely score has ≈8% probability even by the model's own numbers, and it hits ≈7.7% of the time — barely above guessing 3-2. The simulator under-produces overtimes (16% vs ~23% actual) and slightly under-estimates goals.

## '100% zones' (NHL)
- **sim_walkforward**: first zero-miss threshold {'t': 0.79, 'n': 3, 'miss': 0, 'n_unseen': 1, 'miss_unseen': 0} (max confidence anywhere 0.807). Samples are a handful of games — no real zone.
- **sim_fit_through_Oct31**: first zero-miss threshold {'t': 0.75, 'n': 5, 'miss': 0, 'n_unseen': 5, 'miss_unseen': 0} (max confidence anywhere 0.798). Samples are a handful of games — no real zone.
- **sim_bookmark_IN_SAMPLE**: first zero-miss threshold {'t': 0.92, 'n': 27, 'miss': 0, 'n_unseen': 0, 'miss_unseen': 0} (max confidence anywhere 0.993). Samples are a handful of games — no real zone.

## Presence comparison (subfolder `presence/`, no message text, no sensitive repos)
**Presence cannot causally affect game outcomes. This only checks whether anything lines up.**

- **2026-10-28 NJD @ COL (COL 5-2), Ball Arena** — repo docs oroboro-os/docs/Avalanche_Devils_Seating_Nodes_Overlays.md record two seat nodes 'from two ticket orders' (Sec 140 row 12 seat 4; Sec 342 row 6 seat 7) and a Nov 17 'Avalanche 10/28 experience' entry; the Nov 23 chat shows highlights were reviewed. Docs say values are synthetic/derived. No message timestamps from that evening exist in the Pip Window chat. _Strength: tickets/seat records only — attendance not independently confirmed; no timing data._
- **2026-11-28 SJS @ COL (COL 6-3), Ball Arena** — Pip Window chat: 21 of her turns inside the 7:09-9:46 PM MT game window; 'Sharks just scored. Acknowledged' at 9:23:12 PM MT; she asked at 11:05 PM for the game times to be cross-referenced ('tonight's avalanche game at ball arena'). _Strength: her activity during the game is documented; whether she was in the arena or watching on a screen is not stated in any file._
- **other** — Searched /workspace, oroboro-repos, chat-export (redacted chat), launcher-only-rerun etc. for ball arena/seat/ticket/watching phrases (case, medical and peterson repos excluded). No other games, venues or screen-watching evidence found. _Strength: none._

**2026-10-28 NJ @ COL** (actual COL 5-2): simulator (honest, pre-game) COL win 57.0%, OT/SO 16.1%, λ 3.234-2.866, modal score 3-2 (COL-NJ) (7.7%), expected total 6.26 vs actual 7. Other models' COL win prob: launcher 0.6873, max-data 0.6158, bookmark(in-sample) 0.5029, Elo 0.6247. Winner right for every model; exact score missed. Actual goal Oasis salience mean 0.594 vs simulated mean 0.582 (gate share simulated commit 0.276).

**2026-11-28 SJ @ COL** (actual COL 6-3): simulator (honest, pre-game) COL win 73.4%, OT/SO 14.2%, λ 3.85-2.308, modal score 3-2 (COL-SJ) (7.6%), expected total 6.31 vs actual 9. Other models' COL win prob: launcher 0.7151, max-data 0.7091, bookmark(in-sample) 0.8341, Elo 0.7349. Winner right for every model; exact score missed. Actual goal Oasis salience mean 0.594 vs simulated mean 0.573 (gate share simulated commit 0.255).

**Nov 28 message timing** (exact stamps; text not published): 21 of her chat turns fell inside the 7:09–9:46 PM game window (14 during live play, 7 in intermissions; live play is 75% of the window). Mean distance to the nearest goal 6.78 min vs 7.48 min if timed at random (permutation p=0.318); 11 messages within 5 min of a goal vs 10.0 expected (p=0.413). **No clustering around goals or high-salience moments is detectable** (and the chat was mostly about GitHub/launcher work, not the game). The 'Sharks just scored. Acknowledged' message (9:23:12 PM MT) came 35 s before the interpolated time of Will Smith's goal — consistent with the estimate's ±1 min error, and Oasis salience of that goal was the lowest-but-one of the game (0.448).

**Models on the two games vs everyone else:** all five models picked COL (home) correctly in both games (2/2 each) vs 55.7–59.7% on the other 3,067 games — n=2, no power, both were COL home wins with COL favoured, so this says nothing about presence.

Not done: NBA/NCAAM possession sim (skipped). Files: `metrics.json`, `dec1_2026_sim.csv`, `sim_all_nhl_games.csv`, `presence/presence_comparison.json`, `node_graph_with_simulator.json`, `code/`. Interactive: `launcher/nodes.html` → **Load simulator (NHL, honest)** (Dec 1: 61/82, Brier .160; NHL games only, other sports use max-data).