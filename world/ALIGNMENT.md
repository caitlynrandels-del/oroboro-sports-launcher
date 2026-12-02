# WORLD_MODEL alignment

Speculative modeling only. WORLD_MODEL = input: physical_interaction · output: environmental_response · observer: user · state: continuous · relationships: dynamic · memory: persistent.

43 repos (all caitlynrandels-del public repos, cloned/pulled 2 Dec 2026, including oroboro-world). Levels come from a keyword scan of code and docs: S=strong, P=partial, w=weak, -=none. Observer is the user in every repo that has any interface.

**Provenance:** authorship checked from commit authors. All repos are her account/name except `ORB` (one commit under a local git identity `Caitl <caitl@local.invalid>`, treated as hers but unconfirmed by account). Link-only (no code, files or pseudo-code beyond structure): oroboro-case-analysis, oroboro-peterson-sandbox, oroboro-dejavu-hivemind-epilepsy, epilepsy-sim (child EEG metadata). Where sources conflict, the world model uses logic chains, not copied code.

## Coverage

- **input**: 11 strong, 5 partial. Strong: ORB, Oroboro, Oroboro_Auto, Orroboro-Wildfire-Sim-3D-Spatial-, The-Live-Rig-Power-Play, oroboro-case-analysis, oroboro-dejavu-hivemind-epilepsy, oroboro-metastasis-ecosystem, oroboro-metastasis-wall, oroboro-repo-log, sky-ari-ai
- **output**: 13 strong, 11 partial. Strong: ORB, Oroboro, Orroboro-Wildfire-Sim-3D-Spatial-, SimulationEngine---Template---Stateful-Particle-Engine, State-Engine-Interface, epilepsy-sim, metastatic-cascade-analysis, oroboro-case-analysis, oroboro-dejavu-hivemind-epilepsy, oroboro-metastasis-ecosystem, oroboro-peterson-sandbox, oroboro-repo-log...
- **state**: 17 strong, 7 partial. Strong: Oroboro, Oroboro-Unified-System, epilepsy-sim, metastatic-cascade-analysis, oroboro-case-analysis, oroboro-dejavu-hivemind-epilepsy, oroboro-metastasis-ecosystem, oroboro-metastasis-wall, oroboro-multidb-sim-v3, oroboro-multidb-sim-v4, oroboro-peterson-sandbox, oroboro-redstone-unified...
- **relationships**: 24 strong, 3 partial. Strong: AegisMesh, O.W.L.S, ORB, Oroboro, Oroboro-Unified-System, Oroboro_Auto, Orroboro-Wildfire-Sim-3D-Spatial-, The-Live-Rig-Power-Play, epilepsy-sim, metastatic-cascade-analysis, oroboro-case-analysis, oroboro-dejavu-hivemind-epilepsy...
- **memory**: 15 strong, 8 partial. Strong: ORB, Oroboro, Oroboro-Unified-System, epilepsy-sim, metastatic-cascade-analysis, oroboro-case-analysis, oroboro-dejavu-hivemind-epilepsy, oroboro-metastasis-ecosystem, oroboro-metastasis-wall, oroboro-multidb-sim-v3, oroboro-multidb-sim-v4, oroboro-peterson-sandbox...

## Gaps
- **input (physical interaction)** is the thinnest field: few repos use touch, tilt, MIDI or sensors; the world app adds tilt, shake, long-press and haptics itself.
- No repo has haptics; none persist to IndexedDB except via localStorage in a few single-file apps.
- Hockey/sports data lives only in the sports launcher repo.

## Per repo

