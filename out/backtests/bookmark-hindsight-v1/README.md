# Bookmark hindsight-v1 — frozen run through the standard tests

**Speculative modeling only. Frozen = bookmark files in `out/bookmarks/hindsight-v1/` (hashes verified before every run; no refit).** The full-history variant was fit on every game below, so **all of its numbers are in-sample** and not predictive. The fit-through-Oct31 variant is genuinely unseen only on **Nov 2026 + Dec 1 2026**; its earlier-than-Nov numbers are in-sample. Baselines (honest launcher, max-data combined, Elo) are walk-forward / held-out honest. 'Oracle always-pick-winner' = 100% by definition (knowing the result), shown only as the trivial ceiling; realistic ceilings (NHL ~64.5%, NBA ~73%, NCAAM ~76.5%, estimates) are in `../max-data/ceiling_estimate.json`.

## Dec 1 2026 slate — accuracy / Brier
_FULL: in-sample · Oct31: UNSEEN_

| sport | n | frozen FULL (in-sample) | frozen Oct31 | honest launcher | max-data combined | Elo (max-data) |
|---|---|---|---|---|---|---|
| all | 82 | 98.8% / 0.046 | 57.3% / 0.240 | 68.3% / 0.168 | 75.6% / 0.160 | 70.7% / 0.176 |
| nhl | 9 | 100.0% / 0.091 | 66.7% / 0.196 | 66.7% / 0.223 | 77.8% / 0.210 | 66.7% / 0.204 |
| nba | 8 | 87.5% / 0.177 | 25.0% / 0.491 | 25.0% / 0.340 | 37.5% / 0.356 | 37.5% / 0.348 |
| ncaam | 65 | 100.0% / 0.023 | 60.0% / 0.216 | 73.9% / 0.140 | 80.0% / 0.129 | 75.4% / 0.151 |

## Nov 2026 + Dec 1 2026 — accuracy / Brier
_FULL: in-sample · Oct31: UNSEEN_

| sport | n | frozen FULL (in-sample) | frozen Oct31 | honest launcher | max-data combined | Elo (max-data) |
|---|---|---|---|---|---|---|
| all | 2151 | 82.8% / 0.113 | 60.5% / 0.238 | 74.9% / 0.157 | 75.6% / 0.152 | 74.5% / 0.169 |
| nhl | 218 | 66.1% / 0.213 | 52.8% / 0.253 | 55.5% / 0.245 | 52.3% / 0.242 | 54.1% / 0.245 |
| nba | 223 | 74.0% / 0.175 | 64.6% / 0.238 | 65.5% / 0.217 | 65.0% / 0.217 | 65.9% / 0.218 |
| ncaam | 1710 | 86.1% / 0.093 | 61.0% / 0.236 | 78.6% / 0.139 | 80.0% / 0.132 | 78.2% / 0.152 |

## Walk-forward period Nov 2024 – Oct 2026 — accuracy / Brier
_FULL & Oct31: both IN-SAMPLE (fit saw these games); baselines honest_

| sport | n | frozen FULL (in-sample) | frozen Oct31 | honest launcher | max-data combined | Elo (max-data) |
|---|---|---|---|---|---|---|
| all | 18106 | 72.5% / 0.171 | 73.9% / 0.163 | 69.7% / 0.190 | 70.3% / 0.186 | 69.6% / 0.192 |
| nhl | 2859 | 59.2% / 0.234 | 60.2% / 0.230 | 55.8% / 0.244 | 56.8% / 0.242 | 56.5% / 0.242 |
| nba | 2655 | 68.3% / 0.198 | 69.2% / 0.191 | 66.5% / 0.209 | 67.0% / 0.207 | 66.8% / 0.209 |
| ncaam | 12592 | 76.4% / 0.151 | 78.0% / 0.142 | 73.5% / 0.173 | 74.0% / 0.168 | 73.2% / 0.177 |

## Full Nov 2024 – Dec 1 2026 — accuracy / Brier
_FULL: in-sample · Oct31: in-sample through Oct, unseen after_

| sport | n | frozen FULL (in-sample) | frozen Oct31 | honest launcher | max-data combined | Elo (max-data) |
|---|---|---|---|---|---|---|
| all | 20257 | 73.6% / 0.165 | 72.5% / 0.171 | 70.2% / 0.186 | 70.8% / 0.182 | 70.1% / 0.190 |
| nhl | 3077 | 59.7% / 0.233 | 59.7% / 0.232 | 55.8% / 0.244 | 56.5% / 0.242 | 56.3% / 0.243 |
| nba | 2878 | 68.8% / 0.196 | 68.9% / 0.194 | 66.4% / 0.209 | 66.9% / 0.208 | 66.8% / 0.210 |
| ncaam | 14302 | 77.6% / 0.144 | 75.9% / 0.153 | 74.1% / 0.169 | 74.7% / 0.164 | 73.8% / 0.174 |

