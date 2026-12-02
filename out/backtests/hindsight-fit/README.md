# HINDSIGHT-FIT variant — hindsight-fit / speculative modeling only; in-sample accuracy is not predictive skill

Requested 2026-12-02 ("use confirmation bias and heuristics… have the system adjust itself so its predictions were accurate… like grabbing a node in Blender/Unreal/After Effects").
This is deliberately **not** a forecast. It is kept fully separate from the honest walk-forward control and the jar run in `../2026-12-01/` (those files are untouched; this run only reads them).

## Node graph (`node_graph.json`)
22 nodes, parameters on each, edges carry influence downstream:
sources (ESPN results → walk-forward ratings, sealed launcher p, jar learner, **hindsight season table** = ridge ratings fit on each *whole* season, i.e. it knows results) →
Half-life (blends walk-forward ratings computed at 45/90/240/600/1500-day half-lives) → Strength (gain, hindsight blend α) · Launcher prior · Jars · Form · H2H · Rest · Back-to-back · Home split · Home advantage (per sport) · Bias (per sport) · Per-team offsets (695 knobs + scale) → Logit sum →
× Oasis salience (N/T/C/R weights **coupled**: always sum to 1, softmax around her .30/.25/.25/.20) × Gate (commit/buffer thresholds **coupled** + multipliers) ÷ Calibration temperature (per sport) → Win probability → Projection.
Formula: `p = sigmoid( sal(S)*gate(S)/T_sport * [ w_L*logit(p_launcher) + w_str*((1-α)*strength_walkforward(hl) + α*strength_hindsight) + Σ w_f*feature_f + w_jar*jar + hfa_sport*(1-neutral) + bias_sport + k_team*(off_home-off_away) ] ),  S = Oasis weights · (N,T,C,R)`.
"Reset to honest" preset = w_L=1, everything else neutral → reproduces the sealed honest launcher probability exactly.

## Fitting (confirmation bias + heuristics) — `code/hs_fit.py`
* **Anchoring:** start from the honest preset. **Recency:** game weights halve every 180 days back from the last training day. **Availability:** the last training day (Dec 1 for the full fit) weighted ×10.
* **In-sample optimisation of every node** (L-BFGS-B over 30 node parameters + 695 team offsets, near-zero regularisation) to minimise log loss against known outcomes.
* **Agreement-boost heuristic** (boost features whose sign agreed with outcomes, damp the rest; agreement rates form .617, h2h .503, rest .424, b2b .376, home split .520, jars .550) and **two confirmation passes** (double the weight of games it still missed, refit).
  Acceptance rule (also confirmation bias): keep a heuristic step only if it raises the in-sample hit rate — none of them did, so they were rejected (logged in `fit_log.txt` / `metrics.json` stages).
* Several knobs ran to their slider limits (temperature T→0.22 i.e. ×4.5 sharper, buffer ×3, team-offset scale ×3) — classic overfitting signature.

## Results (`metrics.json`)
| Model | Slice | n | hit rate | Brier |
|---|---|---|---|---|
| Hindsight fit, ALL games (in-sample) | all games Nov 2024–Dec 1 2026 | 20,257 | 73.6 % | .165 |
| | **Dec 1 2026** | 82 | **98.8 % (81/82)** — NHL 9/9, NBA 7/8, NCAAM 65/65 | .046 |
| Fit through Oct 31 → held out | **Nov 2026 + Dec 1 (held out)** | 2,151 | **60.5 %** | **.238** |
| | Dec 1 (held out) | 82 | 57.3 % | .240 |
| Honest control (sealed walk-forward launcher) | Nov 2026 + Dec 1 | 2,151 | 74.9 % | .157 |
| | Dec 1 | 82 | 68.3 % | .168 |

**Overfit gap:** in-sample Dec 1 98.8 % vs. 57.3 % when the same procedure has to predict Dec 1 without seeing it — and the held-out hindsight fit is **worse than the honest control by 14 points of hit rate** (60.5 % vs 74.9 %) and much worse Brier (.238 vs .157). The fit leans on the "hindsight season table" (α=0.78 in-sample, 1.00 in the Oct fit); that table simply doesn't exist for games you haven't seen yet.
The in-browser "Fit to results" button (2026-27 games only, Dec 1 ×10) reaches 82/82 on Dec 1 in a headless test — same lesson.

## Most-moved nodes (full-history fit; honest → fitted; fraction of slider range)
| node param | honest | fitted | moved |
|---|---|---|---|
| `alpha_hind` | 0 | 0.779 | 0.78 |
| `m_buffer` | 1 | 3 | 0.71 |
| `k_team` | 1 | 3 | 0.67 |
| `log_hl` | 5.48 | 7.31 | 0.52 |
| `logT_nhl` | 0 | -1.5 | 0.50 |
| `logT_nba` | 0 | -1.5 | 0.50 |
| `logT_ncaam` | 0 | -1.48 | 0.49 |
| `m_commit` | 1 | 1.8 | 0.28 |
| `oN` | 0 | 2.46 | 0.25 |
| `thr_commit` | 0.65 | 0.755 | 0.21 |

Oasis weights after fit: N 0.91 / T 0.01 / C 0.04 / R 0.03 (from .30/.25/.25/.20). Half-life → 1500 days (limit). Launcher-prior gain fell from 1.0 to -0.037: the fit throws away the honest forecast in favour of hindsight.

## Interactive page
`launcher/nodes.html` (single file, iPhone/touch friendly): projection charts are the main view (projected wins/points through season end with 80 % bands vs honest projection, win-probability trajectory, strength-index trajectory, sport top-10 fan, cumulative hit-rate by sport), styled after the magnetic-launch ("roller coaster to space") case-study charts (serif type, navy titles, tan bands, dashed reference lines).
Next to it, the node graph: drag node headers, pull sliders; downstream nodes, edge weights, KPIs, the Dec 1 table and every chart recompute live. Buttons: Fit to results (in-browser), Load full-history hindsight fit, Load fit-through-Oct 31, Reset to honest. JS↔Python parity is checked on load (Dec 1 hindsight preset 81/82, Brier .0458 ✓).

Files: `fitted_params.json`, `node_graph.json`, `metrics.json`, `dec1_2026_hindsight.csv`, `fit_log.txt`, `code/`.
