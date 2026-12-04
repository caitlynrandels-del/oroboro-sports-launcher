# Remainder-of-game model (NHL)

SPECULATIVE MODELING ONLY. Not betting or financial advice.

```
python3 remainder_model.py backtest            # walk-forward backtest -> backtest.json, backtest_snapshots.csv
python3 remainder_model.py fitcfg              # writes live_config.json (effects, p_live coefs, weight, sealed prior)
python3 remainder_model.py live [--once]       # polls ESPN every 60 s; appends a sealed line on goal / period / penalty change or every 5 min
```

- `2026-12-03_401892845_COL_at_DET.jsonl`: SHA-256 chained predictions. Each line: `expectation`, `adjusted_because`, `prediction` (win prob ensemble / MC / p_live, expected final, margin distribution, shutout, OT, illustrative totals), `variables` (every measurable: goals, period goals, shots and shots by period, saves, save %, hits, blocks, takeaways, giveaways, faceoffs, penalties, PIM, PP opportunities, PP goals, goalie-pull scenario, OT; `current`, `predicted_remaining`, `predicted_final`, `change_since_last`, `method`), `likely_scorers`. Last line at final: `final_scoring`.
- `latest.json`: the newest line, for the 10-minute update routine.
- See `REVIEW.md` for what was reused and the backtest table.
