"""Pseudocode / loop-spec inventory and their oroboro_loop counterparts.

Used to generate MATCH.md and by tests/test_oroboro_loop.py.
Speculative modeling only.
"""
from __future__ import annotations

# Each match: source file (repo-relative when in this repo, else owner/repo:path),
# lines, short pseudocode text, Python function path, test name.
MATCHES = [
    {
        "source": "t46u / packages/oroboro-loop/examples/loop_snippet.py",
        "lines": "1-12",
        "text": "def Loop(input, knowledge): context=process_previous_knowledge(...); output=process(input, context); knowledge=update_knowledge(...); return output, knowledge",
        "fn": "oroboro_loop.Loop",
        "test": "test_loop_signature_and_one_liner",
    },
    {
        "source": "t46u / packages/oroboro-loop/examples/loop_snippet.py",
        "lines": "8-12",
        "text": "while True: input=observe(); output, knowledge=Loop(input, knowledge)",
        "fn": "oroboro_loop.observe + oroboro_loop.run_loop",
        "test": "test_bounded_while_true",
    },
    {
        "source": "t46u / packages/oroboro-loop/examples/loop_snippet.py",
        "lines": "3",
        "text": "process_previous_knowledge(knowledge, heuristics=True, specifics=\"on_demand\", truncate=True)",
        "fn": "oroboro_loop.process_previous_knowledge",
        "test": "test_process_previous_knowledge_on_demand",
    },
    {
        "source": "t46u / packages/oroboro-loop/examples/loop_snippet.py",
        "lines": "5",
        "text": "update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True)",
        "fn": "oroboro_loop.update_knowledge",
        "test": "test_heuristics_persist_across_runs",
    },
    {
        "source": "world/world-model.js",
        "lines": "6",
        "text": "WORLD_MODEL={input:'physical_interaction', output:'environmental_response', observer:'user', state:'continuous', relationships:'dynamic', memory:'persistent'}",
        "fn": "oroboro_loop.WORLD_MODEL",
        "test": "test_world_model_fields",
    },
    {
        "source": "world/ALIGNMENT.md",
        "lines": "3",
        "text": "WORLD_MODEL = input: physical_interaction · output: environmental_response · observer: user · state: continuous · relationships: dynamic · memory: persistent",
        "fn": "oroboro_loop.WORLD_MODEL",
        "test": "test_world_model_fields",
    },
    {
        "source": "world/world-model.js",
        "lines": "15",
        "text": "STAGES=['isolate','reduce','process','reconcile','recombine']",
        "fn": "oroboro_loop.STAGES",
        "test": "test_stages_order",
    },
    {
        "source": "world/world-model.js",
        "lines": "34",
        "text": "input(ev): queue a physical_interaction event for the next tick",
        "fn": "oroboro_loop.World.input / physical_input",
        "test": "test_world_input_and_tick",
    },
    {
        "source": "world/world-model.js",
        "lines": "41",
        "text": "Isolate: take this frame's inputs only",
        "fn": "oroboro_loop.isolate",
        "test": "test_pipeline_stages",
    },
    {
        "source": "world/world-model.js",
        "lines": "42",
        "text": "Reduce: collapse to per-node deltas",
        "fn": "oroboro_loop.reduce",
        "test": "test_pipeline_stages",
    },
    {
        "source": "world/world-model.js",
        "lines": "45",
        "text": "Process: apply + propagate through coupling W",
        "fn": "oroboro_loop.process_stage",
        "test": "test_pipeline_stages",
    },
    {
        "source": "world/world-model.js",
        "lines": "49",
        "text": "Reconcile: damper + relax to rest, Hebbian relationship update",
        "fn": "oroboro_loop.reconcile + World.tick",
        "test": "test_world_input_and_tick",
    },
    {
        "source": "world/world-model.js",
        "lines": "53",
        "text": "Recombine: derive environment response",
        "fn": "oroboro_loop.recombine + World.recombine_env",
        "test": "test_world_input_and_tick",
    },
    {
        "source": "world/world-model.js",
        "lines": "40-53",
        "text": "tick(dt): one Oroboro pipeline pass per tick (Isolate→Reduce→Process→Reconcile→Recombine)",
        "fn": "oroboro_loop.World.tick / pipeline / tick_pipeline",
        "test": "test_world_input_and_tick",
    },
    {
        "source": "world/README.md",
        "lines": "5",
        "text": "physical input (drag, tilt, shake, long-press) -> Oroboro pipeline tick -> environmental response",
        "fn": "oroboro_loop.World.drag / set_tilt / shake / longpress",
        "test": "test_world_input_and_tick",
    },
    {
        "source": "world/world-model.js",
        "lines": "55",
        "text": "sal(i): Oasis-style gate: salience scales coupling",
        "fn": "oroboro_loop.World.sal",
        "test": "test_world_input_and_tick",
    },
    {
        "source": "world/world-model.js",
        "lines": "58",
        "text": "learn(touched, delta): Hebbian coupling + jar accrual by role tags",
        "fn": "oroboro_loop.World.learn",
        "test": "test_world_learn_hebbian",
    },
    {
        "source": "world/world-model.js",
        "lines": "84-89",
        "text": "snapshot() / restore(): persistent memory of nodes, W, jars, bookmarks, history",
        "fn": "oroboro_loop.World.snapshot / restore / persist_memory / load_memory",
        "test": "test_world_snapshot_restore",
    },
    {
        "source": "world/world-model.js",
        "lines": "92-93",
        "text": "bookmark(label) / recall(i)",
        "fn": "oroboro_loop.World.bookmark / recall",
        "test": "test_world_bookmark_recall",
    },
    {
        "source": "world/world-model.js",
        "lines": "95",
        "text": "Store: IndexedDB with localStorage fallback (persistent memory)",
        "fn": "oroboro_loop.load_knowledge / save_knowledge (Python JSON store)",
        "test": "test_heuristics_persist_across_runs",
    },
    {
        "source": "world/world-model.js",
        "lines": "103",
        "text": "recognize(): same-role nodes with close values and similar coupling; jars with the same tags",
        "fn": "oroboro_loop.World.recognize",
        "test": "test_recognize_consolidate_undo",
    },
    {
        "source": "world/world-model.js",
        "lines": "110",
        "text": "consolidate(): merge recognized duplicates, push an undo snapshot",
        "fn": "oroboro_loop.World.consolidate",
        "test": "test_recognize_consolidate_undo",
    },
    {
        "source": "world/world-model.js",
        "lines": "122",
        "text": "undo(): pop the last consolidation snapshot",
        "fn": "oroboro_loop.World.undo",
        "test": "test_recognize_consolidate_undo",
    },
    {
        "source": "world/CONSOLIDATION.md",
        "lines": "6-8",
        "text": "pipeline-reconcile clusters: reconcile_whole_vs_parts, recombine (canonical WorldModel.canonical.pipeline_reconcile)",
        "fn": "oroboro_loop.reconcile / recombine / pipeline",
        "test": "test_pipeline_stages",
    },
    {
        "source": "sim/run_sim.py",
        "lines": "12, 180",
        "text": "Stages (her framework): Isolate -> Reduce -> Process -> Delta Reconcile -> Recombine",
        "fn": "oroboro_loop.pipeline",
        "test": "test_pipeline_stages",
    },
    {
        "source": "sim/history.py",
        "lines": "3-4",
        "text": "Isolate: one sector per decade. Reduce: R0/R1. Recombine and Delta-Reconcile against the whole-history observable.",
        "fn": "oroboro_loop.isolate / reduce / reconcile / recombine / reduce_state",
        "test": "test_reduce_state_r1",
    },
    {
        "source": "sim/oroboro_engine.py",
        "lines": "18, 39-48",
        "text": "S = .30N + .25T + .25C + .20R (Oasis weights)",
        "fn": "oroboro_loop.oasis_salience",
        "test": "test_oasis_salience_and_stressed_weights",
    },
    {
        "source": "sim/oroboro_engine.py",
        "lines": "18, 52",
        "text": "gate: commit if S >= 0.65 else buffer if S >= 0.325 else recycle",
        "fn": "oroboro_loop.gate / gateOf",
        "test": "test_oasis_gates",
    },
    {
        "source": "launcher/engine_sports.js",
        "lines": "1-4, 12",
        "text": "OW={N:.3,T:.25,C:.25,R:.2}; gateOf=S=>S>=P.commit?\"commit\":S>=P.buffer?\"buffer\":\"recycle\"",
        "fn": "oroboro_loop.oasis_from_event / gateOf",
        "test": "test_oasis_from_event_js_port",
    },
    {
        "source": "launcher/engine_sports.js",
        "lines": "20-22",
        "text": "reduceR1: collapse field mass onto the mass-weighted centroid; carried across 5-minute sectors",
        "fn": "oroboro_loop.reduce_state / reduceR1",
        "test": "test_reduce_state_r1",
    },
    {
        "source": "launcher/engine_sports.js",
        "lines": "17, 24",
        "text": "diffuse_step 4-neighbor stencil; Relay damper EMA pressure + shrinking coherence limit",
        "fn": "oroboro_loop.diffuse_step / damper / damper_step",
        "test": "test_diffuse_and_damper",
    },
    {
        "source": "sim/oroboro_engine.py",
        "lines": "19, 92-101",
        "text": "RELAY={alpha:0.35,gain:1,restLevy:10,pressureLimit:0.5}; pr=(1-alpha)*pr+alpha*gain*spike; limit=max(.05,.2-.15*min(1,pr/pressureLimit))",
        "fn": "oroboro_loop.damper_step",
        "test": "test_diffuse_and_damper",
    },
    {
        "source": "caitlynrandels-del/oroboro-redstone-unified:MAPPING.md",
        "lines": "42",
        "text": "S = .30 nov + .25 ten + .25 coh + .20 res (switches to .5/.25/.1/.2 when 1−H > 0.8). Commit if S ≥ 0.65; buffer if S ≥ 0.325; else recycle. Threshold breathes with pressure; buffer at half.",
        "fn": "oroboro_loop.oasis_salience / oasis_weights / gate / gate_thresholds",
        "test": "test_oasis_salience_and_stressed_weights",
    },
    {
        "source": "caitlynrandels-del/oroboro-redstone-unified:MAPPING.md",
        "lines": "43",
        "text": "PrinciplesGate / AdaptOrDie: AcceptHumanPain >0.99→0.9; RerouteFrustration f>0.6 → +0.3f; InternalDiagnosticFirst H<0.3 turns commit into buffer; AdaptOrDie: 2 failures at the same niche force a re-seat",
        "fn": "oroboro_loop.principles_gate / accept_human_pain / reroute_frustration / internal_diagnostic_first / adapt_or_die",
        "test": "test_principles_gate",
    },
    {
        "source": "out/backtests/hindsight-fit/node_graph.json",
        "lines": "formula",
        "text": "p = sigmoid( sal(S)*gate(S)/T_sport * [ w_L*logit(p_launcher) + w_str*((1-α)*strength_walkforward(hl) + α*strength_hindsight) + Σ w_f*feature_f + w_jar*jar + hfa + bias + k_team*(off_home-off_away) ] ), S = Oasis weights · (N,T,C,R)",
        "fn": "oroboro_loop.hindsight_p / logit / sigmoid",
        "test": "test_hindsight_formula",
    },
    {
        "source": "sim/run_sim.py",
        "lines": "50",
        "text": "commit admits 1.0*S, buffer admits 0.5*S (held), recycle 0",
        "fn": "oroboro_loop.admit_weight",
        "test": "test_oasis_gates",
    },
    {
        "source": "out/backtests/2026-12-01 (jars / scored games)",
        "lines": "artifacts",
        "text": "observe() streams ESPN finals + sealed launcher predictions; heuristics = jars/node weights; specifics = per-game records",
        "fn": "oroboro_loop.sports_observer / bundled_heuristics / observe",
        "test": "test_sports_observer_and_knowledge_growth",
    },
]

