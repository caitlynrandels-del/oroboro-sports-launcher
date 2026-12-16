# Daily tally — SPECULATIVE MODELING ONLY

Not betting or financial advice. Cumulative hits / misses / accuracy / Brier for the daily
score-learn-seal loop. The frozen bookmark is a control and is never refit. Market moneylines
are a benchmark only (ESPN pickcenter, vig-removed) and are not a model input.

Updated 2026-12-16T07:55:33.600993-06:00.

## Cumulative

| slice | n | honest launcher | max-data stack | frozen bookmark | market (benchmark) | home-team baseline |
|---|---|---|---|---|---|---|
| **All** | 821 | 615-206 (0.7491), Brier 0.1605 | 616-205 (0.7503), Brier 0.1587 | 599-222 (0.7296), Brier 0.186 | 454-209 (0.6848), Brier 0.1902 | 558-263 (0.6797), Brier 0.299 |
| **nhl** | 102 | 65-37 (0.6373), Brier 0.2233 | 65-37 (0.6373), Brier 0.225 | 59-43 (0.5784), Brier 0.2425 | 67-35 (0.6569), Brier 0.2206 | 52-50 (0.5098), Brier 0.4902 |
| **nba** | 72 | 44-28 (0.6111), Brier 0.2374 | 43-29 (0.5972), Brier 0.2384 | 42-30 (0.5833), Brier 0.2547 | 45-27 (0.625), Brier 0.2264 | 34-38 (0.4722), Brier 0.5174 |
| **ncaam** | 647 | 506-141 (0.7821), Brier 0.142 | 508-139 (0.7852), Brier 0.1393 | 498-149 (0.7697), Brier 0.1695 | 342-147 (0.6994), Brier 0.1786 | 472-175 (0.7295), Brier 0.2446 |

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

### 2026-12-12 (Scored against the SHA-256 sealed pre-game file.)

n=123
- Honest: 91-32 (0.7398), Brier 0.1558
- Max-data: 96-27 (0.7805), Brier 0.158
- Bookmark: 90-33 (0.7317), Brier 0.1788
- Market: 67-36 (0.6505), Brier 0.1871
- Home: 79-44 (0.6423), Brier 0.2825

### 2026-12-13 (Scored against the SHA-256 sealed pre-game file.)

n=46
- Honest: 36-10 (0.7826), Brier 0.1547
- Max-data: 35-11 (0.7609), Brier 0.1516
- Bookmark: 37-9 (0.8043), Brier 0.1482
- Market: 24-10 (0.7059), Brier 0.1883
- Home: 35-11 (0.7609), Brier 0.2609
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-14 (Scored against the SHA-256 sealed pre-game file.)

n=32
- Honest: 21-11 (0.6562), Brier 0.188
- Max-data: 21-11 (0.6562), Brier 0.1836
- Bookmark: 20-12 (0.625), Brier 0.2349
- Market: 15-11 (0.5769), Brier 0.2309
- Home: 22-10 (0.6875), Brier 0.2891
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-15 (Scored against the SHA-256 sealed pre-game file.)

n=58
- Honest: 45-13 (0.7759), Brier 0.1184
- Max-data: 47-11 (0.8103), Brier 0.111
- Bookmark: 43-15 (0.7414), Brier 0.1425
- Market: 28-11 (0.7179), Brier 0.1706
- Home: 45-13 (0.7759), Brier 0.2328
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

Everything here is speculative modeling.
