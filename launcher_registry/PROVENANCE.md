# Provenance audit: Oroboro Launcher widget

Generated 2026-12-02T19:37+00:00 (America/Chicago). Speculative modeling only.

Scope: every repository owned by `caitlynrandels-del` on GitHub on 2 Dec 2026. GitHub lists **43**; **42** are her systems and were audited file by file. The 43rd, `oroboro-sports-launcher`, is this launcher itself and is covered under "Launcher code" below. All 42 audited repos are **public**; **0 are private** (checked through the authenticated GitHub connector and the public API). No repo is a fork.

## Conclusion, plainly

- **Ownership:** every audited repo is owned by her account, and every commit in them is attributed to her account (`caitlynrandels-del`). The one exception is `ORB`, whose 10 commits use a local git identity `Caitl` from her own machine.
- **Commit authorship is not the same as who typed the code.** Many November repos contain text written by AI assistants at her direction (they refer to "Caitlyn's Oroboro architecture", "her repos", "Speculative modeling only"). The column "assistant-text files" counts files with those markers. The August repos (single-file widgets and apps) have none. Treat those repos as hers by ownership and direction, with assistant-written content inside.
- **Third-party code inside her repos:** no `node_modules`, `vendor/` or `.min.js` files are committed. Several single-file apps are compiled builds that bundle **React** and **Tailwind CSS v3.4.18** (both MIT) inside the HTML. Some pages load **Google Fonts**, **three.js r128** (Oro Clinical Interface) or **GSAP** (a saved WHO web page) from CDNs. Study repos keep copied **public reference material** under `sources/` (Wikipedia CC BY-SA 4.0, MIT OCW, PubMed abstracts, PhysioNet dataset pages, a WHO factsheet, NOAA/USGS metadata).
- **Licences:** 19 repos carry an MIT licence naming her ("caitlynrandels-del" or "Caitlyn Connor Randels"). 23 have no licence file, which means all rights reserved by default.

### Launcher code: hers, mine, third-party

| Part of the launcher | Whose | Notes |
|---|---|---|
| `oroboro-core.js` OroboroPipeline (relay), `brain.js` OroboroMind (ORB), `Reusable Simulation Architecture.js` (particle engine), `oroboro-os/oroboro` runtime, Track Generator class | **Hers, verbatim** | Embedded byte-for-byte; the only edit is ORB's last line `window.OroboroMind = …` dropped. |
| Redstone unified circuit, Sky bridge, metastatic cascade model, NaCl mesh (Python) | **Hers, verbatim, fetched live** | Downloaded from her GitHub at tap time and run unmodified in Pyodide. Not copied into the launcher. |
| Sports engine JS, SignalField JS, NaCl mesh JS, State-Engine JS | **Mine: faithful ports of her code** | Source file and line ranges are cited on each card. Sports engine matches the Python reference on all 40 embedded games. |
| UI, learning, registry, data browser, scenario feeds, shims (`THREE.Vector3` stand-in, console/setTimeout capture), demo FSM rules, build and test scripts, sports adapters (`sim/*.py`) | **Mine (executor glue)** | Written in Grok Bot sessions, 1–2 Dec 2026. |
| Logic chains (pseudo-code) for 21 systems | **Mine, describing hers** | Labeled "logic chain (pseudo-code)". Not verified code. Each cites the source file it summarises. |
| Pyodide runtime (MPL-2.0) from cdn.jsdelivr.net | **Third-party** | Loaded only when she taps a Pyodide system. Nothing third-party is bundled in the launcher file. |
| Embedded copies of her files | **Terms note** | The launcher repo is MIT for the executor glue. Her five embedded JS files keep the terms of their source repos: `Track-Generator` and `SimulationEngine…` are MIT; `oroboro-relay`, `oroboro-os` and `ORB` have no licence file, so those three copies are published here as her own work with her approval, not relicensed. |
| Her HTML apps opened in the app frame | **Hers, with bundled React/Tailwind in some** | Fetched from GitHub at tap time; not copied into the launcher. |

### Systems wired: 34 systems and 23 apps

