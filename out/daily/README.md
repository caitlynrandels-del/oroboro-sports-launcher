# Daily score / learn / seal loop — SPECULATIVE MODELING ONLY

Not betting or financial advice. This folder is the reusable pipeline behind the routine **daily-score-learn-and-seal-picks** (every day around 7:30 AM America/Chicago, first scoring run on 2026-12-04).

The routine should run, from a checkout of this repo, with work data at `/workspace/oroboro-sports` (or `$OROBORO_WORK`):

```bash
export TZ=America/Chicago
export OROBORO_WORK=/workspace/oroboro-sports
export OROBORO_REPO=/path/to/oroboro-sports-launcher   # this repo

python out/daily/daily_run.py
# then start or restart the live poller (idempotent)
out/daily/start_live.sh
```

If the box was replaced and work pickles are missing, the run will fail loudly rather than invent data. Historical ESPN raw, walk-forward pickles, and max-data features live under the work root and are not all committed here (they are large). Published outputs in this folder are.

## What each morning run does

1. **Score yesterday** against that day's SHA-256 sealed pre-game file (`out/daily/YYYY-MM-DD/sealed.json`). The chain is verified (`sha256(prev + canonical predictions)` must match). Games that started before `sealed_at`, or that were never in the seal, are not scored. The sealed file is never overwritten.
2. **Learn** from yesterday's finals:
   - Honest launcher: Stage-1 ridge team ratings are refit on all days strictly before today's slate (so yesterday's results are in). Stage-2 logistic uses an expanding window from 2024-11-01 through yesterday (the daily-loop protocol; the original backtest used a monthly Stage-2 trained only through the prior month).
   - Max-data stack: hyperparameters stay frozen. GBM and the logistic stack are retrained on day < today, including yesterday's labels and yesterday's *pre-game* component probabilities.
   - Jars: the online Learner is updated with yesterday's pre-game honest probability and the result (same promotion / retire / merge rules as the Dec 1 jar run).
   - Frozen bookmark `hindsight-v1` is **never refit**. Only causal features change (season ratings through yesterday, pre-game T/C/R; Oasis N is the sport-mean from the frozen training table).
3. **Seal today** for NHL, NBA, and NCAAM (D1 men's, ESPN `groups=50`). Regular season and postseason only. A game that has already started is not sealed. The new seal is chained to the previous daily seal's SHA-256. The first daily seal (2026-12-03) chains to the Dec 1 historical walk-forward chain head; Dec 2 was scored after the games ended and is **not** a pre-game link in this chain.
4. **Tally** — `TALLY.md` and `tally.json`: cumulative hits / misses / accuracy / Brier by model vs the ESPN pickcenter market (vig-removed, benchmark only) and a home-team baseline, overall and by sport. If `live.jsonl` exists for yesterday, live calibration (Brier by game-clock bucket) is folded in.

Bootstrap, already used for 2026-12-03:

```bash
python out/daily/daily_run.py --bootstrap --date 2026-12-03
```

That seeds the tally from the published Dec 2 results (day 0), learns from Dec 2, and seals Dec 3.

## LIVE mode (in-game adjustments)

`live_run.py` polls ESPN scoreboard (normal browser User-Agent) about every 60 seconds on a game day and writes a timestamped, SHA-256 hash-chained log to `out/daily/YYYY-MM-DD/live.jsonl`.

Hard rules:

- It **never** alters or overwrites `sealed.json`.
- Each snapshot uses only the scoreboard (and any summary fields available) at that moment — no hindsight.
- Headline `p_live` starts from the sealed honest pre-game probability and updates the logit with current score margin and time remaining. Sealed max-data and bookmark probabilities are updated the same way and stored as `p_live_maxdata` / `p_live_bookmark`.
- After games end, the next morning's `daily_run.py` scores live calibration (Brier by game-clock bucket vs the final result) and folds it into the tally.
- The process auto-exits when no scheduled or in-progress games remain.
- It is restartable: `start_live.sh` checks `out/daily/live.pid` and `out/daily/live.health.json`. If a healthy process is up, it does nothing. If the box was replaced or the process died, it starts a new one, which resumes the hash chain from the last `live.jsonl` line.

### Live features

- **Always:** current score margin, period, display clock, time remaining as a fraction of regulation.
- **NHL, when the scoreboard has them:** shot differential, power-play flag.
- **NBA / NCAAM, when ESPN reports possession:** a ±1 possession indicator.
- **Model:**  
  `z = logit(p_sealed) + margin / (sd * sqrt(t + 0.02)) + b_shots * shot_diff + b_pp * pp + b_poss * possession`.  
  NBA and NCAAM use a documented time-decay logistic (sd = 12 points / 48 min, 11 points / 40 min). NHL uses a walk-forward fit on the 121 historical play-by-play files under the work root when those files are present; otherwise the same documented default (sd = 2.7 goals / 60 min). Coefficients and the method label are in `out/daily/state/live_coeffs.json` and on every snapshot.

Start / health:

```bash
out/daily/start_live.sh                  # today
out/daily/start_live.sh --date 2026-12-03
# health: out/daily/live.health.json
# pid:    out/daily/live.pid
# process log: $OROBORO_WORK/daily_state/live_run.log
```

The 7:30 AM routine should call `start_live.sh` after (or while) the daily run, so a replaced box gets a new poller. The live log for a finished day is published with the next morning's daily outputs (this pipeline does not push to GitHub by itself).

## Files in a day folder

| file | role |
|---|---|
| `sealed.json` / `sealed.csv` | Pre-game predictions; never overwritten |
| `scored.json` / `scored.csv` | Written the next morning vs the seal |
| `live.jsonl` | Append-only in-game snapshots |
| `live_calibration.json` | After scoring, Brier by clock bucket |
| `predict_meta.json` | Stage-1/2 and stack metadata for the seal |

`out/daily/state/` holds published learn logs, jar tables after each update, and live coefficients. Large pickles (full jar Learners, feature tables) stay under `$OROBORO_WORK/daily_state/`.

## Environment

- `--work-root` / `$OROBORO_WORK` default `/workspace/oroboro-sports`
- `--repo-root` / `$OROBORO_REPO` default: two directories above this script
- NHL official APIs are fetched with a normal browser User-Agent (a default urllib UA previously received HTTP 403). Starting goalies are used only when an official starter flag is present; they are not inferred from leaderboards.
- `python out/daily/daily_run.py --zip` rebuilds `/workspace/exports/oroboro_sports_data.zip` (minified JSON, `MANIFEST.tsv`, images and split sealed parts excluded).

Everything here is speculative modeling.
