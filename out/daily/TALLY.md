# Daily tally — SPECULATIVE MODELING ONLY

Not betting or financial advice. Cumulative hits / misses / accuracy / Brier for the daily
score-learn-seal loop. The frozen bookmark is a control and is never refit. Market moneylines
are a benchmark only (ESPN pickcenter, vig-removed) and are not a model input.

Updated 2027-01-02T07:51:23.766829-06:00.

## Cumulative

| slice | n | honest launcher | max-data stack | frozen bookmark | market (benchmark) | home-team baseline |
|---|---|---|---|---|---|---|
| **All** | 1683 | 1269-414 (0.754), Brier 0.158 | 1266-417 (0.7522), Brier 0.1557 | 1236-447 (0.7344), Brier 0.1773 | 935-402 (0.6993), Brier 0.1854 | 1158-525 (0.6881), Brier 0.2941 |
| **nhl** | 209 | 119-90 (0.5694), Brier 0.2388 | 119-90 (0.5694), Brier 0.2379 | 116-93 (0.555), Brier 0.2529 | 124-85 (0.5933), Brier 0.2339 | 116-93 (0.555), Brier 0.4462 |
| **nba** | 201 | 137-64 (0.6816), Brier 0.2113 | 134-67 (0.6667), Brier 0.2117 | 125-76 (0.6219), Brier 0.2336 | 136-65 (0.6766), Brier 0.2123 | 100-101 (0.4975), Brier 0.4988 |
| **ncaam** | 1273 | 1013-260 (0.7958), Brier 0.1364 | 1013-260 (0.7958), Brier 0.1334 | 995-278 (0.7816), Brier 0.156 | 675-252 (0.7282), Brier 0.1686 | 942-331 (0.74), Brier 0.2368 |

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

### 2026-12-16 (Scored against the SHA-256 sealed pre-game file.)

n=70
- Honest: 58-12 (0.8286), Brier 0.1372
- Max-data: 60-10 (0.8571), Brier 0.1258
- Bookmark: 55-15 (0.7857), Brier 0.1471
- Market: 43-11 (0.7963), Brier 0.1543
- Home: 53-17 (0.7571), Brier 0.2429
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-17 (Scored against the SHA-256 sealed pre-game file.)

n=29
- Honest: 21-8 (0.7241), Brier 0.152
- Max-data: 23-6 (0.7931), Brier 0.1442
- Bookmark: 23-6 (0.7931), Brier 0.1732
- Market: 14-8 (0.6364), Brier 0.1777
- Home: 22-7 (0.7586), Brier 0.2414
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-18 (Scored against the SHA-256 sealed pre-game file.)

n=61
- Honest: 44-17 (0.7213), Brier 0.1849
- Max-data: 42-19 (0.6885), Brier 0.177
- Bookmark: 45-16 (0.7377), Brier 0.1759
- Market: 35-14 (0.7143), Brier 0.1939
- Home: 37-24 (0.6066), Brier 0.3361
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-19 (Scored against the SHA-256 sealed pre-game file.)

n=102
- Honest: 69-33 (0.6765), Brier 0.205
- Max-data: 69-33 (0.6765), Brier 0.1945
- Bookmark: 69-33 (0.6765), Brier 0.2138
- Market: 60-32 (0.6522), Brier 0.2041
- Home: 58-44 (0.5686), Brier 0.3725
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-20 (Scored against the SHA-256 sealed pre-game file.)

n=55, skipped 1
- Honest: 40-15 (0.7273), Brier 0.1814
- Max-data: 38-17 (0.6909), Brier 0.1811
- Bookmark: 38-17 (0.6909), Brier 0.2163
- Market: 32-13 (0.7111), Brier 0.2055
- Home: 37-18 (0.6727), Brier 0.3045
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-21 (Scored against the SHA-256 sealed pre-game file.)

n=79, skipped 1
- Honest: 58-21 (0.7342), Brier 0.1503
- Max-data: 59-20 (0.7468), Brier 0.1515
- Bookmark: 56-23 (0.7089), Brier 0.1689
- Market: 36-16 (0.6923), Brier 0.1892
- Home: 60-19 (0.7595), Brier 0.212
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-22 (Scored against the SHA-256 sealed pre-game file.)

