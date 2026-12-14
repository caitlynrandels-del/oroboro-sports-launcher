# BUF @ GB - live drive-level Monte Carlo

**SPECULATIVE MODELING ONLY. Not betting or financial advice.**

40000 simulated games from: BUF 7 - GB 3, 7:14 - 1st Quarter. GB have the ball (3rd & 5 at GB 48).
Last play:  (Shotgun) J.Love pass incomplete deep right to C.Watson (C.Bishop).

## Win probability

- BUF: 63.2%
- GB: 36.3%
- tie_after_OT: 0.5%
- ESPN live win prob, GB (for comparison): 0.2993
- Pregame market no-vig BUF: 57.3%

## Projected score

- Mean final: BUF 29.3 - GB 24.7 (total 54.0)
- Most likely finals: BUF 31 - GB 24 (0.8%); BUF 27 - GB 20 (0.7%); BUF 24 - GB 27 (0.7%); BUF 27 - GB 24 (0.6%)
- Halftime mean: BUF 15.6 - GB 11.7; most likely BUF 14 - GB 10 (4.7%); BUF 17 - GB 10 (3.3%)
- After Q3 mean: BUF 21.9 - GB 18.1; most likely BUF 17 - GB 17 (1.2%); BUF 17 - GB 20 (1.2%)

## Key moments (from the sim)

- GB scores a touchdown before halftime (74%)
- BUF scores another touchdown before halftime (74%)
- At least one lead change from here on (67%)
- BUF leads at halftime (65%)
- BUF covers BUF -2.5 (58%)

## Other event probabilities

- next_score_type: {"GB TD": 0.3996, "BUF TD": 0.256, "GB FG": 0.185, "BUF FG": 0.1308, "BUF DEF-TD": 0.0096, "GB DEF-TD": 0.006, "BUF SAFETY": 0.0043, "BUF ST-TD": 0.0039, "GB SAFETY": 0.0026, "GB ST-TD": 0.0022}
- p_lead_change_ge1: 0.671
- p_lead_change_ge2: 0.4592
- p_overtime: 0.0398
- p_comeback_team_trailing_entering_Q4_wins: 0.1571
- p_comeback_from_7plus_entering_Q4: 0.0427
- p_defensive_td_any: 0.1199
- p_special_teams_td_any: 0.0816
- p_over_total: 0.5562
- p_away_cover: 0.5848
- p_home_cover: 0.4152
- mean_turnovers: 2.6294
- p_turnover_any: 0.9295

Over/under line 51.5; BUF line: BUF -2.5.

## Model inputs

~~~json
{
 "live": {
  "BUF": {
   "qb": "Josh Allen",
   "qb_season_rating": 88.5,
   "ypp_prior": 6.119,
   "ypp_live": 6.5,
   "ypp_posterior": 6.137,
   "plays": 6.0,
   "ppd_multiplier_from_ypp": 1.0053,
   "turnovers_live": 1.0,
   "drives_live": 2.0,
   "to_rate_prior": 0.1353,
   "to_rate_posterior": 0.1527,
   "fg_prob": 0.902,
   "tilt_k": 0.1487,
   "ppd_calibrated": 2.154,
   "ppd_live": 2.165,
   "season_giveaways_pg": 1.58,
   "opp_season_takeaways_pg": 2.0
  },
  "GB": {
   "qb": "Jordan Love",
   "qb_season_rating": 96.1,
   "ypp_prior": 5.553,
   "ypp_live": 4.9,
   "ypp_posterior": 5.507,
   "plays": 9.0,
   "ppd_multiplier_from_ypp": 0.9853,
   "turnovers_live": 0,
   "drives_live": 2.0,
   "to_rate_prior": 0.1203,
   "to_rate_posterior": 0.1146,
   "fg_prob": 0.809,
   "tilt_k": 0.0056,
   "ppd_calibrated": 1.892,
   "ppd_live": 1.864,
   "season_giveaways_pg": 1.58,
   "opp_season_takeaways_pg": 1.25
  }
 },
 "market": {
  "total": 51.5,
  "details": "BUF -2.5",
  "moneylines": {
   "away": -148,
   "home": 125
  },
  "away_moneyline_novig_prob": 0.5731,
  "implied_pts": {
   "BUF": 27.0,
   "GB": 24.5
  }
 },
 "season_prior": {
  "blend_pts": {
   "away": 26.677500000000002,
   "home": 23.750375
  },
  "season_pts": {
   "BUF": 25.71,
   "GB": 21.5015
  },
  "team_season_stats": {
   "BUF": {
    "yardsPerGame": 385.5,
    "totalPointsPerGame": 29.17,
    "thirdDownConvPct": 43.919,
    "redzoneScoringPct": 93.62,
    "totalTakeaways": 15.0,
    "totalGiveaways": 19.0,
    "gamesPlayed": 12.0,
    "fieldGoalPct": 96.429,
    "opp_totalPointsPerGame": 20.333
   },
   "GB": {
    "yardsPerGame": 349.833,
    "totalPointsPerGame": 22.67,
    "thirdDownConvPct": 35.135,
    "redzoneScoringPct": 75.61,
    "totalTakeaways": 24.0,
    "totalGiveaways": 19.0,
    "gamesPlayed": 12.0,
    "fieldGoalPct": 77.778,
    "opp_totalPointsPerGame": 22.25
   }
  }
 },
 "calibration": {
  "target_pts": {
   "away": 26.677500000000002,
   "home": 23.750375
  },
  "simulated_pts_last_iter": {
   "away": 26.5426,
   "home": 24.0746
  },
  "mean_total_drives_per_game": 24.0144,
  "ppd_target_calibrated": {
   "away": 2.153599518220254,
   "home": 1.8916818673433375
  }
 }
}
~~~

## Caveats

- Speculative modeling only. Per-drive outcome shares, durations and the 63 plays/game conversion are fixed assumptions (listed in the JSON).
- Early-game state: the pregame market/season prior dominates; in-game yards/play and turnovers move it only slightly.
- Not modeled: injuries, weather, QB/matchup specifics, onside kicks, timeouts, in-drive penalties, 4th-down decisions beyond the DOWNS rate.
