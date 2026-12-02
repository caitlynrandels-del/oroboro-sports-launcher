
## Backtest run for Dec 1, 2026 (speculative modeling only) — 2026-12-02 14:33:59 UTC-06:00
Labels were masked during scoring and revealed after (key commit eb4d6ec4adbd4f9d…).

### Dec 1 2026 slice — 1 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 0-1; acc 0.000, Brier 0.331, logloss 0.857
- Baselines acc/Brier: home 0.000/0.290; better-record 1.000/n.a.; Elo 0.000/0.342
- Latest game: NHL CGY @ DET (20261201) — picked DET (58%); actual CGY 3, DET 1 (winner CGY) → MISS

### Dec 1 2026 slice — 10 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 6-4; acc 0.600, Brier 0.250, logloss 0.694
- Baselines acc/Brier: home 0.400/0.260; better-record 0.700/n.a.; Elo 0.500/0.259
- Latest game: NBA IND @ CLE (20261201) — picked CLE (70%); actual IND 124, CLE 107 (winner IND) → MISS

### Dec 1 2026 slice — 82 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 56-26; acc 0.683, Brier 0.168, logloss 0.486
- Baselines acc/Brier: home 0.683/0.208; better-record 0.659/n.a.; Elo 0.671/0.204
- Latest game: NCAAM ORE @ UCLA (20261201) — picked UCLA (86%); actual ORE 73, UCLA 88 (winner UCLA) → HIT

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 1 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 1-0; acc 1.000, Brier 0.028, logloss 0.183
- Baselines acc/Brier: home 0.000/0.250; better-record 1.000/n.a.; Elo 1.000/0.076
- Latest game: NBA BOS @ CHA (20241101) — picked BOS (83%); actual BOS 124, CHA 109 (winner BOS) → HIT

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 10 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 9-1; acc 0.900, Brier 0.149, logloss 0.476
- Baselines acc/Brier: home 0.400/0.250; better-record 0.800/n.a.; Elo 0.800/0.168
- Latest game: NHL NYI @ BUF (20241101) — picked BUF (58%); actual NYI 4, BUF 3 (winner NYI) → MISS

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 100 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 80-20; acc 0.800, Brier 0.156, logloss 0.469
- Baselines acc/Brier: home 0.700/0.249; better-record 0.700/n.a.; Elo 0.760/0.181
- Latest game: NCAAM MIZ @ MEM (20241104) — picked MEM (85%); actual MIZ 75, MEM 83 (winner MEM) → HIT

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 1000 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 797-203; acc 0.797, Brier 0.137, logloss 0.423
- Baselines acc/Brier: home 0.792/0.190; better-record 0.709/n.a.; Elo 0.777/0.174
- Latest game: NCAAM NORF @ HAMP (20241116) — picked NORF (58%); actual NORF 67, HAMP 58 (winner NORF) → HIT

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 5000 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 3615-1385; acc 0.723, Brier 0.177, logloss 0.522
- Baselines acc/Brier: home 0.671/0.224; better-record 0.661/n.a.; Elo 0.702/0.198
- Latest game: NBA SAC @ NY (20250125) — picked NY (52%); actual SAC 120, NY 143 (winner NY) → HIT

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 10000 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 7090-2910; acc 0.709, Brier 0.185, logloss 0.541
- Baselines acc/Brier: home 0.650/0.228; better-record 0.663/n.a.; Elo 0.694/0.200
- Latest game: NCAAM UTC @ FGCU (20251115) — picked UTC (52%); actual UTC 73, FGCU 91 (winner FGCU) → MISS

### Longitudinal walk-forward (Nov 2024 → Nov 30 2026) — 20175 games scored (2026-12-02 14:33:59 UTC-06:00)
- Launcher record: 14175-6000; acc 0.703, Brier 0.186, logloss 0.544
- Baselines acc/Brier: home 0.640/0.228; better-record 0.658/n.a.; Elo 0.688/0.202
- Latest game: NHL MTL @ UTA (20261130) — picked MTL (52%); actual MTL 0, UTA 1 (winner UTA) → MISS

## Jar-learning extension started — (see below for milestone snapshots once scored)

## Jar-learning extension — scored 2026-12-02 15:00:01 UTC-06:00 (labels masked, key commit 7af1afb8967865b9…, jar chain head e95b89f9dc3d9e77…)

