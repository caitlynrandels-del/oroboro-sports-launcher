# Dec 2, 2026 backtest — SPECULATIVE MODELING ONLY

Scored 2026-12-03 09:08:01 UTC-06:00 (America/Chicago). Not betting or financial advice. A one-off check of three already-built models on a night of games they had not been fit to.

## Slate
Source: ESPN scoreboard API, `dates=20261202` (US Eastern date; this slate is also Dec 2 in America/Chicago; latest tip 9:30 PM CT). Regular season + postseason finals only; preseason excluded. NCAAM is D1 (`groups=50`).

**85 completed games scored:** 3 NHL, 11 NBA, 71 NCAAM. **0 skipped** on the Dec 2 slate (every listed game was `STATUS_FINAL` with a winner). Thursday Dec 3 scheduled games were not scored.

## NHL rerun (starting goalies, later the same morning)

The first run could not reach the official NHL API (HTTP 403). A rerun at about 9:16 AM America/Chicago, with a normal browser User-Agent, got HTTP 200 from `api-web.nhle.com` and `api.nhle.com/stats/rest`. All six starting goalies for the three Dec 2 games were obtained. Full write-up: [nhl_rerun.md](nhl_rerun.md).

The frozen bookmark and the honest launcher do not use goalie features, so their NHL record is unchanged (bookmark 1-2, honest 2-1). Max-data with real goalie features also stayed **2-1**; no pick flipped (home probabilities moved by < 0.5 pp). A Poisson Monte Carlo simulator (10,000 sims/game, intensities trained on day < 2026-12-02) went 2-1 on the same three games, missing PIT @ STL like the other models. Thursday Dec 3's 12 NHL games were still scheduled (`FUT`) and were not scored.

## Models (no peeking at Dec 2 results while predicting)
1. **Frozen bookmark `hindsight-v1`** — node-graph weights and team offsets from `out/bookmarks/hindsight-v1/fitted_params.json` (SHA-256 verified; not refit). Features for Dec 2 are causal, with one important exception called out: the original in-sample N (novelty) feature used the game's own result, and the fitted Oasis weight on N is 0.91, which is why the bookmark looked nearly perfect on history. For this truly-unseen run, Dec 2 N is the sport-mean N from the frozen training table. Season ratings `mh_all` use 2026-27 results **through Dec 1 only**.
2. **Honest launcher** — walk-forward Oasis-weighted ridge + monthly logistic (the Dec 1 backtest adapter). Stage 1 fit on day < 2026-12-02; December Stage 2 trained on 2024-11-01 through 2026-11-30, same protocol as before.
3. **Max-data stacked ensemble** — logistic stack of honest, plain, jars, max-data Elo, and HistGradientBoosting. Hyperparameters frozen from the published max-data run. GBM and stack trained on day < 2026-12-02 only. Jars applied from the frozen post-Dec 1 table (not updated with Dec 2 outcomes).

## Summary (hits-misses, accuracy, Brier)

| slice | n | bookmark (frozen) | honest launcher | max-data stack | bookmark Oct-31 weights |
|---|---|---|---|---|---|
| **All** | 85 | 61-24 (0.718), Brier 0.207 | 65-20 (0.765), Brier 0.166 | 62-23 (0.729), Brier 0.165 | 46-39 (0.541), Brier 0.272 |
| NHL | 3 | 1-2 (0.333), Brier 0.363 | 2-1 (0.667), Brier 0.233 | 2-1 (0.667), Brier 0.234 | 1-2 (0.333), Brier 0.382 |
| NBA | 11 | 7-4 (0.636), Brier 0.224 | 7-4 (0.636), Brier 0.234 | 7-4 (0.636), Brier 0.244 | 6-5 (0.545), Brier 0.348 |
| NCAAM | 71 | 53-18 (0.747), Brier 0.198 | 56-15 (0.789), Brier 0.153 | 53-18 (0.747), Brier 0.149 | 39-32 (0.549), Brier 0.256 |

