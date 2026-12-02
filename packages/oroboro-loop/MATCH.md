# MATCH.md

**Speculative modeling only.**

37 pseudocode / loop specs are implemented as functions in `oroboro_loop`. 4 items were found and left unmatched (reasons in the second table).

## Matched

| # | Source | Lines | Pseudocode | Function | Test |
| --- | --- | --- | --- | --- | --- |
| 1 | `t46u / packages/oroboro-loop/examples/loop_snippet.py` | 1-12 | def Loop(input, knowledge): context=process_previous_knowledge(...); output=process(input, context); knowledge=update_knowledge(...); return output, knowledge | `oroboro_loop.Loop` | `test_loop_signature_and_one_liner` |
| 2 | `t46u / packages/oroboro-loop/examples/loop_snippet.py` | 8-12 | while True: input=observe(); output, knowledge=Loop(input, knowledge) | `oroboro_loop.observe + oroboro_loop.run_loop` | `test_bounded_while_true` |
| 3 | `t46u / packages/oroboro-loop/examples/loop_snippet.py` | 3 | process_previous_knowledge(knowledge, heuristics=True, specifics="on_demand", truncate=True) | `oroboro_loop.process_previous_knowledge` | `test_process_previous_knowledge_on_demand` |
| 4 | `t46u / packages/oroboro-loop/examples/loop_snippet.py` | 5 | update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True) | `oroboro_loop.update_knowledge` | `test_heuristics_persist_across_runs` |
| 5 | `world/world-model.js` | 6 | WORLD_MODEL={input:'physical_interaction', output:'environmental_response', observer:'user', state:'continuous', relationships:'dynamic', memory:'persistent'} | `oroboro_loop.WORLD_MODEL` | `test_world_model_fields` |
| 6 | `world/ALIGNMENT.md` | 3 | WORLD_MODEL = input: physical_interaction · output: environmental_response · observer: user · state: continuous · relationships: dynamic · memory: persistent | `oroboro_loop.WORLD_MODEL` | `test_world_model_fields` |
| 7 | `world/world-model.js` | 15 | STAGES=['isolate','reduce','process','reconcile','recombine'] | `oroboro_loop.STAGES` | `test_stages_order` |
| 8 | `world/world-model.js` | 34 | input(ev): queue a physical_interaction event for the next tick | `oroboro_loop.World.input / physical_input` | `test_world_input_and_tick` |
| 9 | `world/world-model.js` | 41 | Isolate: take this frame's inputs only | `oroboro_loop.isolate` | `test_pipeline_stages` |
| 10 | `world/world-model.js` | 42 | Reduce: collapse to per-node deltas | `oroboro_loop.reduce` | `test_pipeline_stages` |
| 11 | `world/world-model.js` | 45 | Process: apply + propagate through coupling W | `oroboro_loop.process_stage` | `test_pipeline_stages` |
| 12 | `world/world-model.js` | 49 | Reconcile: damper + relax to rest, Hebbian relationship update | `oroboro_loop.reconcile + World.tick` | `test_world_input_and_tick` |
| 13 | `world/world-model.js` | 53 | Recombine: derive environment response | `oroboro_loop.recombine + World.recombine_env` | `test_world_input_and_tick` |
| 14 | `world/world-model.js` | 40-53 | tick(dt): one Oroboro pipeline pass per tick (Isolate→Reduce→Process→Reconcile→Recombine) | `oroboro_loop.World.tick / pipeline / tick_pipeline` | `test_world_input_and_tick` |
| 15 | `world/README.md` | 5 | physical input (drag, tilt, shake, long-press) -> Oroboro pipeline tick -> environmental response | `oroboro_loop.World.drag / set_tilt / shake / longpress` | `test_world_input_and_tick` |
| 16 | `world/world-model.js` | 55 | sal(i): Oasis-style gate: salience scales coupling | `oroboro_loop.World.sal` | `test_world_input_and_tick` |
| 17 | `world/world-model.js` | 58 | learn(touched, delta): Hebbian coupling + jar accrual by role tags | `oroboro_loop.World.learn` | `test_world_learn_hebbian` |
| 18 | `world/world-model.js` | 84-89 | snapshot() / restore(): persistent memory of nodes, W, jars, bookmarks, history | `oroboro_loop.World.snapshot / restore / persist_memory / load_memory` | `test_world_snapshot_restore` |
| 19 | `world/world-model.js` | 92-93 | bookmark(label) / recall(i) | `oroboro_loop.World.bookmark / recall` | `test_world_bookmark_recall` |
| 20 | `world/world-model.js` | 95 | Store: IndexedDB with localStorage fallback (persistent memory) | `oroboro_loop.load_knowledge / save_knowledge (Python JSON store)` | `test_heuristics_persist_across_runs` |
| 21 | `world/world-model.js` | 103 | recognize(): same-role nodes with close values and similar coupling; jars with the same tags | `oroboro_loop.World.recognize` | `test_recognize_consolidate_undo` |
| 22 | `world/world-model.js` | 110 | consolidate(): merge recognized duplicates, push an undo snapshot | `oroboro_loop.World.consolidate` | `test_recognize_consolidate_undo` |
| 23 | `world/world-model.js` | 122 | undo(): pop the last consolidation snapshot | `oroboro_loop.World.undo` | `test_recognize_consolidate_undo` |
| 24 | `world/CONSOLIDATION.md` | 6-8 | pipeline-reconcile clusters: reconcile_whole_vs_parts, recombine (canonical WorldModel.canonical.pipeline_reconcile) | `oroboro_loop.reconcile / recombine / pipeline` | `test_pipeline_stages` |
| 25 | `sim/run_sim.py` | 12, 180 | Stages (her framework): Isolate -> Reduce -> Process -> Delta Reconcile -> Recombine | `oroboro_loop.pipeline` | `test_pipeline_stages` |
| 26 | `sim/history.py` | 3-4 | Isolate: one sector per decade. Reduce: R0/R1. Recombine and Delta-Reconcile against the whole-history observable. | `oroboro_loop.isolate / reduce / reconcile / recombine / reduce_state` | `test_reduce_state_r1` |
| 27 | `sim/oroboro_engine.py` | 18, 39-48 | S = .30N + .25T + .25C + .20R (Oasis weights) | `oroboro_loop.oasis_salience` | `test_oasis_salience_and_stressed_weights` |
| 28 | `sim/oroboro_engine.py` | 18, 52 | gate: commit if S >= 0.65 else buffer if S >= 0.325 else recycle | `oroboro_loop.gate / gateOf` | `test_oasis_gates` |
| 29 | `launcher/engine_sports.js` | 1-4, 12 | OW={N:.3,T:.25,C:.25,R:.2}; gateOf=S=>S>=P.commit?"commit":S>=P.buffer?"buffer":"recycle" | `oroboro_loop.oasis_from_event / gateOf` | `test_oasis_from_event_js_port` |
| 30 | `launcher/engine_sports.js` | 20-22 | reduceR1: collapse field mass onto the mass-weighted centroid; carried across 5-minute sectors | `oroboro_loop.reduce_state / reduceR1` | `test_reduce_state_r1` |
| 31 | `launcher/engine_sports.js` | 17, 24 | diffuse_step 4-neighbor stencil; Relay damper EMA pressure + shrinking coherence limit | `oroboro_loop.diffuse_step / damper / damper_step` | `test_diffuse_and_damper` |
| 32 | `sim/oroboro_engine.py` | 19, 92-101 | RELAY={alpha:0.35,gain:1,restLevy:10,pressureLimit:0.5}; pr=(1-alpha)*pr+alpha*gain*spike; limit=max(.05,.2-.15*min(1,pr/pressureLimit)) | `oroboro_loop.damper_step` | `test_diffuse_and_damper` |
| 33 | `caitlynrandels-del/oroboro-redstone-unified:MAPPING.md` | 42 | S = .30 nov + .25 ten + .25 coh + .20 res (switches to .5/.25/.1/.2 when 1−H > 0.8). Commit if S ≥ 0.65; buffer if S ≥ 0.325; else recycle. Threshold breathes with pressure; buffer at half. | `oroboro_loop.oasis_salience / oasis_weights / gate / gate_thresholds` | `test_oasis_salience_and_stressed_weights` |
| 34 | `caitlynrandels-del/oroboro-redstone-unified:MAPPING.md` | 43 | PrinciplesGate / AdaptOrDie: AcceptHumanPain >0.99→0.9; RerouteFrustration f>0.6 → +0.3f; InternalDiagnosticFirst H<0.3 turns commit into buffer; AdaptOrDie: 2 failures at the same niche force a re-seat | `oroboro_loop.principles_gate / accept_human_pain / reroute_frustration / internal_diagnostic_first / adapt_or_die` | `test_principles_gate` |
| 35 | `out/backtests/hindsight-fit/node_graph.json` | formula | p = sigmoid( sal(S)*gate(S)/T_sport * [ w_L*logit(p_launcher) + w_str*((1-α)*strength_walkforward(hl) + α*strength_hindsight) + Σ w_f*feature_f + w_jar*jar + hfa + bias + k_team*(off_home-off_away) ] ), S = Oasis weights · (N,T,C,R) | `oroboro_loop.hindsight_p / logit / sigmoid` | `test_hindsight_formula` |
| 36 | `sim/run_sim.py` | 50 | commit admits 1.0*S, buffer admits 0.5*S (held), recycle 0 | `oroboro_loop.admit_weight` | `test_oasis_gates` |
| 37 | `out/backtests/2026-12-01 (jars / scored games)` | artifacts | observe() streams ESPN finals + sealed launcher predictions; heuristics = jars/node weights; specifics = per-game records | `oroboro_loop.sports_observer / bundled_heuristics / observe` | `test_sports_observer_and_knowledge_growth` |

