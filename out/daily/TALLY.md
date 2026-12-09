# Daily tally — SPECULATIVE MODELING ONLY

Not betting or financial advice. Cumulative hits / misses / accuracy / Brier for the daily
score-learn-seal loop. The frozen bookmark is a control and is never refit. Market moneylines
are a benchmark only (ESPN pickcenter, vig-removed) and are not a model input.

Updated 2026-12-09T07:53:29.187019-06:00.

## Cumulative

| slice | n | honest launcher | max-data stack | frozen bookmark | market (benchmark) | home-team baseline |
|---|---|---|---|---|---|---|
| **All** | 441 | 330-111 (0.7483), Brier 0.1681 | 325-116 (0.737), Brier 0.1667 | 319-122 (0.7234), Brier 0.1989 | 261-111 (0.7016), Brier 0.1877 | 290-151 (0.6576), Brier 0.326 |
| **nhl** | 51 | 36-15 (0.7059), Brier 0.2128 | 36-15 (0.7059), Brier 0.2156 | 34-17 (0.6667), Brier 0.2211 | 37-14 (0.7255), Brier 0.2098 | 27-24 (0.5294), Brier 0.4706 |
| **nba** | 31 | 21-10 (0.6774), Brier 0.2225 | 20-11 (0.6452), Brier 0.2259 | 20-11 (0.6452), Brier 0.2143 | 21-10 (0.6774), Brier 0.2057 | 15-16 (0.4839), Brier 0.5161 |
| **ncaam** | 359 | 273-86 (0.7604), Brier 0.1571 | 269-90 (0.7493), Brier 0.1547 | 265-94 (0.7382), Brier 0.1945 | 203-87 (0.7), Brier 0.1818 | 248-111 (0.6908), Brier 0.289 |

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

Everything here is speculative modeling.