Market moneylines (ESPN pickcenter, vig-removed; benchmark only, not a model input) were available for 74 games: 51-23 (0.689), Brier 0.191.

The bookmark is **not** expected to repeat its in-sample ~100% here. That figure was a hindsight mapping of games it had already seen, driven largely by a leaked novelty feature. This table is the out-of-sample check on last night's games.

## Bookmark vs actual (61 hits, 24 misses)

### Misses
| sport | matchup | bookmark pick (p) | actual | score |
|---|---|---|---|---|
| NBA | ORL @ DAL | DAL (0.675) | ORL | ORL 104 - DAL 96 |
| NBA | NY @ MIL | NY (0.680) | MIL | NY 103 - MIL 114 |
| NBA | BKN @ OKC | OKC (0.867) | BKN | BKN 119 - OKC 111 |
| NBA | IND @ ATL | ATL (0.652) | IND | IND 127 - ATL 119 |
| NCAAM | UMBC @ ARMY | ARMY (0.925) | UMBC | UMBC 72 - ARMY 58 |
| NCAAM | TOL @ OHIO | OHIO (0.841) | TOL | TOL 85 - OHIO 82 |
| NCAAM | NKU @ OAK | OAK (0.906) | NKU | NKU 84 - OAK 75 |
| NCAAM | DETM @ PFW | PFW (0.997) | DETM | DETM 65 - PFW 58 |
| NCAAM | YSU @ CLE | CLE (0.925) | YSU | YSU 87 - CLE 77 |
| NCAAM | COR @ LIU | LIU (0.530) | COR | COR 92 - LIU 81 |
| NCAAM | UNCW @ MRSH | MRSH (0.534) | UNCW | UNCW 86 - MRSH 75 |
| NCAAM | GASO @ UPST | GASO (0.638) | UPST | GASO 81 - UPST 88 |
| NCAAM | FAU @ FIU | FIU (0.883) | FAU | FAU 97 - FIU 83 |
| NCAAM | SPU @ MAN | MAN (0.915) | SPU | SPU 79 - MAN 72 |
| NCAAM | WIN @ SCST | SCST (0.956) | WIN | WIN 81 - SCST 80 |
| NCAAM | UTM @ EKU | EKU (0.713) | UTM | UTM 72 - EKU 67 |
| NCAAM | UK @ UVA | UVA (0.990) | UK | UK 76 - UVA 73 |
| NCAAM | SAM @ UAB | UAB (0.904) | SAM | SAM 85 - UAB 83 |
| NCAAM | UNCA @ LIP | LIP (0.875) | UNCA | UNCA 75 - LIP 60 |
| NCAAM | TULN @ USM | USM (0.826) | TULN | TULN 94 - USM 84 |
| NCAAM | OSU @ NEB | NEB (0.987) | OSU | OSU 85 - NEB 75 |
| NCAAM | UNLV @ SF | SF (0.609) | UNLV | UNLV 75 - SF 58 |
| NHL | PIT @ STL | STL (0.746) | PIT | PIT 3 - STL 2 |
| NHL | WPG @ UTA | WPG (0.534) | UTA | WPG 5 - UTA 6 (Final/SO) |

### All games

