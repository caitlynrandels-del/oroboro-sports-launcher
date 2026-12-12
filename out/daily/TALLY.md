# Daily tally — SPECULATIVE MODELING ONLY

Not betting or financial advice. Cumulative hits / misses / accuracy / Brier for the daily
score-learn-seal loop. The frozen bookmark is a control and is never refit. Market moneylines
are a benchmark only (ESPN pickcenter, vig-removed) and are not a model input.

Updated 2026-12-12T07:50:58.031404-06:00.

## Cumulative

| slice | n | honest launcher | max-data stack | frozen bookmark | market (benchmark) | home-team baseline |
|---|---|---|---|---|---|---|
| **All** | 562 | 422-140 (0.7509), Brier 0.1648 | 417-145 (0.742), Brier 0.1629 | 409-153 (0.7278), Brier 0.1924 | 320-141 (0.6941), Brier 0.1904 | 377-185 (0.6708), Brier 0.3132 |
| **nhl** | 69 | 49-20 (0.7101), Brier 0.212 | 48-21 (0.6957), Brier 0.214 | 46-23 (0.6667), Brier 0.216 | 49-20 (0.7101), Brier 0.2084 | 38-31 (0.5507), Brier 0.4493 |
| **nba** | 45 | 26-19 (0.5778), Brier 0.2484 | 26-19 (0.5778), Brier 0.2512 | 26-19 (0.5778), Brier 0.2555 | 28-17 (0.6222), Brier 0.2329 | 21-24 (0.4667), Brier 0.5167 |
| **ncaam** | 448 | 347-101 (0.7746), Brier 0.1491 | 343-105 (0.7656), Brier 0.1461 | 337-111 (0.7522), Brier 0.1825 | 243-104 (0.7003), Brier 0.1814 | 318-130 (0.7098), Brier 0.2718 |

## By day

### 2026-12-02 (Day 0 seed. These 85 games were scored after they ended (out/backtests/2026-12-02); they were not pre-sealed. Included so the running tally has a starting point.)

n=85
- Honest: 65-20 (0.7647), Brier 0.1661
- Max-data: 62-23 (0.7294), Brier 0.1645
- Bookmark: 61-24 (0.7176), Brier 0.2071
- Market: 51-23 (0.6892), Brier 0.1909
- Home: 56-29 (0.6588), Brier 0.3412

### 2026-12-03 (Scored against the SHA-256 sealed pre-game file.)

n=44
- Honest: 31-13 (0.7045), Brier 0.1941
- Max-data: 29-15 (0.6591), Brier 0.2011
- Bookmark: 29-15 (0.6591), Brier 0.2404
- Market: 21-16 (0.5676), Brier 0.2374
- Home: 26-18 (0.5909), Brier 0.4091
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-04 (Scored against the SHA-256 sealed pre-game file.)

n=27
- Honest: 22-5 (0.8148), Brier 0.155
- Max-data: 22-5 (0.8148), Brier 0.1571
- Bookmark: 19-8 (0.7037), Brier 0.2143
- Market: 15-8 (0.6522), Brier 0.1707
- Home: 16-11 (0.5926), Brier 0.3241
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-05 (Scored against the SHA-256 sealed pre-game file.)

n=135
- Honest: 97-38 (0.7185), Brier 0.1904
- Max-data: 96-39 (0.7111), Brier 0.1902
- Bookmark: 93-42 (0.6889), Brier 0.2289
- Market: 92-34 (0.7302), Brier 0.1967
- Home: 87-48 (0.6444), Brier 0.3278
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-06 (Scored against the SHA-256 sealed pre-game file.)

n=54
- Honest: 38-16 (0.7037), Brier 0.1877
- Max-data: 37-17 (0.6852), Brier 0.182
- Bookmark: 41-13 (0.7593), Brier 0.1981
- Market: 30-14 (0.6818), Brier 0.1967
- Home: 37-17 (0.6852), Brier 0.3194
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-07 (Scored against the SHA-256 sealed pre-game file.)

n=28
- Honest: 23-5 (0.8214), Brier 0.1191
- Max-data: 23-5 (0.8214), Brier 0.1161
- Bookmark: 22-6 (0.7857), Brier 0.128
- Market: 17-4 (0.8095), Brier 0.1366
- Home: 18-10 (0.6429), Brier 0.3571
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-08 (Scored against the SHA-256 sealed pre-game file.)

n=68
- Honest: 54-14 (0.7941), Brier 0.1195
- Max-data: 56-12 (0.8235), Brier 0.1134
- Bookmark: 54-14 (0.7941), Brier 0.1262
- Market: 35-12 (0.7447), Brier 0.1418
- Home: 50-18 (0.7353), Brier 0.2426
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-09 (Scored against the SHA-256 sealed pre-game file.)

n=56, skipped 1
- Honest: 48-8 (0.8571), Brier 0.1203
- Max-data: 47-9 (0.8393), Brier 0.1128
- Bookmark: 45-11 (0.8036), Brier 0.1288
- Market: 28-9 (0.7568), Brier 0.1827
- Home: 45-11 (0.8036), Brier 0.192
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-10 (Scored against the SHA-256 sealed pre-game file.)

n=43
- Honest: 26-17 (0.6047), Brier 0.2095
- Max-data: 27-16 (0.6279), Brier 0.2064
- Bookmark: 28-15 (0.6512), Brier 0.2101
- Market: 23-14 (0.6216), Brier 0.2274
- Home: 26-17 (0.6047), Brier 0.3953
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-11 (Scored against the SHA-256 sealed pre-game file.)

n=22
- Honest: 18-4 (0.8182), Brier 0.1231
- Max-data: 18-4 (0.8182), Brier 0.1281
- Bookmark: 17-5 (0.7727), Brier 0.1895
- Market: 8-7 (0.5333), Brier 0.1875
- Home: 16-6 (0.7273), Brier 0.2045
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

Everything here is speculative modeling.