Max-data/Elo rows exclude 8 NHL games (Sep 29-30 2026) outside its data window.

## 100% zones (zero misses; 95% upper bound = 3/n)
| model | sport | threshold | games in zone (all) | of which unseen | 95% max miss rate |
|---|---|---|---|---|---|
| frozen_full_history | nhl | ≥0.92 | 26 | 0 | 0.1154 |
| frozen_full_history | nba | ≥0.97 | 79 | 0 | 0.038 |
| frozen_full_history | ncaam | none (a miss exists at every threshold up to .999) | | | |
| frozen_fit_through_Oct31 | nhl | ≥0.96 | 14 | 2 | 0.2143 |
| frozen_fit_through_Oct31 | nba | ≥0.998 | 8 | 3 | 0.375 |
| frozen_fit_through_Oct31 | ncaam | ≥0.999 | 942 | 2 | 0.0032 |
| honest_launcher | nhl | ≥0.81 | 2 | 0 | 1.5 |
| honest_launcher | nba | ≥0.93 | 14 | 1 | 0.2143 |
| honest_launcher | ncaam | ≥0.98 | 644 | 174 | 0.0047 |

The frozen models' zones are mostly **in-sample** (the fit saw those games); 'unseen' counts show how few Nov/Dec games sit in them (≤3 for NHL/NBA, ≤10 for NCAAM) — too few to call a real zone. Unseen-only zones (zero misses among unseen games only) are in `zones_100pct.json`; those are tiny samples.

## Disguised replay (Oct31 frozen variant, Nov+Dec 1 games) — replay accuracy is LEAKED / in-sample
First pass = sealed before reveal, with the online learner updating only on earlier nights (genuine).

| sport | static frozen | online first pass | replay disguised | disguised, layer only | replay identity kept | identity memory only |
|---|---|---|---|---|---|---|
| all | 60.5% / 0.238 | 70.7% / 0.191 | 86.3% / 0.100 | 75.4% / 0.165 | 97.9% / 0.039 | 97.4% / 0.074 |
| nhl | 52.8% / 0.253 | 51.4% / 0.260 | 93.6% / 0.105 | 62.8% / 0.225 | 100.0% / 0.037 | 94.5% / 0.091 |
| nba | 64.6% / 0.238 | 62.3% / 0.249 | 84.8% / 0.104 | 68.2% / 0.221 | 99.1% / 0.041 | 89.2% / 0.088 |
| ncaam | 61.0% / 0.236 | 74.2% / 0.175 | 85.6% / 0.099 | 78.0% / 0.150 | 97.4% / 0.039 | 98.8% / 0.071 |

| sport | variant | mean shift toward actual | miss→hit | hit→miss |
|---|---|---|---|---|
| all | disguised | +0.106 | 344 | 7 |
| all | layer only | +0.029 | 166 | 64 |
| all | identity kept | +0.201 | 585 | 0 |
| all | identity only | +0.098 | 586 | 11 |
| nhl | disguised | +0.174 | 92 | 0 |
| nhl | layer only | +0.031 | 29 | 4 |
| nhl | identity kept | +0.297 | 106 | 0 |
| nhl | identity only | +0.200 | 97 | 3 |
| nba | disguised | +0.140 | 50 | 0 |
| nba | layer only | +0.024 | 15 | 2 |
| nba | identity kept | +0.235 | 82 | 0 |
| nba | identity only | +0.160 | 60 | 0 |
| ncaam | disguised | +0.093 | 202 | 7 |
| ncaam | layer only | +0.030 | 122 | 58 |
| ncaam | identity kept | +0.184 | 397 | 0 |
| ncaam | identity only | +0.076 | 429 | 8 |

## Games after Dec 1 2026
As of run time (Dec 2 2026 ~4:55 PM America/Chicago) only 3 NCAAM games on Dec 2 are final (NHL/NBA: none). Scoring the frozen bookmark needs its upstream inputs (sealed launcher p, season table, jars) regenerated for those games, which the frozen pipeline can't do without re-running the walk-forward; **not scored** — recommended to score them tomorrow once the nightly pipeline has run.

Files: `metrics.json`, `zones_100pct.json`, `replay_test.json`, `replay_games.csv`, `dec1_2026_frozen.csv`, `bm_test.py`.