### [Jars] Dec 1 2026 slice — 1 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 0-1; acc 0.000, Brier 0.331, LL 0.857 | no-jar launcher acc 0.000, Brier 0.331, LL 0.857
- Baselines acc/Brier: home 0.000/0.290; Elo 0.000/0.342
- Latest game: NHL CGY @ DET (20261201) — jar model picked DET (58%, adj +0.00 logit, jars used []); actual CGY 3, DET 1 → MISS
- Jar events so far (promoted/retired/merged): {'promoted': 33, 'retired': 19}; active jars: 14. Top jars: [NCAAM] gp_a∈[-inf,1) (n=557, +0.37 logit); [NCAAM] rest_d∈[-inf,-1) & rest_a∈[6,+inf) (n=49, +0.34 logit); [NCAAM] rest_d∈[-inf,-2) & sday∈[-inf,22) (n=14, +0.31 logit); [NCAAM] gp_h∈[-inf,2) (n=719, +0.30 logit); [NCAAM] known=False (n=203, +0.29 logit)

### [Jars] Dec 1 2026 slice — 10 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 6-4; acc 0.600, Brier 0.250, LL 0.694 | no-jar launcher acc 0.600, Brier 0.250, LL 0.694
- Baselines acc/Brier: home 0.400/0.260; Elo 0.500/0.259
- Latest game: NBA IND @ CLE (20261201) — jar model picked CLE (70%, adj +0.00 logit, jars used []); actual IND 124, CLE 107 → MISS
- Jar events so far (promoted/retired/merged): {'promoted': 33, 'retired': 19}; active jars: 14. Top jars: [NCAAM] gp_a∈[-inf,1) (n=557, +0.37 logit); [NCAAM] rest_d∈[-inf,-1) & rest_a∈[6,+inf) (n=49, +0.34 logit); [NCAAM] rest_d∈[-inf,-2) & sday∈[-inf,22) (n=14, +0.31 logit); [NCAAM] gp_h∈[-inf,2) (n=719, +0.30 logit); [NCAAM] known=False (n=203, +0.29 logit)

### [Jars] Dec 1 2026 slice — 82 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 58-24; acc 0.707, Brier 0.165, LL 0.477 | no-jar launcher acc 0.683, Brier 0.168, LL 0.486
- Baselines acc/Brier: home 0.683/0.208; Elo 0.671/0.204
- Latest game: NCAAM ORE @ UCLA (20261201) — jar model picked UCLA (85%, adj -0.13 logit, jars used [4]); actual ORE 73, UCLA 88 → HIT
- Jar events so far (promoted/retired/merged): {'promoted': 33, 'retired': 19}; active jars: 14. Top jars: [NCAAM] gp_a∈[-inf,1) (n=557, +0.37 logit); [NCAAM] rest_d∈[-inf,-1) & rest_a∈[6,+inf) (n=49, +0.34 logit); [NCAAM] rest_d∈[-inf,-2) & sday∈[-inf,22) (n=14, +0.31 logit); [NCAAM] gp_h∈[-inf,2) (n=719, +0.30 logit); [NCAAM] known=False (n=203, +0.29 logit)

### [Jars] Longitudinal walk-forward — 1 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 1-0; acc 1.000, Brier 0.028, LL 0.183 | no-jar launcher acc 1.000, Brier 0.028, LL 0.183
- Baselines acc/Brier: home 0.000/0.250; Elo 1.000/0.076
- Latest game: NBA BOS @ CHA (20241101) — jar model picked BOS (83%, adj +0.00 logit, jars used []); actual BOS 124, CHA 109 → HIT
- Jar events so far (promoted/retired/merged): {}; active jars: 0. Top jars: none yet

### [Jars] Longitudinal walk-forward — 10 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 9-1; acc 0.900, Brier 0.149, LL 0.476 | no-jar launcher acc 0.900, Brier 0.149, LL 0.476
- Baselines acc/Brier: home 0.400/0.250; Elo 0.800/0.168
- Latest game: NHL NYI @ BUF (20241101) — jar model picked BUF (58%, adj +0.00 logit, jars used []); actual NYI 4, BUF 3 → MISS
- Jar events so far (promoted/retired/merged): {}; active jars: 0. Top jars: none yet