- Live in the browser: 5 her JS verbatim, 4 faithful ports, 4 her Python through Pyodide.
- Logic chain (pseudo-code) only: 21 (Python batch studies, Swift/visionOS, C#, servers, and the two sensitive case repos).
- Apps: 23 of her single-file HTML apps open in a sandboxed frame inside the widget (PWA only).

| System | Repo | Mode | Source |
|---|---|---|---|
| Oroboro Relay core pipeline | `oroboro-relay` | live-verbatim | [oroboro-core.js L1-215](https://github.com/caitlynrandels-del/oroboro-relay/blob/main/oroboro-core.js#L1-L215) |
| ORB OroboroMind | `ORB` | live-verbatim | [ORB/oroboro/brain.js L1-84](https://github.com/caitlynrandels-del/ORB/blob/main/ORB/oroboro/brain.js#L1-L84) |
| Stateful Particle Engine | `SimulationEngine---Template---Stateful-Particle-Engine` | live-verbatim | [src/Reusable Simulation Architecture.js L1-133](https://github.com/caitlynrandels-del/SimulationEngine---Template---Stateful-Particle-Engine/blob/main/src/Reusable%20Simulation%20Architecture.js#L1-L133) |
| Oroboro OS runtime | `oroboro-os` | live-verbatim | [oroboro L1-125](https://github.com/caitlynrandels-del/oroboro-os/blob/main/oroboro#L1-L125) |
| Dynamic Track Generator | `Track-Generator` | live-verbatim | [ORO DYNAMIC TRACK GENERATOR ENGINE L1-65](https://github.com/caitlynrandels-del/Track-Generator/blob/main/ORO%20DYNAMIC%20TRACK%20GENERATOR%20ENGINE#L1-L65) |
| Oroboro Sports engine (NHL/NBA/NFL/MLB/Soccer) | `oroboro-skeletal` | live-port | [skeletal.py L132-180](https://github.com/caitlynrandels-del/oroboro-skeletal/blob/main/skeletal.py#L132-L180) |
| SignalField diffusion (Gene Expression engine) | `SimulationEngine---Template---Stateful-Particle-Engine` | live-port | [Gene Expression Particle Engine L3-30](https://github.com/caitlynrandels-del/SimulationEngine---Template---Stateful-Particle-Engine/blob/main/Gene%20Expression%20Particle%20Engine#L3-L30) |
| NaCl polarity mesh | `oroboro-relay` | live-port | [nacl_polarity_mesh.py L1-85](https://github.com/caitlynrandels-del/oroboro-relay/blob/main/nacl_polarity_mesh.py#L1-L85) |
| State-Engine World / Particle / FSM | `State-Engine-Interface` | live-port | [engine/World.py L8-46](https://github.com/caitlynrandels-del/State-Engine-Interface/blob/main/engine/World.py#L8-L46) |
| Redstone unified circuit | `oroboro-redstone-unified` | live-pyodide | [run.py L1-92](https://github.com/caitlynrandels-del/oroboro-redstone-unified/blob/main/run.py#L1-L92) |
| Sky (Ari AI) bridge demo cycle | `sky-ari-ai` | live-pyodide | [bridge.py L1-90](https://github.com/caitlynrandels-del/sky-ari-ai/blob/main/bridge.py#L1-L90) |
| Metastatic cascade model (sponge on/off) | `metastatic-cascade-analysis` | live-pyodide | [metastatic_cascade_model.py L1-190](https://github.com/caitlynrandels-del/metastatic-cascade-analysis/blob/main/metastatic_cascade_model.py#L1-L190) |
| NaCl polarity mesh (her Python) | `oroboro-relay` | live-pyodide | [nacl_polarity_mesh.py L1-85](https://github.com/caitlynrandels-del/oroboro-relay/blob/main/nacl_polarity_mesh.py#L1-L85) |
| Skeletal chunking pipeline | `oroboro-skeletal` | logic-chain | [skeletal.py L397-573](https://github.com/caitlynrandels-del/oroboro-skeletal/blob/main/skeletal.py#L397-L573) |
| Ice-motion × soundtrack rhythm overlay | `oroboro-skeletal` | logic-chain | [overlay_rhythms.py L783-1060](https://github.com/caitlynrandels-del/oroboro-skeletal/blob/main/overlay_rhythms.py#L783-L1060) |
| oro launcher CLI | `oroboro-launcher` | logic-chain | [oro](https://github.com/caitlynrandels-del/oroboro-launcher/blob/main/oro) |
| Epilepsy relational simulation | `epilepsy-sim` | logic-chain | [code/run_all.py](https://github.com/caitlynrandels-del/epilepsy-sim/blob/main/code/run_all.py) |
| Déjà vu × hive mind × epilepsy tank | `oroboro-dejavu-hivemind-epilepsy` | logic-chain | [sim/engine.py](https://github.com/caitlynrandels-del/oroboro-dejavu-hivemind-epilepsy/blob/main/sim/engine.py) |
| Concurrent 3-D metastasis ecosystem | `oroboro-metastasis-ecosystem` | logic-chain | [bio/code/run_eco.py](https://github.com/caitlynrandels-del/oroboro-metastasis-ecosystem/blob/main/bio/code/run_eco.py) |
| Metastasis wall + ledger | `oroboro-metastasis-wall` | logic-chain | [code/analyze_wall.py](https://github.com/caitlynrandels-del/oroboro-metastasis-wall/blob/main/code/analyze_wall.py) |
| Multi-database cascade v4 | `oroboro-multidb-sim-v4` | logic-chain | [code/harness_v4.py](https://github.com/caitlynrandels-del/oroboro-multidb-sim-v4/blob/main/code/harness_v4.py) |
| Multi-database cascade v3 | `oroboro-multidb-sim-v3` | logic-chain | [code/harness_v3.py](https://github.com/caitlynrandels-del/oroboro-multidb-sim-v3/blob/main/code/harness_v3.py) |
| Prevention paper analysis | `oroboro-prevention-paper` | logic-chain | [scripts/analysis.py](https://github.com/caitlynrandels-del/oroboro-prevention-paper/blob/main/scripts/analysis.py) |
| Oroboro research passes (launch, integrated, consciousness mapping) | `Oroboro` | logic-chain | [research/PIPELINE.md](https://github.com/caitlynrandels-del/Oroboro/blob/main/research/PIPELINE.md) |
| ORB Python core loop + API | `ORB` | logic-chain | [core/oroboro_mind.py](https://github.com/caitlynrandels-del/ORB/blob/main/core/oroboro_mind.py) |
| Case analysis ecosystem tank | `oroboro-case-analysis` | logic-chain | [ecosystem/tank.py](https://github.com/caitlynrandels-del/oroboro-case-analysis/blob/main/ecosystem/tank.py) |
| Public-record sandbox (v1–v4) | `oroboro-peterson-sandbox` | logic-chain | [v4-sandbox-current/scripts/analyze.py](https://github.com/caitlynrandels-del/oroboro-peterson-sandbox/blob/main/v4-sandbox-current/scripts/analyze.py) |
| Colorado water-rights assistant | `colorado-water-rights-assistant` | logic-chain | [server.py L1-40](https://github.com/caitlynrandels-del/colorado-water-rights-assistant/blob/main/server.py#L1-L40) |
| VisionRx Guesstimate (visionOS) | `VisionRxGuesstimate` | logic-chain | [VisionRxGuesstimate/Models/PrescriptionModels.swift](https://github.com/caitlynrandels-del/VisionRxGuesstimate/blob/main/VisionRxGuesstimate/Models/PrescriptionModels.swift) |
| Oroboro Relay visionOS + Swift | `oroboro-relay` | logic-chain | [OroboroRelayVisionOS.swift](https://github.com/caitlynrandels-del/oroboro-relay/blob/main/OroboroRelayVisionOS.swift) |
| Oroboro Unified System index + lexicon | `Oroboro-Unified-System` | logic-chain | [ALL_REPOSITORIES.md](https://github.com/caitlynrandels-del/Oroboro-Unified-System/blob/main/ALL_REPOSITORIES.md) |
| Oro Clinical Simulation Platform (agent-based infection model) | `Simulation-Platform-ORO-` | logic-chain | [Clinical Platform L309-520](https://github.com/caitlynrandels-del/Simulation-Platform-ORO-/blob/main/Clinical%20Platform#L309-L520) |
| Paradox Engine (OroboroSmartMatrix) | `Paradox-Engine-via-Oroboro` | logic-chain | [Paradox Engine CellCELL L1-60](https://github.com/caitlynrandels-del/Paradox-Engine-via-Oroboro/blob/main/Paradox%20Engine%20CellCELL#L1-L60) |
| Sky OASIS ULTIMATE (C# reasoning core) | `sky-ari-ai` | logic-chain | [sky-ari-OASIS-ULTIMATE/CognitiveReasoningCore_REAL.cs L1-200](https://github.com/caitlynrandels-del/sky-ari-ai/blob/main/sky-ari-OASIS-ULTIMATE/CognitiveReasoningCore_REAL.cs#L1-L200) |

## Sensitive data flags

- `epilepsy-sim`: MEDIUM: 2 file(s) of de-identified public patient-level EEG metadata (CHB-MIT subjects are children). Link only.
- `ORB`: LOW: 1 file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.
- `Oroboro`: MEDIUM: 1 file(s) mention the public criminal cases. Link only.
- `Oroboro`: LOW: 1 file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.
- `oroboro-case-analysis`: HIGH: real public criminal cases (homicides; one victim was a child). Link/lookup only; no content embedded; logic chain is structure-only.
- `oroboro-dejavu-hivemind-epilepsy`: MEDIUM: 7 file(s) mention the public criminal cases. Link only.
- `oroboro-dejavu-hivemind-epilepsy`: MEDIUM: 35 file(s) of de-identified public patient-level EEG metadata (CHB-MIT subjects are children). Link only.
- `oroboro-dejavu-hivemind-epilepsy`: LOW: 3 file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.
- `oroboro-launcher`: MEDIUM: 4 personal chat transcript / family file(s). Link only.
- `oroboro-metastasis-wall`: MEDIUM: 2 personal chat transcript / family file(s). Link only.
- `oroboro-multidb-sim-v3`: MEDIUM: 5 file(s) mention the public criminal cases. Link only.
- `oroboro-multidb-sim-v3`: LOW: 1 file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.
- `oroboro-multidb-sim-v4`: MEDIUM: 3 file(s) mention the public criminal cases. Link only.
- `oroboro-multidb-sim-v4`: LOW: 1 file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.
- `oroboro-peterson-sandbox`: HIGH: real public criminal cases (homicides; one victim was a child). Link/lookup only; no content embedded; logic chain is structure-only.
- `oroboro-redstone-unified`: LOW: 1 file(s) contain email/phone/address patterns (mostly public paper or dataset-page contact lines). Link only.
- `oroboro-repo-log`: MEDIUM: 8 file(s) mention the public criminal cases. Link only.
- `oroboro-repo-log`: MEDIUM: 1 personal chat transcript / family file(s). Link only.
- `Oroboro-Unified-System`: MEDIUM: 3 file(s) mention the public criminal cases. Link only.
- `Oroboro-Unified-System`: MEDIUM: 5 personal chat transcript / family file(s). Link only.

Rule applied: flagged files are listed by name with GitHub links only. The widget does not preview them and no Page or public file embeds their content. The two case repos appear as structure-only logic chains.

## Per-repo audit

| Repo | Lang | Licence | Files | Data files (link-only) | Assistant-text files | Third-party signals | Systems / apps |
|---|---|---|---|---|---|---|---|
| [AegisMesh](https://github.com/caitlynrandels-del/AegisMesh) | JavaScript | MIT | 7 | 4 (0) | 0 | — | index.html |
| [BROADWAY-PROJECTION-MASTER](https://github.com/caitlynrandels-del/BROADWAY-PROJECTION-MASTER) | — | MIT | 3 | 2 (0) | 0 | bundled React; Tailwind CSS | Broadway Projection Master |
| [caitlynrandels-del](https://github.com/caitlynrandels-del/caitlynrandels-del) | — | none | 1 | 1 (0) | 1 | — | — |
| [colorado-water-rights-assistant](https://github.com/caitlynrandels-del/colorado-water-rights-assistant) | HTML | none | 3 | 1 (0) | 0 | — | water-rights |
| [dnd_ar_widget](https://github.com/caitlynrandels-del/dnd_ar_widget) | HTML | MIT | 3 | 2 (0) | 0 | — | Hedwig.html |
| [DnD_Widget_ChatGPT](https://github.com/caitlynrandels-del/DnD_Widget_ChatGPT) | HTML | MIT | 2 | 1 (0) | 0 | — | indelx.html |
| [epilepsy-sim](https://github.com/caitlynrandels-del/epilepsy-sim) | Python | none | 112 | 86 (2) | 13 | GSAP; CDN script; Google Fonts (CDN); copied public reference material (web pages, Wikipedia/OCW/PubMed text, dataset pages) under sources/ | epilepsy-sim |
| [Full-Interactive-React-App-Firefly-Edition-](https://github.com/caitlynrandels-del/Full-Interactive-React-App-Firefly-Edition-) | — | MIT | 4 | 2 (0) | 0 | bundled React; Tailwind CSS; Google Fonts (CDN) | Firefly ORB React Mini |
| [Meta-Thesis](https://github.com/caitlynrandels-del/Meta-Thesis) | — | MIT | 3 | 3 (0) | 0 | — | — |
| [metastatic-cascade-analysis](https://github.com/caitlynrandels-del/metastatic-cascade-analysis) | Python | none | 116 | 92 (0) | 9 | — | cascade-model |
| [O.W.L.S](https://github.com/caitlynrandels-del/O.W.L.S) | HTML | none | 2 | 1 (0) | 0 | — | .html |
| [OpenSourceDATASim](https://github.com/caitlynrandels-del/OpenSourceDATASim) | — | MIT | 3 | 2 (0) | 0 | bundled React; Tailwind CSS | DataSim |
| [ORB](https://github.com/caitlynrandels-del/ORB) | HTML | none | 75 | 17 (1) | 0 | Google Fonts (CDN) | orb-mind, orb-core, Index.html, SproutLab.html, CreativeStudio.html |
| [Oroboro](https://github.com/caitlynrandels-del/Oroboro) | Python | MIT | 350 | 278 (2) | 65 | bundled React; Tailwind CSS; Google Fonts (CDN) | oroboro-research, ⬇️-Download-Oroboro_For_My_Daughters.html |
| [oroboro-case-analysis](https://github.com/caitlynrandels-del/oroboro-case-analysis) | Python | none | 434 | 123 (119) | 27 | Wikipedia text | case-analysis |
| [oroboro-dejavu-hivemind-epilepsy](https://github.com/caitlynrandels-del/oroboro-dejavu-hivemind-epilepsy) | HTML | none | 1292 | 1244 (45) | 4 | Wikipedia text; CDN script; copied public reference material (web pages, Wikipedia/OCW/PubMed text, dataset pages) under sources/; ATTRIBUTION.md lists third-party licences (PhysioNet ODC-By / CC BY 4.0, Wikipedia CC BY-SA 4.0, MIT OCW) | dejavu |
| [oroboro-launcher](https://github.com/caitlynrandels-del/oroboro-launcher) | Python | none | 42 | 19 (4) | 3 | — | oro-cli |
| [oroboro-metastasis-ecosystem](https://github.com/caitlynrandels-del/oroboro-metastasis-ecosystem) | Python | none | 232 | 177 (0) | 30 | — | metastasis-eco |
| [oroboro-metastasis-wall](https://github.com/caitlynrandels-del/oroboro-metastasis-wall) | Python | none | 143 | 90 (2) | 22 | copied public reference material (web pages, Wikipedia/OCW/PubMed text, dataset pages) under sources/ | metastasis-wall |
| [oroboro-multidb-sim-v3](https://github.com/caitlynrandels-del/oroboro-multidb-sim-v3) | Python | none | 263 | 171 (6) | 32 | copied public reference material (web pages, Wikipedia/OCW/PubMed text, dataset pages) under sources/ | multidb-v3 |
| [oroboro-multidb-sim-v4](https://github.com/caitlynrandels-del/oroboro-multidb-sim-v4) | Python | none | 205 | 171 (4) | 7 | copied public reference material (web pages, Wikipedia/OCW/PubMed text, dataset pages) under sources/ | multidb-v4 |
| [oroboro-os](https://github.com/caitlynrandels-del/oroboro-os) | TypeScript | none | 6 | 4 (0) | 0 | — | oroboro-os |
| [oroboro-peterson-sandbox](https://github.com/caitlynrandels-del/oroboro-peterson-sandbox) | HTML | none | 222 | 37 (37) | 36 | — | peterson-sandbox |
| [oroboro-prevention-paper](https://github.com/caitlynrandels-del/oroboro-prevention-paper) | — | none | 5 | 4 (0) | 0 | — | prevention |
| [oroboro-redstone-unified](https://github.com/caitlynrandels-del/oroboro-redstone-unified) | Python | none | 23 | 17 (1) | 10 | — | redstone-unified |
| [oroboro-relay](https://github.com/caitlynrandels-del/oroboro-relay) | Swift | none | 13 | 4 (0) | 2 | — | relay-core, nacl-mesh, nacl-mesh-py, relay-visionos, index.html, index.html |
| [oroboro-repo-log](https://github.com/caitlynrandels-del/oroboro-repo-log) | — | none | 11 | 10 (9) | 6 | Wikipedia text | — |
| [oroboro-skeletal](https://github.com/caitlynrandels-del/oroboro-skeletal) | — | none | 17 | 4 (0) | 5 | — | sports-engine, skeletal-pipeline, rhythm-overlay |
| [Oroboro-Unified-System](https://github.com/caitlynrandels-del/Oroboro-Unified-System) | HTML | none | 23 | 22 (8) | 18 | — | unified-index, index.html |
| [Oroboro-Widgets-KISS-Style-...](https://github.com/caitlynrandels-del/Oroboro-Widgets-KISS-Style-...) | HTML | MIT | 5 | 2 (0) | 0 | — | MetaWidget.html, Index.html |
| [Oroboro_Auto](https://github.com/caitlynrandels-del/Oroboro_Auto) | HTML | MIT | 5 | 2 (0) | 0 | bundled React; Tailwind CSS; Google Fonts (CDN) | index.html |
| [Orroboro-Wildfire-Sim-3D-Spatial-](https://github.com/caitlynrandels-del/Orroboro-Wildfire-Sim-3D-Spatial-) | HTML | MIT | 3 | 2 (0) | 0 | bundled React; Tailwind CSS; Google Fonts (CDN) | Oroboro-Wildfire-3D-Spatial.html |
| [Paradox-Engine-via-Oroboro](https://github.com/caitlynrandels-del/Paradox-Engine-via-Oroboro) | — | MIT | 3 | 2 (0) | 0 | — | paradox-engine |
| [Simulation-Platform-ORO-](https://github.com/caitlynrandels-del/Simulation-Platform-ORO-) | — | MIT | 4 | 2 (0) | 0 | three.js; CDN script | clinical-platform, Oro Clinical Interface |
| [SimulationEngine---Template---Stateful-Particle-Engine](https://github.com/caitlynrandels-del/SimulationEngine---Template---Stateful-Particle-Engine) | JavaScript | MIT | 12 | 8 (0) | 0 | — | particle-engine, signalfield |
| [sky-ari-ai](https://github.com/caitlynrandels-del/sky-ari-ai) | HTML | none | 76 | 33 (0) | 9 | bundled React; Tailwind CSS; Google Fonts (CDN) | sky-bridge, sky-oasis-unity, Sky-Ari-Oasis-Roadmap.html |
| [State-Engine-Interface](https://github.com/caitlynrandels-del/State-Engine-Interface) | Python | MIT | 9 | 2 (0) | 0 | — | state-engine |
| [The-Live-Rig-Power-Play](https://github.com/caitlynrandels-del/The-Live-Rig-Power-Play) | HTML | MIT | 3 | 2 (0) | 0 | bundled React; Tailwind CSS; Google Fonts (CDN) | Etulosba-Supreme-Midi-Visualizer.html |
| [Track-Generator](https://github.com/caitlynrandels-del/Track-Generator) | — | MIT | 3 | 2 (0) | 0 | — | track-generator |
| [VisionRxGuesstimate](https://github.com/caitlynrandels-del/VisionRxGuesstimate) | Swift | none | 8 | 1 (0) | 0 | — | visionrx |
| [Wattson-Widget](https://github.com/caitlynrandels-del/Wattson-Widget) | HTML | MIT | 3 | 2 (0) | 0 | — | index.html |
| [wii](https://github.com/caitlynrandels-del/wii) | HTML | MIT | 3 | 2 (0) | 0 | — | index.html |

Full per-file detail (entry points, third-party file paths, data index) is in `registry.json` and `data_index.json`.

## Method

- `git pull` of all 42 local clones on 2 Dec 2026; repo list, visibility, licence and contributors from the GitHub API.
- `audit.py` walks every tracked file: type sniffing (including extensionless files), entry points, bundled-library banners, CDN references, email/phone/address/SSN patterns, and legal/medical/personal keywords.
- Box runs (2 Dec 2026): her relay pipeline (Node), Oroboro OS runtime (Node), NaCl mesh, redstone `run.py --seed 7`, Sky bridge, metastatic cascade model, skeletal pipeline and 25 skeletal unit tests (all pass). Outputs are in `box_runs/`.