## Unmatched

| Source | Lines | Pseudocode | Reason |
| --- | --- | --- | --- |
| `caitlynrandels-del/oroboro-launcher:PROCESS.md` | 1-95 | Manual packaging steps oro automates (visionOS Xcode project, rename HTML, serve, deploy). | Not a model/loop spec. It is the oro packaging playbook; out of scope for oroboro_loop. |
| `launcher/engine_sports.js` | 7-28 | Full simulate(sd,g) 2-D ChunkGrid runner with arena mesh, sector carry, and JS/Python parity checks against live play-by-play. | The constituent steps (oasis_from_event, gateOf, diffuse_step, reduceR1, damper) are implemented and tested. The full game-mesh runner remains in the launcher (engine_sports.js / sim/oroboro_engine.py); this package does not re-host play-by-play fixtures. |
| `world/world-model.js` | 95-101 plus rink block in recombine | Browser IndexedDB Store; continuous rink puck/skater integration and haptic callback. | Memory persistence is implemented as JSON (load_knowledge/save_knowledge and World.export_json). Rink physics and device haptics stay in the browser world app; tilt/shake exist here as API counterparts only. |
| `caitlynrandels-del/oroboro-redstone-unified:MAPPING.md` | 43 (unmapped rules) | TransparentTransmission, EnforceAutonomy, SpatialSafety (C#). | The source mapping itself leaves these unmapped: they need payload text and 3-D coordinates this loop does not have. |

## Install

Not published to PyPI. From this repo:

```bash
pip install "git+https://github.com/caitlynrandels-del/oroboro-sports-launcher#subdirectory=packages/oroboro-loop"
```