| repo | handling | in | out | state | rel | mem | key files |
|---|---|---|---|---|---|---|---|
| [AegisMesh](https://github.com/caitlynrandels-del/AegisMesh) | reusable | w | P | P | S | w | sky-logistics-app/app.js, sky-logistics-app/index.html |
| [BROADWAY-PROJECTION-MASTER](https://github.com/caitlynrandels-del/BROADWAY-PROJECTION-MASTER) | reusable | w | w | - | w | - | README.md |
| [DnD_Widget_ChatGPT](https://github.com/caitlynrandels-del/DnD_Widget_ChatGPT) | reusable | w | - | - | - | P | indelx.html |
| [Full-Interactive-React-App-Firefly-Edition-](https://github.com/caitlynrandels-del/Full-Interactive-React-App-Firefly-Edition-) | reusable | - | w | - | - | w | README.md |
| [Meta-Thesis](https://github.com/caitlynrandels-del/Meta-Thesis) | reusable | - | - | - | - | - |  |
| [O.W.L.S](https://github.com/caitlynrandels-del/O.W.L.S) | reusable | - | w | w | S | - | .html |
| [ORB](https://github.com/caitlynrandels-del/ORB) | reusable | S | S | P | S | S | ORB/CreativeStudio.html, ORB/SproutLab.html, docs/experiments/Index.html |
| [OpenSourceDATASim](https://github.com/caitlynrandels-del/OpenSourceDATASim) | reusable | P | w | w | w | w | README.md |
| [Oroboro](https://github.com/caitlynrandels-del/Oroboro) | reusable | S | S | S | S | S | research/combined-report/pdf-pages/view.html, research/magnetic-launch/outputs/light_sail_push.json, research/magnetic-launch/outputs/redstone_repeater_comparator.json |
| [Oroboro-Unified-System](https://github.com/caitlynrandels-del/Oroboro-Unified-System) | reusable | P | P | S | S | S | README.md, publications/AUDIT_LOG.md, publications/Concurrent_3D_Metastasis_Ecosystem_Bio_Grounded.md |
| [Oroboro-Widgets-KISS-Style-...](https://github.com/caitlynrandels-del/Oroboro-Widgets-KISS-Style-...) | reusable | w | - | - | - | w | MetaWidget.html |
| [Oroboro_Auto](https://github.com/caitlynrandels-del/Oroboro_Auto) | reusable | S | P | P | S | P | oroboro-netlify-drop/index.html |
| [Orroboro-Wildfire-Sim-3D-Spatial-](https://github.com/caitlynrandels-del/Orroboro-Wildfire-Sim-3D-Spatial-) | reusable | S | S | P | S | P | Oroboro-Wildfire-3D-Spatial.html |
| [Paradox-Engine-via-Oroboro](https://github.com/caitlynrandels-del/Paradox-Engine-via-Oroboro) | reusable | w | w | - | - | - | README.md |
| [Simulation-Platform-ORO-](https://github.com/caitlynrandels-del/Simulation-Platform-ORO-) | reusable | - | w | w | w | w | README.md |
| [SimulationEngine---Template---Stateful-Particle-Engine](https://github.com/caitlynrandels-del/SimulationEngine---Template---Stateful-Particle-Engine) | reusable | w | S | P | P | w | README.md, src/Reusable Simulation Architecture.js, stateful_particle_engine_application.txt |
| [State-Engine-Interface](https://github.com/caitlynrandels-del/State-Engine-Interface) | reusable | - | S | P | w | P | api/oroboro_api.py, engine/World.py, engine/particle.py |
| [The-Live-Rig-Power-Play](https://github.com/caitlynrandels-del/The-Live-Rig-Power-Play) | reusable | S | P | P | S | w | Etulosba-Supreme-Midi-Visualizer.html |
| [Track-Generator](https://github.com/caitlynrandels-del/Track-Generator) | reusable | - | P | w | w | - | README.md |
| [VisionRxGuesstimate](https://github.com/caitlynrandels-del/VisionRxGuesstimate) | reusable | w | w | - | - | - | README.md, VisionRxGuesstimate/Views/AstigmatismTestView.swift |
| [Wattson-Widget](https://github.com/caitlynrandels-del/Wattson-Widget) | reusable | - | - | w | w | w | index.html |
| [caitlynrandels-del](https://github.com/caitlynrandels-del/caitlynrandels-del) | reusable | - | - | - | P | - | README.md |
| [colorado-water-rights-assistant](https://github.com/caitlynrandels-del/colorado-water-rights-assistant) | reusable | w | w | - | w | w | README.md, index.html |
| [dnd_ar_widget](https://github.com/caitlynrandels-del/dnd_ar_widget) | reusable | - | - | - | - | - |  |
| [epilepsy-sim](https://github.com/caitlynrandels-del/epilepsy-sim) | link-only/pseudo-code only | w | S | S | S | S | link only |
| [metastatic-cascade-analysis](https://github.com/caitlynrandels-del/metastatic-cascade-analysis) | reusable | - | S | S | S | S | papers/v4/build_v4.py, papers/v5/build_v5.py, papers/v5/view.html |
| [oroboro-case-analysis](https://github.com/caitlynrandels-del/oroboro-case-analysis) | link-only/pseudo-code only | S | S | S | S | S | link only |
| [oroboro-dejavu-hivemind-epilepsy](https://github.com/caitlynrandels-del/oroboro-dejavu-hivemind-epilepsy) | link-only/pseudo-code only | S | S | S | S | S | link only |
| [oroboro-launcher](https://github.com/caitlynrandels-del/oroboro-launcher) | reusable | P | P | - | S | P | PROCESS.md, oro-v2/lib/gen_xcode.py |
| [oroboro-metastasis-ecosystem](https://github.com/caitlynrandels-del/oroboro-metastasis-ecosystem) | reusable | S | S | S | S | S | bio/launcher/logs/eco-bio_manifest.json, launcher-only-rerun/out/manifest.json, paper/Concurrent_3D_Metastasis_Ecosystem_Bio_Grounded.txt |
| [oroboro-metastasis-wall](https://github.com/caitlynrandels-del/oroboro-metastasis-wall) | reusable | S | P | S | S | S | RESULTS_SUMMARY.md, code/midi_wall.py, code/wall.py |
| [oroboro-multidb-sim-v3](https://github.com/caitlynrandels-del/oroboro-multidb-sim-v3) | reusable | w | P | S | S | S | archive/oroboro-prevention-sim/REPO_REVIEW.md, archive/oroboro-prevention-sim/paper/build_paper.py, code/oro_cascade.py |
| [oroboro-multidb-sim-v4](https://github.com/caitlynrandels-del/oroboro-multidb-sim-v4) | reusable | - | w | S | S | S | README.md, code/_prelayers.py, code/calibrate_v4.py |
| [oroboro-os](https://github.com/caitlynrandels-del/oroboro-os) | reusable | P | - | w | P | w | README.md, docs/Avalanche_Devils_Seating_Nodes_Overlays.md, docs/Epic_Universe_Correlation_Pipeline.md |
| [oroboro-peterson-sandbox](https://github.com/caitlynrandels-del/oroboro-peterson-sandbox) | link-only/pseudo-code only | - | S | S | S | S | link only |
| [oroboro-prevention-paper](https://github.com/caitlynrandels-del/oroboro-prevention-paper) | reusable | - | - | - | - | - |  |
| [oroboro-redstone-unified](https://github.com/caitlynrandels-del/oroboro-redstone-unified) | reusable | - | - | S | S | P | life_chance.py, review/results.json, unified.py |
| [oroboro-relay](https://github.com/caitlynrandels-del/oroboro-relay) | reusable | w | P | S | S | P | OroboroRelayVisionOS.swift, metastasis-sim/index.html, nacl_polarity_mesh.py |
| [oroboro-repo-log](https://github.com/caitlynrandels-del/oroboro-repo-log) | reusable | S | S | S | S | S | GitHub_Additions_2026-11-28.txt, chat-exports/Pip_Window_Full_Chat.txt |
| [oroboro-skeletal](https://github.com/caitlynrandels-del/oroboro-skeletal) | reusable | w | P | S | S | P | convert_spotify.py, skeletal.py, tempo_mood.py |
| [oroboro-world](https://github.com/caitlynrandels-del/oroboro-world) | reusable | P | P | S | S | S | oroboro-world.html |
| [sky-ari-ai](https://github.com/caitlynrandels-del/sky-ari-ai) | reusable | S | S | S | S | S | CombinedAiSalience.txt, Sky-Ari-Oasis-Roadmap.html |
| [wii](https://github.com/caitlynrandels-del/wii) | reusable | w | - | w | - | - | index.html |