| sport | matchup | actual | winner | bookmark pick (p_home) | honest pick (p_home) | max-data pick (p_home) | bookmark | honest | max-data |
|---|---|---|---|---|---|---|---|---|---|
| NBA | MEM @ DET | MEM 89 - DET 97 | DET | DET (0.625) | DET (0.668) | DET (0.652) | HIT | HIT | HIT |
| NBA | DEN @ PHI | DEN 103 - PHI 119 | PHI | PHI (0.672) | PHI (0.508) | PHI (0.519) | HIT | HIT | HIT |
| NBA | CHA @ BOS | CHA 99 - BOS 105 | BOS | BOS (0.940) | BOS (0.810) | BOS (0.823) | HIT | HIT | HIT |
| NBA | ORL @ DAL | ORL 104 - DAL 96 | ORL | DAL (0.675) | DAL (0.522) | DAL (0.539) | MISS | MISS | MISS |
| NBA | NY @ MIL | NY 103 - MIL 114 | MIL | NY (0.320) | NY (0.302) | NY (0.283) | MISS | MISS | MISS |
| NBA | LAL @ NO | LAL 129 - NO 123 | LAL | LAL (0.110) | LAL (0.260) | LAL (0.230) | HIT | HIT | HIT |
| NBA | BKN @ OKC | BKN 119 - OKC 111 | BKN | OKC (0.867) | OKC (0.803) | OKC (0.816) | MISS | MISS | MISS |
| NBA | IND @ ATL | IND 127 - ATL 119 | IND | ATL (0.652) | ATL (0.738) | ATL (0.788) | MISS | MISS | MISS |
| NBA | TOR @ SA | TOR 109 - SA 120 | SA | SA (0.856) | SA (0.791) | SA (0.793) | HIT | HIT | HIT |
| NBA | SAC @ PHX | SAC 101 - PHX 116 | PHX | PHX (0.738) | PHX (0.743) | PHX (0.793) | HIT | HIT | HIT |
| NBA | MIN @ LAC | MIN 124 - LAC 122 | MIN | MIN (0.136) | MIN (0.245) | MIN (0.256) | HIT | HIT | HIT |
| NCAAM | BOBJ @ GWEB | BOBJ 68 - GWEB 100 | GWEB | GWEB (1.000) | GWEB (0.990) | GWEB (0.991) | HIT | HIT | HIT |
| NCAAM | UMBC @ ARMY | UMBC 72 - ARMY 58 | UMBC | ARMY (0.925) | ARMY (0.641) | UMBC (0.452) | MISS | MISS | HIT |
| NCAAM | JKST @ MEM | JKST 57 - MEM 83 | MEM | MEM (0.966) | MEM (0.965) | MEM (0.977) | HIT | HIT | HIT |
| NCAAM | HARV @ UNH | HARV 48 - UNH 55 | UNH | UNH (0.938) | UNH (0.525) | HARV (0.454) | HIT | HIT | MISS |
| NCAAM | PDMT @ WCU | PDMT 49 - WCU 117 | WCU | WCU (0.997) | WCU (0.945) | WCU (0.992) | HIT | HIT | HIT |
| NCAAM | UML @ GTWN | UML 82 - GTWN 93 | GTWN | GTWN (0.942) | GTWN (0.823) | GTWN (0.857) | HIT | HIT | HIT |
| NCAAM | MASS @ EMU | MASS 64 - EMU 68 | EMU | EMU (0.735) | EMU (0.574) | EMU (0.525) | HIT | HIT | HIT |
| NCAAM | RMU @ IUIN | RMU 67 - IUIN 70 | IUIN | IUIN (0.783) | IUIN (0.582) | RMU (0.469) | HIT | HIT | MISS |
| NCAAM | MINN @ MSU | MINN 67 - MSU 81 | MSU | MSU (0.881) | MSU (0.868) | MSU (0.868) | HIT | HIT | HIT |
| NCAAM | UMES @ STBK | UMES 47 - STBK 62 | STBK | STBK (0.996) | STBK (0.901) | STBK (0.929) | HIT | HIT | HIT |
| NCAAM | PRES @ BTLR | PRES 70 - BTLR 74 | BTLR | BTLR (0.994) | BTLR (0.906) | BTLR (0.910) | HIT | HIT | HIT |
| NCAAM | TXSO @ XAV | TXSO 68 - XAV 96 | XAV | XAV (1.000) | XAV (0.965) | XAV (0.984) | HIT | HIT | HIT |
| NCAAM | BALL @ AKR | BALL 53 - AKR 71 | AKR | AKR (0.945) | AKR (0.891) | AKR (0.878) | HIT | HIT | HIT |
| NCAAM | CMU @ M-OH | CMU 83 - M-OH 93 | M-OH | M-OH (0.996) | M-OH (0.848) | M-OH (0.836) | HIT | HIT | HIT |
| NCAAM | BGSU @ KENT | BGSU 74 - KENT 82 | KENT | KENT (0.969) | KENT (0.738) | KENT (0.660) | HIT | HIT | HIT |
| NCAAM | BUF @ WMU | BUF 64 - WMU 75 | WMU | WMU (0.985) | WMU (0.765) | WMU (0.712) | HIT | HIT | HIT |
| NCAAM | TOL @ OHIO | TOL 85 - OHIO 82 | TOL | OHIO (0.841) | OHIO (0.589) | OHIO (0.542) | MISS | MISS | MISS |
| NCAAM | AMER @ MD | AMER 81 - MD 89 | MD | MD (0.968) | MD (0.809) | MD (0.840) | HIT | HIT | HIT |
| NCAAM | ULM @ LAM | ULM 78 - LAM 95 | LAM | LAM (0.999) | LAM (0.952) | LAM (0.964) | HIT | HIT | HIT |
| NCAAM | UWF @ USF | UWF 60 - USF 94 | USF | USF (0.996) | USF (0.819) | USF (0.930) | HIT | HIT | HIT |
| NCAAM | NKU @ OAK | NKU 84 - OAK 75 | NKU | OAK (0.906) | OAK (0.563) | OAK (0.601) | MISS | MISS | MISS |
| NCAAM | DETM @ PFW | DETM 65 - PFW 58 | DETM | PFW (0.997) | PFW (0.902) | PFW (0.877) | MISS | MISS | MISS |
| NCAAM | YSU @ CLE | YSU 87 - CLE 77 | YSU | CLE (0.925) | CLE (0.534) | YSU (0.493) | MISS | MISS | HIT |
| NCAAM | COR @ LIU | COR 92 - LIU 81 | COR | LIU (0.530) | COR (0.306) | COR (0.259) | MISS | HIT | HIT |
| NCAAM | GMU @ HPU | GMU 49 - HPU 72 | HPU | HPU (0.940) | HPU (0.700) | HPU (0.691) | HIT | HIT | HIT |
| NCAAM | DART @ DAV | DART 59 - DAV 74 | DAV | DAV (0.966) | DAV (0.831) | DAV (0.896) | HIT | HIT | HIT |
| NCAAM | CAM @ LONG | CAM 76 - LONG 79 | LONG | LONG (0.747) | LONG (0.626) | CAM (0.493) | HIT | HIT | MISS |
| NCAAM | HC @ NE | HC 54 - NE 89 | NE | NE (0.986) | NE (0.841) | NE (0.813) | HIT | HIT | HIT |
| NCAAM | UNCW @ MRSH | UNCW 86 - MRSH 75 | UNCW | MRSH (0.534) | UNCW (0.484) | UNCW (0.467) | MISS | HIT | HIT |
| NCAAM | NAVY @ NJIT | NAVY 58 - NJIT 74 | NJIT | NJIT (0.629) | NAVY (0.269) | NAVY (0.213) | HIT | MISS | MISS |
| NCAAM | BUCK @ DEL | BUCK 54 - DEL 79 | DEL | DEL (0.992) | DEL (0.893) | DEL (0.878) | HIT | HIT | HIT |
| NCAAM | GASO @ UPST | GASO 81 - UPST 88 | UPST | GASO (0.362) | UPST (0.524) | GASO (0.390) | MISS | HIT | MISS |
| NCAAM | L-MD @ DAY | L-MD 43 - DAY 87 | DAY | DAY (0.972) | DAY (0.914) | DAY (0.947) | HIT | HIT | HIT |
| NCAAM | MONM @ CIN | MONM 53 - CIN 75 | CIN | CIN (0.996) | CIN (0.931) | CIN (0.979) | HIT | HIT | HIT |
| NCAAM | CCU @ QUC | CCU 62 - QUC 86 | QUC | QUC (0.929) | QUC (0.659) | QUC (0.704) | HIT | HIT | HIT |
| NCAAM | TCJ @ STET | TCJ 53 - STET 105 | STET | STET (1.000) | STET (0.990) | STET (0.991) | HIT | HIT | HIT |
| NCAAM | VAL @ UIC | VAL 70 - UIC 79 | UIC | UIC (0.510) | UIC (0.694) | UIC (0.596) | HIT | HIT | HIT |
| NCAAM | FAU @ FIU | FAU 97 - FIU 83 | FAU | FIU (0.883) | FIU (0.589) | FIU (0.569) | MISS | MISS | MISS |
| NCAAM | SPU @ MAN | SPU 79 - MAN 72 | SPU | MAN (0.915) | MAN (0.639) | MAN (0.583) | MISS | MISS | MISS |
| NCAAM | WIN @ SCST | WIN 81 - SCST 80 | WIN | SCST (0.956) | WIN (0.349) | WIN (0.359) | MISS | HIT | HIT |
| NCAAM | SIUE @ INST | SIUE 55 - INST 69 | INST | INST (0.889) | INST (0.687) | INST (0.668) | HIT | HIT | HIT |
| NCAAM | UTM @ EKU | UTM 72 - EKU 67 | UTM | EKU (0.713) | UTM (0.482) | UTM (0.412) | MISS | HIT | HIT |
| NCAAM | PSSC @ LEH | PSSC 51 - LEH 128 | LEH | LEH (0.992) | LEH (0.948) | LEH (0.994) | HIT | HIT | HIT |
| NCAAM | PSUY @ TOW | PSUY 65 - TOW 93 | TOW | TOW (0.999) | TOW (0.962) | TOW (0.988) | HIT | HIT | HIT |
| NCAAM | UK @ UVA | UK 76 - UVA 73 | UK | UVA (0.990) | UVA (0.796) | UVA (0.879) | MISS | MISS | MISS |
| NCAAM | VAN @ ND | VAN 82 - ND 67 | VAN | VAN (0.291) | VAN (0.291) | VAN (0.202) | HIT | HIT | HIT |
| NCAAM | SAM @ UAB | SAM 85 - UAB 83 | SAM | UAB (0.904) | UAB (0.636) | UAB (0.653) | MISS | MISS | MISS |
| NCAAM | BELL @ MORE | BELL 58 - MORE 51 | BELL | BELL (0.499) | MORE (0.694) | MORE (0.576) | HIT | MISS | MISS |
| NCAAM | UAPB @ SLU | UAPB 65 - SLU 110 | SLU | SLU (1.000) | SLU (0.990) | SLU (0.991) | HIT | HIT | HIT |
| NCAAM | GCU @ OKST | GCU 58 - OKST 77 | OKST | OKST (0.958) | OKST (0.580) | OKST (0.630) | HIT | HIT | HIT |
| NCAAM | CARK @ HOU | CARK 38 - HOU 77 | HOU | HOU (0.996) | HOU (0.973) | HOU (0.982) | HIT | HIT | HIT |
| NCAAM | CHST @ MUR | CHST 53 - MUR 89 | MUR | MUR (0.983) | MUR (0.961) | MUR (0.971) | HIT | HIT | HIT |
| NCAAM | UNCA @ LIP | UNCA 75 - LIP 60 | UNCA | LIP (0.875) | LIP (0.762) | LIP (0.784) | MISS | MISS | MISS |
| NCAAM | HCU @ UL | HCU 68 - UL 63 | HCU | HCU (0.452) | HCU (0.482) | UL (0.503) | HIT | HIT | MISS |
| NCAAM | COFC @ CLT | COFC 65 - CLT 75 | CLT | CLT (0.840) | CLT (0.577) | CLT (0.567) | HIT | HIT | HIT |
| NCAAM | HSKL @ TLSA | HSKL 40 - TLSA 134 | TLSA | TLSA (1.000) | TLSA (0.988) | TLSA (0.994) | HIT | HIT | HIT |
| NCAAM | ILST @ EIU | ILST 74 - EIU 57 | ILST | ILST (0.036) | ILST (0.103) | ILST (0.079) | HIT | HIT | HIT |
| NCAAM | LT @ TXST | LT 54 - TXST 82 | TXST | TXST (0.985) | TXST (0.809) | TXST (0.803) | HIT | HIT | HIT |
| NCAAM | RDLL @ TAR | RDLL 49 - TAR 93 | TAR | TAR (0.996) | TAR (0.963) | TAR (0.995) | HIT | HIT | HIT |
| NCAAM | TULN @ USM | TULN 94 - USM 84 | TULN | USM (0.826) | USM (0.759) | USM (0.664) | MISS | MISS | MISS |
| NCAAM | OSU @ NEB | OSU 85 - NEB 75 | OSU | NEB (0.987) | NEB (0.762) | NEB (0.770) | MISS | MISS | MISS |
| NCAAM | APSU @ WYO | APSU 67 - WYO 93 | WYO | WYO (0.988) | WYO (0.810) | WYO (0.877) | HIT | HIT | HIT |
| NCAAM | CAL @ UTAH | CAL 78 - UTAH 74 | CAL | CAL (0.121) | CAL (0.386) | CAL (0.342) | HIT | HIT | HIT |
| NCAAM | ALA @ MIA | ALA 68 - MIA 101 | MIA | MIA (0.920) | MIA (0.585) | MIA (0.589) | HIT | HIT | HIT |
| NCAAM | GT @ MSST | GT 80 - MSST 90 | MSST | MSST (0.997) | MSST (0.825) | MSST (0.787) | HIT | HIT | HIT |
| NCAAM | STAN @ TA&M | STAN 72 - TA&M 75 | TA&M | TA&M (0.993) | TA&M (0.844) | TA&M (0.854) | HIT | HIT | HIT |
| NCAAM | PAC @ NEV | PAC 64 - NEV 79 | NEV | NEV (0.961) | NEV (0.763) | NEV (0.826) | HIT | HIT | HIT |
| NCAAM | FRES @ SCU | FRES 76 - SCU 101 | SCU | SCU (0.914) | SCU (0.907) | SCU (0.886) | HIT | HIT | HIT |
| NCAAM | UNLV @ SF | UNLV 75 - SF 58 | UNLV | SF (0.609) | SF (0.676) | SF (0.518) | MISS | MISS | MISS |
| NCAAM | EOU @ GONZ | EOU 70 - GONZ 113 | GONZ | GONZ (1.000) | GONZ (0.990) | GONZ (0.992) | HIT | HIT | HIT |
| NCAAM | WASH @ USC | WASH 72 - USC 77 | USC | USC (0.997) | USC (0.766) | USC (0.762) | HIT | HIT | HIT |
| NHL | TB @ MTL | TB 2 - MTL 1 | TB | TB (0.497) | TB (0.394) | TB (0.451) | HIT | HIT | HIT |
| NHL | PIT @ STL | PIT 3 - STL 2 | PIT | STL (0.746) | STL (0.548) | STL (0.549) | MISS | MISS | MISS |
| NHL | WPG @ UTA | WPG 5 - UTA 6 (Final/SO) | UTA | WPG (0.466) | UTA (0.506) | UTA (0.556) | MISS | HIT | HIT |

## Files
`dec2_2026_games.csv` / `dec2_2026_games.json` — per-game predictions and results. `metrics.json` — totals and method notes. `code/score_dec2.py` — this run's script.

Known gaps: NHL starting-goalie data for Dec 2 was not available (NHL API 403 from this host); max-data NHL predictions therefore lack the usual goalie features for this night. Everything here is speculative modeling.