### [Jars] Longitudinal walk-forward — 100 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 80-20; acc 0.800, Brier 0.156, LL 0.469 | no-jar launcher acc 0.800, Brier 0.156, LL 0.469
- Baselines acc/Brier: home 0.700/0.249; Elo 0.760/0.181
- Latest game: NCAAM MIZ @ MEM (20241104) — jar model picked MEM (85%, adj +0.00 logit, jars used []); actual MIZ 75, MEM 83 → HIT
- Jar events so far (promoted/retired/merged): {}; active jars: 0. Top jars: none yet

### [Jars] Longitudinal walk-forward — 1000 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 802-198; acc 0.802, Brier 0.136, LL 0.418 | no-jar launcher acc 0.797, Brier 0.137, LL 0.423
- Baselines acc/Brier: home 0.792/0.190; Elo 0.777/0.174
- Latest game: NCAAM NORF @ HAMP (20241116) — jar model picked HAMP (51%, adj +0.37 logit, jars used [2]); actual NORF 67, HAMP 58 → MISS
- Jar events so far (promoted/retired/merged): {'promoted': 2}; active jars: 2. Top jars: [NCAAM] dow=0 (n=42, +0.42 logit); [NCAAM] neutral=False (n=437, +0.37 logit)

### [Jars] Longitudinal walk-forward — 5000 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 3608-1392; acc 0.722, Brier 0.176, LL 0.518 | no-jar launcher acc 0.723, Brier 0.177, LL 0.522
- Baselines acc/Brier: home 0.671/0.224; Elo 0.702/0.198
- Latest game: NBA SAC @ NY (20250125) — jar model picked NY (52%, adj +0.00 logit, jars used []); actual SAC 120, NY 143 → HIT
- Jar events so far (promoted/retired/merged): {'promoted': 10, 'retired': 1}; active jars: 9. Top jars: [NCAAM] pb∈[0.857,0.935) & favhome=True (n=27, -0.40 logit); [NCAAM] neutral=False (n=1034, -0.31 logit); [NCAAM] known=False (n=46, +0.29 logit); [NCAAM] rest_d∈[0,1) & strk_a∈[-2,-1) (n=5, -0.29 logit); [NCAAM] dow=3 & favhome=True (n=96, -0.27 logit)

### [Jars] Longitudinal walk-forward — 10000 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 7089-2911; acc 0.709, Brier 0.184, LL 0.539 | no-jar launcher acc 0.709, Brier 0.185, LL 0.541
- Baselines acc/Brier: home 0.650/0.228; Elo 0.694/0.200
- Latest game: NCAAM UTC @ FGCU (20251115) — jar model picked UTC (54%, adj -0.06 logit, jars used [4]); actual UTC 73, FGCU 91 → MISS
- Jar events so far (promoted/retired/merged): {'promoted': 22, 'retired': 7}; active jars: 15. Top jars: [NCAAM] gp_h∈[-inf,2) (n=272, +0.43 logit); [NCAAM] rest_a∈[7,+inf) & sday∈[-inf,8) (n=29, +0.37 logit); [NCAAM] rest_h∈[7,+inf) & sday∈[-inf,8) (n=7, +0.37 logit); [NCAAM] rest_h∈[7,+inf) & dow=0 (n=0, +0.34 logit); [NCAAM] rest_d∈[0,1) & rest_a∈[7,+inf) (n=4, +0.32 logit)

### [Jars] Longitudinal walk-forward — 20175 games scored (2026-12-02 15:00:01 UTC-06:00)
- Jar model record 14175-6000; acc 0.703, Brier 0.186, LL 0.543 | no-jar launcher acc 0.703, Brier 0.186, LL 0.544
- Baselines acc/Brier: home 0.640/0.228; Elo 0.688/0.202
- Latest game: NHL MTL @ UTA (20261130) — jar model picked MTL (52%, adj +0.00 logit, jars used []); actual MTL 0, UTA 1 → MISS
- Jar events so far (promoted/retired/merged): {'promoted': 33, 'retired': 19}; active jars: 14. Top jars: [NCAAM] gp_a∈[-inf,1) (n=555, +0.37 logit); [NCAAM] rest_d∈[-inf,-1) & rest_a∈[6,+inf) (n=46, +0.34 logit); [NCAAM] rest_d∈[-inf,-2) & sday∈[-inf,22) (n=14, +0.31 logit); [NCAAM] gp_h∈[-inf,2) (n=719, +0.30 logit); [NCAAM] known=False (n=202, +0.29 logit)