UNMATCHED = [
    {
        "source": "caitlynrandels-del/oroboro-launcher:PROCESS.md",
        "lines": "1-95",
        "text": "Manual packaging steps oro automates (visionOS Xcode project, rename HTML, serve, deploy).",
        "reason": "Not a model/loop spec. It is the oro packaging playbook; out of scope for oroboro_loop.",
    },
    {
        "source": "launcher/engine_sports.js",
        "lines": "7-28",
        "text": "Full simulate(sd,g) 2-D ChunkGrid runner with arena mesh, sector carry, and JS/Python parity checks against live play-by-play.",
        "reason": "The constituent steps (oasis_from_event, gateOf, diffuse_step, reduceR1, damper) are implemented and tested. The full game-mesh runner remains in the launcher (engine_sports.js / sim/oroboro_engine.py); this package does not re-host play-by-play fixtures.",
    },
    {
        "source": "world/world-model.js",
        "lines": "95-101 plus rink block in recombine",
        "text": "Browser IndexedDB Store; continuous rink puck/skater integration and haptic callback.",
        "reason": "Memory persistence is implemented as JSON (load_knowledge/save_knowledge and World.export_json). Rink physics and device haptics stay in the browser world app; tilt/shake exist here as API counterparts only.",
    },
    {
        "source": "caitlynrandels-del/oroboro-redstone-unified:MAPPING.md",
        "lines": "43 (unmapped rules)",
        "text": "TransparentTransmission, EnforceAutonomy, SpatialSafety (C#).",
        "reason": "The source mapping itself leaves these unmapped: they need payload text and 3-D coordinates this loop does not have.",
    },
]


