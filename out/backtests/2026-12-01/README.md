# Retrodiction backtest — games of Tue Dec 1, 2026 (SPECULATIVE MODELING ONLY)

Run on Wed Dec 2, 2026 (America/Chicago). Not betting/financial advice; a small-sample model check.

## What the launcher can and can't do
The Oroboro sports launcher (`sim/oroboro_engine.py`) is a **descriptive play-by-play replay engine** — it has no built-in win-probability predictor.
So this backtest uses an **adapter** that reuses its constants/mechanisms and adds a transparent team-strength model on top:
* **Oasis salience** (her weights S=.30N+.25T+.25C+.20R, commit ≥0.65 / buffer ≥0.325, admit 0.5 — imported from the engine) scores each past game per team
  (N/T/C/R definitions are adapter glue, strictly causal). The gate sets the training weight of each past game: commit 1.0, buffer 0.5, recycle 0.25.
* **Stage 1:** weighted ridge team-strength fit (margin = home-edge + r_home − r_away; separate ridge for totals → predicted score) with recency half-life weighting across seasons.
  Hyperparameters (ridge λ, half-life) chosen by walk-forward log loss on 2025-11-01…2026-10-31 only (never on Nov 2026 / Dec 1).
* **Stage 2:** logistic regression (refit monthly on earlier rows only) over: stage-1 rating margin/σ, recent form (last 10), head-to-head margin (last ~3 yrs, shrunk),
  rest-day difference + back-to-back flag, team-specific home/away split (400 d). Win probability = stage-2 output. Predicted score = stage-1 ratings.
* Label **launcher** = Oasis-weighted stage 1 + stage 2. Ablations: **launcher_plain** (same but no salience weights), **stage1_oro** (no stage 2).
* Baselines: **home team**, **better record** (current-season win%, tie→home), **Elo** (fixed untuned K/home-edge; 1/3 regression between seasons).