n=101
- Honest: 82-19 (0.8119), Brier 0.1082
- Max-data: 84-17 (0.8317), Brier 0.107
- Bookmark: 84-17 (0.8317), Brier 0.106
- Market: 61-17 (0.7821), Brier 0.1382
- Home: 85-16 (0.8416), Brier 0.1584

### 2026-12-23 (Scored against the SHA-256 sealed pre-game file.)

n=25
- Honest: 19-6 (0.76), Brier 0.1739
- Max-data: 18-7 (0.72), Brier 0.168
- Bookmark: 16-9 (0.64), Brier 0.1821
- Market: 16-8 (0.6667), Brier 0.1815
- Home: 11-14 (0.44), Brier 0.58
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-25 (Scored against the SHA-256 sealed pre-game file.)

n=5
- Honest: 3-2 (0.6), Brier 0.2486
- Max-data: 3-2 (0.6), Brier 0.2281
- Bookmark: 3-2 (0.6), Brier 0.2638
- Market: 4-1 (0.8), Brier 0.2053
- Home: 1-4 (0.2), Brier 0.8
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-26 (Scored against the SHA-256 sealed pre-game file.)

n=19
- Honest: 13-6 (0.6842), Brier 0.2235
- Max-data: 13-6 (0.6842), Brier 0.2203
- Bookmark: 12-7 (0.6316), Brier 0.2115
- Market: 13-6 (0.6842), Brier 0.2263
- Home: 14-5 (0.7368), Brier 0.2632
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-27 (Scored against the SHA-256 sealed pre-game file.)

n=23
- Honest: 14-9 (0.6087), Brier 0.1972
- Max-data: 13-10 (0.5652), Brier 0.1969
- Bookmark: 14-9 (0.6087), Brier 0.2385
- Market: 10-9 (0.5263), Brier 0.2545
- Home: 16-7 (0.6957), Brier 0.3043
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-28 (Scored against the SHA-256 sealed pre-game file.)

n=46, skipped 1
- Honest: 43-3 (0.9348), Brier 0.0601
- Max-data: 43-3 (0.9348), Brier 0.0521
- Bookmark: 43-3 (0.9348), Brier 0.047
- Market: 15-3 (0.8333), Brier 0.1201
- Home: 42-4 (0.913), Brier 0.087
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-29 (Scored against the SHA-256 sealed pre-game file.)

n=97
- Honest: 84-13 (0.866), Brier 0.1021
- Max-data: 82-15 (0.8454), Brier 0.1029
- Bookmark: 79-18 (0.8144), Brier 0.1222
- Market: 48-17 (0.7385), Brier 0.144
- Home: 79-18 (0.8144), Brier 0.1856
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-30 (Scored against the SHA-256 sealed pre-game file.)

n=62
- Honest: 45-17 (0.7258), Brier 0.1793
- Max-data: 44-18 (0.7097), Brier 0.2001
- Bookmark: 41-21 (0.6613), Brier 0.2317
- Market: 40-12 (0.7692), Brier 0.1717
- Home: 37-25 (0.5968), Brier 0.4032
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2026-12-31 (Scored against the SHA-256 sealed pre-game file.)

n=64
- Honest: 42-22 (0.6562), Brier 0.2148
- Max-data: 41-23 (0.6406), Brier 0.2018
- Bookmark: 43-21 (0.6719), Brier 0.2209
- Market: 38-19 (0.6667), Brier 0.2152
- Home: 33-31 (0.5156), Brier 0.4844
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

### 2027-01-01 (Scored against the SHA-256 sealed pre-game file.)

n=24
- Honest: 19-5 (0.7917), Brier 0.1395
- Max-data: 18-6 (0.75), Brier 0.1542
- Bookmark: 16-8 (0.6667), Brier 0.1662
- Market: 16-7 (0.6957), Brier 0.1782
- Home: 15-9 (0.625), Brier 0.375
- Live calibration: see `live_calibration` in tally.json (Brier by game-clock bucket).

Everything here is speculative modeling.