def unmatched():
    return list(UNMATCHED)


def summary() -> dict:
    n = len(MATCHES)
    u = len(UNMATCHED)
    lines = [
        "# MATCH.md",
        "",
        "**Speculative modeling only.**",
        "",
        f"{n} pseudocode / loop specs are implemented as functions in `oroboro_loop`. {u} items were found and left unmatched (reasons in the second table).",
        "",
        "## Matched",
        "",
        "| # | Source | Lines | Pseudocode | Function | Test |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i, m in enumerate(MATCHES, 1):
        text = m["text"].replace("|", "\\|")
        src = m["source"].replace("|", "\\|")
        lines.append(f"| {i} | `{src}` | {m['lines']} | {text} | `{m['fn']}` | `{m['test']}` |")
    lines += [
        "",
        "## Unmatched",
        "",
        "| Source | Lines | Pseudocode | Reason |",
        "| --- | --- | --- | --- |",
    ]
    for m in UNMATCHED:
        lines.append(
            f"| `{m['source']}` | {m['lines']} | {m['text'].replace('|','\\|')} | {m['reason']} |"
        )
    lines += [
        "",
        "## Install",
        "",
        "Not published to PyPI. From this repo:",
        "",
        "```bash",
        'pip install "git+https://github.com/caitlynrandels-del/oroboro-sports-launcher#subdirectory=packages/oroboro-loop"',
        "```",
        "",
    ]
    return {
        "n_matched": n,
        "n_unmatched": u,
        "markdown": "\n".join(lines) + "\n",
    }