## Data (public, ESPN scoreboard JSON `site.api.espn.com/apis/site/v2/sports/...`)
NHL, NBA, NCAA men's basketball (D1 group 50). Seasons 2023-24 (burn-in), 2024-25, 2025-26 and 2026-27 through Nov 30, regular season + postseason, finals only; preseason excluded.
NFL: no games on Dec 1. Games scored on "Dec 1" = ESPN's Dec 1 (US Eastern) slate: 9 NHL, 8 NBA, 65 NCAAM (CREI–ORU was cancelled; some NCAAM games tipped in the afternoon).
**Not used (data gaps):** goalie/player stats and injuries (no point-in-time pre-game lineup data in the free feeds and historical per-game boxscores weren't pulled — so no goalie effects, a real weakness for NHL);
shot/xG data; `public_data/nhl/team_seasons.json` & `nbaallelo.csv` (the first contains a 2026-27 snapshot taken after Nov 30, the second ends 2015 — excluded to avoid leakage/staleness).

## "Double blind" — what that means here (honest version)
Not a human trial. It is a **leakage-free walk-forward + label-masked scoring**:
1. **Sealed predictions** (`seal.py`): every game date from 2024-11-01 → 2026-12-01 is predicted using only games dated strictly before it, written outcome-free to `sealed/` (parts of `sealed_predictions.jsonl`) (20,257 games, 529 dates) with a SHA-256 chain (`commit_log.json`, head `04f822d3…833cba`, sealed 14:32 America/Chicago) **before** outcomes are joined.
2. **Leak test** (`leak_test.json`): scrambling all scores on/after Dec 1 2026 and on/after 2026-01-15 leaves the predictions for those dates bit-identical (all True).
3. **Masked scoring** (`score.py`): chain re-verified, outcomes joined, models scored under shuffled labels M1…M6; the shuffle key was committed by hash first and revealed after (see `commit_log.json`, `metrics.json`).
   Caveat: the same operator/program ran both steps; the first scoring pass crashed in the table formatter after printing, so the key was re-drawn and scoring rerun (predictions unchanged).
Caveat on tuning: ridge hyperparameters were selected on 2025-26, so the 2025-26 slice is not fully clean out-of-sample; **Nov 2026 and Dec 1 2026 are clean**.

## Results (launcher = Oasis-weighted stage1+stage2)
### Dec 1, 2026 slice (82 games)
| | n | launcher acc | Brier | log loss | home acc | record acc | Elo acc / Brier | plain acc | 
|---|---|---|---|---|---|---|---|---|
| NHL | 9 | 6-3 (.667) | .223 | .638 | 4-5 (.444) | 7-2 (.778) | .556 / .216 | .778 |
| NBA | 8 | 2-6 (.250) | .340 | .884 | 4-4 (.500) | 3-5 (.375) | .375 / .364 | .250 |
| NCAAM | 65 | 48-17 (.738) | .140 | .416 | 48-17 (.738) | 44-21 (.677) | .723 / .182 | .785 |
| **All** | 82 | **56-26 (.683)** | **.168** | **.486** | .683 / Brier .208 | .659 | .671 / .204 | .732 |
Per-game table: `dec1_2026_games.csv/json`. Bad NBA night (upsets: IND@CLE, NY@CHI, LAC@PHX, UTAH@GS, MIN@POR, MEM@PHI); NCAAM hits were mostly lopsided games (SOU/APP/ME/NCAT 90%+). Sample is tiny: 8–9 games per pro league can't distinguish models.
### Nov 2026 (out-of-sample, 2,069 games) and longitudinal Feb 2025→Nov 30 2026 (14,743 games)
| | Nov 2026 acc/Brier/LL | Longitudinal acc/Brier/LL | home baseline acc | Elo acc/Brier |
|---|---|---|---|---|
| NHL | .550/.246/.684 (n=209) | .556/.244/.681 (2410) | .535 | .560/.244 |
| NBA | .670/.213/.614 (215) | .669/.207/.602 (2229) | .548 | .656/.216 |
| NCAAM | .788/.138/.419 (1645) | .737/.171/.507 (10104) | .673 | .720/.191 |
| All | .752/.157/.466 | .697/.188/.550 | .632 | .684/.203 |
Honest takeaways: beats home-team/record/Elo on Brier & log loss in aggregate; NHL is barely better than a coin flip (as expected; no goalie data); Oasis salience weighting did **not** beat the plain unweighted ridge (plain: .701 acc / .187 Brier longitudinal) — differences are within noise.
Calibration (`calibration.csv`) is good for NBA/NCAAM; NHL slightly over-confident above 0.7. By-month/season tables: `by_period.csv`. Score MAE (`metrics.json`): NHL margin MAE 1.83 on Dec 1 (2.15 longitudinal), NBA 10.8 (11.4), NCAAM 11.1 (10.7); all beat the naive "margin 0" guess except NBA on Dec 1.

## Files
`dec1_2026_games.csv/json`, `metrics.json`, `by_period.csv`, `calibration.csv`, `scored_all_games.csv`, `sealed/sealed_predictions.part00-04.jsonl` (concatenate in order to rebuild `sealed_predictions.jsonl`, sha256 e8081d25…360d16e; GitHub transport limit forced the split), `commit_log.json`, `leak_test.json`, `code/`. Progress log: `../progress.md`.

---
# Jar-learning extension ("bins become jars") — SPECULATIVE MODELING ONLY
Request: let the model create its own bins from data and promote the ones that keep carrying signal into persistent "jars".
**Implementation (`code/jars.py`, `code/run_jars.py`)** — a strictly online layer on top of the sealed launcher probability (`p_launcher`), per sport:
* **Bins are created from data, not hand-picked:** quantile intervals of 15 continuous context features (launcher prob, rating margin/σ, strength gap, predicted total, form, head-to-head, rest diff/home rest/away rest,
  home/away split, days into season, games played by each team, each team's win/loss streak), every value of 6 categorical features (weekday, tip-off time bucket, neutral site, favourite-is-home, season/era, both-teams-known),
  team-id bins (home team / away team), an ALL-games calibration bin, and **every 2-way conjunction** of 15 of those features (~2,500–5,800 live candidate bins per sport). Quantile edges come from past rows only and are refreshed on 2025-01-01, 2025-11-01, 2026-11-01.
* **Evidence per bin:** decayed (half-life 250 d) residual `y − p_final` and variance `Σp(1−p)`, plus odd/even split-half sums.
* **Promotion to jar:** n≥80, |z|≥3.5, same sign with |z|≥1.5 in both split halves, effect ≥0.05 logit; one promotion per sport per day, skipped if >80 % of its games overlap an existing jar (bitset Jaccard).
* **Jar effect** = Bayesian posterior mean of the leave-one-out residual, `Σr/(Σv+30)` logit, clipped ±0.6; total adjustment clipped ±1 logit. **Retire (decay):** ≥100 games and |z|<1 or sign flip. **Merge:** adjacent same-feature interval jars with same-sign similar effects. Stale bins are pruned.
* Parameters were fixed a priori (not tuned on any scored data). I did change the *mechanics* once after looking at the jar event log (added redundancy check/one-promotion-per-day, made iteration deterministic), before any accuracy was scored.
* **Walk-forward + sealed:** each day's jar predictions are produced before that day's outcomes are touched (`sealed_jar_predictions.jsonl`, SHA-256 chain head `e95b89f9…feb4a`, `jar_commit_log.json`); leak test `jar_leak_test.json` (scrambled outcomes ≥ 2026-12-01 and ≥ 2026-01-15 → identical predictions on those days, all True). Scoring again under masked labels with a hash-committed key.
* Logs: `jar_events.jsonl` (bin-edge creation, promoted / retired / merged / pruned), `jar_milestone_snapshots.json`, `jars_used_for_Dec1.csv`, `final_jars_after_Dec1.csv`, and `../progress.md` ([Jars] milestones).

## Jar results (label `launcher_jars` vs `launcher` = no jars)
| slice | n | launcher_jars acc / Brier / LL | launcher (no jars) | launcher_plain | Elo |
|---|---|---|---|---|---|
| Dec 1 2026, all | 82 | .707 / .1652 / .4772 | .683 / .1684 / .4863 | .732 / .1649 / .4746 | .671 / .2036 / .5920 |
| Nov 2026, all | 2,069 | .755 / .1554 / .4615 | .752 / .1570 / .4664 | .757 / .1543 / .4567 | .731 / .1868 / .5570 |
| Feb 2025–Nov 2026, all | 14,743 | .697 / .1887 / .5499 | .697 / .1884 / .5495 | .701 / .1868 / .5445 | .684 / .2032 / .5925 |
Per sport (longitudinal): NHL .556/.2441 (no change), NBA .666/.2077 (marginally worse), NCAAM .738/.1713 (no change). Dec 1: the only changes were two NCAAM picks flipped to HIT (UNCG@VMI, MER@GAST, both coin-flips) — the jars never fired for NHL/NBA that day.
**Honest read:** the jar layer is roughly neutral overall (slightly better in Nov 2026 for NCAAM, slightly worse over the long run). With thousands of candidate bins and a |z|≥3.5 bar, many promoted jars are probably noise (31 promoted/19 retired for NCAAM; only one jar each for NHL and NBA ever, both borderline). The jars that look real are interpretable "early-season / unknown-team" regimes in NCAAM (`gp_a<1`, `gp_h<2`, `known=False`: home teams do ~7–9 pp better than the base model expects when a team has played ≤1 games or is unseen) and a persistent `neutral=False` jar (home advantage slightly overstated, −3 pp). The plain (unweighted, no-jar-salience) model still scores best on Brier/log loss, so there is no evidence yet that the jar machinery adds value.

## Jars active on Dec 1 (state through Nov 30; sport, definition, games since promotion, learned logit effect on home-win odds)
NHL: `rest_h≥3 & hsplit≥0.592` (127, −0.14). NBA: `gap<0.181 & rest_a<2` (26, −0.06).
NCAAM: `gp_a<1` (557, +0.37); `rest_d<−1 & rest_a≥6` (49, +0.34); `rest_d<−2 & sday<22` (14, +0.31); `gp_h<2` (719, +0.30); `known=False` (203, +0.29); `rest_d<−1 & sday<22` (54, +0.26); `sday<22 & strk_h∈[1,2)` (194, +0.24); `rest_a≥7 & sday<8` (297, +0.17); `gap∈[0.667,1.02) & strk_a∈[1,2)` (151, −0.15); `rest_d∈[0,1) & sday<8` (342, +0.14); `neutral=False` (10,132, −0.13); `rest_h≥7 & sday<8` (230, +0.11). (Full table incl. dates: `jars_used_for_Dec1.csv`.)

`sealed_jar_predictions.jsonl` is published as `sealed_jar/sealed_jar_predictions.part00-01.jsonl` (concatenate to rebuild; sha256 ca036612…726774).
