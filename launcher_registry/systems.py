"""Curated system registry for the Oroboro Launcher widget (glue written by Grok Bot executor, 2 Dec 2026).
mode: live-verbatim | live-port | live-pyodide | app-frame | logic-chain
Speculative modeling only."""
GH='https://github.com/caitlynrandels-del'
def src(repo,path,lines=''): return {'repo':repo,'path':path,'lines':lines,'url':f"{GH}/{repo}/blob/main/{path.replace(' ','%20')}"+(f"#L{lines.replace('-','-L')}" if lines else '')}
S=[]
def add(**k): S.append(k)
# ---------- LIVE: her JS run verbatim in the browser ----------
add(id='relay-core',name='Oroboro Relay core pipeline',repo='oroboro-relay',mode='live-verbatim',sources=[src('oroboro-relay','oroboro-core.js','1-215')],
 what='Dictator → Transcriber → Levy → damped pressure → per-sector delta vs Nexus → mesh consensus isolate → recombine → Genesis mirror. Her OroboroPipeline class, embedded byte-for-byte.',
 params={'alpha':0.35,'gain':1.0,'restLevy':10,'pressureLimit':0.5,'ticks':6},
 glue='Scenario feed (3 ATC sectors, radio lines, drifted local copies) written by the executor.',
 cmd='node -e "const m=require(\'./oroboro-core.js\');const p=new m.OroboroPipeline();console.log(p.tick([\'mayday\'],{}))"', box='relay_core_node')
add(id='orb-mind',name='ORB OroboroMind',repo='ORB',mode='live-verbatim',sources=[src('ORB','ORB/oroboro/brain.js','1-84')],
 what='perceive → interpret (intent/mood) → connect → remember → updateState → act → reflect. Her class, embedded verbatim (the final window.OroboroMind line is replaced by a local binding).',
 params={'events':6},glue='Event script (move / interaction / discovery) written by the executor.')
add(id='particle-engine',name='Stateful Particle Engine',repo='SimulationEngine---Template---Stateful-Particle-Engine',mode='live-verbatim',
 sources=[src('SimulationEngine---Template---Stateful-Particle-Engine','src/Reusable Simulation Architecture.js','1-133')],
 what='idle → pulling → exploding state machine with ember particles (prey/predator), drag, gravity, ground bounce. Her SimulationEngine class verbatim.',
 params={'maxIdleDuration':2,'pullingDuration':1,'explodingDuration':1.5,'particleCount':40,'seconds':8},glue='Tick loop at 60 Hz and the summary counters are executor glue.')
add(id='oroboro-os',name='Oroboro OS runtime',repo='oroboro-os',mode='live-verbatim',sources=[src('oroboro-os','oroboro','1-125')],
 what='Genesis → Nexus register programs → Transcriber ingest speech → Levy assess → prediction model + Avalanche 10/28 experience → memory → blender recombines chronicle lines. Her Node runtime verbatim.',
 params={'speed':10},glue='console.log capture and a setTimeout speed-up shim (speed × faster) are executor glue.',cmd='node oroboro',box='oroboro_os_runtime')
add(id='track-generator',name='Dynamic Track Generator',repo='Track-Generator',mode='live-verbatim',sources=[src('Track-Generator','ORO DYNAMIC TRACK GENERATOR ENGINE','1-65')],
 what='Bounded random control points → closed loop back to origin sector (CatmullRom track). Her class verbatim.',params={'nodes':9},
 glue='A 6-line THREE.Vector3 stand-in (x, y, z, clone) replaces three.js, written by the executor; the scene/TubeGeometry method is not called.')
# ---------- LIVE: faithful JS ports (executor) ----------
add(id='sports-engine',name='Oroboro Sports engine (NHL/NBA/NFL/MLB/Soccer)',repo='oroboro-skeletal',mode='live-port',
 sources=[src('oroboro-skeletal','skeletal.py','132-180'),src('oroboro-skeletal','diffusion.py','60-75'),src('oroboro-relay','oroboro-core.js','150-205'),src('oroboro-sports-launcher','sim/oroboro_engine.py')],
 what='ChunkGrid.locate → Oasis gate (commit/buffer/recycle) → 2-D diffuse_step → R0 full field vs R1 reduced → Relay damper limit → coherence verdict.',
 params={'sport':'NHL','game':'AVALANCHE_1028'},glue='JS port and sport adapters by the executor. Parity vs the Python reference: 40 of 40 embedded games, largest peak difference 1.4e-9.',
 cmd='./run.sh  (in oroboro-sports-launcher)',box='sports')
add(id='signalfield',name='SignalField diffusion (Gene Expression engine)',repo='SimulationEngine---Template---Stateful-Particle-Engine',mode='live-port',
 sources=[src('SimulationEngine---Template---Stateful-Particle-Engine','Gene Expression Particle Engine','3-30')],
 what='emit activator/repressor at (x, y) → periodic 4-neighbour average → field*(1−decay−diff) + avg*diff, activator D=0.15 decay=0.02, repressor D=0.25 decay=0.015.',
 params={'res':40,'steps':30,'amount':100},glue='Line-for-line JS port of emit() and diffuse() step (lines 13-30); the boundary-kill lines after 30 are not ported.')
add(id='nacl-mesh',name='NaCl polarity mesh',repo='oroboro-relay',mode='live-port',sources=[src('oroboro-relay','nacl_polarity_mesh.py','1-85')],
 what='IonicOrigin(Na+1, Cl−1) → edges → opposite charge locks (membrane_lock) → Levy weight 0.999 → consensus → optional flip_all + re_stabilize.',
 params={'invert':True},glue='Line-for-line JS port. Box run of her Python prints "[Transcriber] [Nexus] 2 locked edges"; the port must print the same.',cmd='python3 nacl_polarity_mesh.py',box='nacl_polarity_mesh')
add(id='state-engine',name='State-Engine World / Particle / FSM',repo='State-Engine-Interface',mode='live-port',
 sources=[src('State-Engine-Interface','engine/World.py','8-46'),src('State-Engine-Interface','engine/particle.py','10-71'),src('State-Engine-Interface','engine/state.py','8-31')],
 what='World.step: every particle observes neighbours within radius 15 → evaluate (memory trace, FSM transition) → update position with wall reflection → tick.',
 params={'particles':30,'steps':50},glue='Faithful JS port. Her template defines no transitions; the demo IDLE→NEAR (nearby>0) and NEAR→IDLE rules are executor glue.')
# ---------- LIVE via Pyodide: her Python, unmodified, in the browser ----------
add(id='redstone-unified',name='Redstone unified circuit',repo='oroboro-redstone-unified',mode='live-pyodide',
 sources=[src('oroboro-redstone-unified','run.py','1-92'),src('oroboro-redstone-unified','unified.py','1-306'),src('oroboro-redstone-unified','redstone.py','1-342'),src('oroboro-redstone-unified','life_chance.py','1-197')],
 what='Only redstone primitives (lever, dust, torch, repeater, comparator, observer, fuzzy gate, fixSyntax channel) wired into one circuit of the Oroboro hub; run.py prints a <120-char nonsense stream.',
 params={'seed':7},files=['run.py','unified.py','redstone.py','life_chance.py','life_chance.json'],entry='run.py',argv=['--seed','{seed}'],cmd='python3 run.py --seed 7',box='redstone_unified')
add(id='sky-bridge',name='Sky (Ari AI) bridge demo cycle',repo='sky-ari-ai',mode='live-pyodide',sources=[src('sky-ari-ai','bridge.py','1-90')],
 what='Node → Event → Decision (options, predicted outcomes, selected action) → Memory (result, lesson learned).',params={},files=['bridge.py'],entry='bridge.py',argv=[],cmd='python3 bridge.py',box='sky_ari_bridge')
add(id='cascade-model',name='Metastatic cascade model (sponge on/off)',repo='metastatic-cascade-analysis',mode='live-pyodide',sources=[src('metastatic-cascade-analysis','metastatic_cascade_model.py','1-190')],
 what='Cells disseminate → SpongeCompartment absorbs → dormancy/colonisation per cancer type → matched sponge-on vs sponge-off comparison (demo scale).',
 params={},files=['metastatic_cascade_model.py'],entry='metastatic_cascade_model.py',argv=[],packages=['numpy'],cmd='python3 metastatic_cascade_model.py',box='metastatic_cascade',
 note='Demo scale prints 0.000 eliminations for all 5 types on the box; that is what her script outputs at that scale.')
add(id='nacl-mesh-py',name='NaCl polarity mesh (her Python)',repo='oroboro-relay',mode='live-pyodide',sources=[src('oroboro-relay','nacl_polarity_mesh.py','1-85')],
 what='Same as the NaCl port, but her own Python file run unmodified.',params={},files=['nacl_polarity_mesh.py'],entry='nacl_polarity_mesh.py',argv=[],cmd='python3 nacl_polarity_mesh.py',box='nacl_polarity_mesh')
# ---------- LOGIC CHAINS (pseudo-code) for systems that cannot run in the browser ----------
LC=lambda *s: list(s)
add(id='skeletal-pipeline',name='Skeletal chunking pipeline',repo='oroboro-skeletal',mode='logic-chain',sources=[src('oroboro-skeletal','skeletal.py','397-573')],
 why='Python + SVG writer; core pieces (ChunkGrid, diffusion) are already live in the Sports engine.',cmd='python3 skeletal.py && python3 -m unittest test_skeletal test_diffusion test_tempo_mood',box='skeletal',
 chain=LC('frame ← load_example(joints)','grid ← ChunkGrid(4×4 over x,z)','whole ← whole_system_metrics(frame)','for chunk in grid: part[chunk] ← process_independent(joints in chunk)','remainder ← crossing_bone_lengths(bones that cross chunks)','obs ← recombine(parts, remainder); assert obs == whole','mesh_consensus: isolate empty/degraded chunks','movement_layer(prev_frame) → mean joint travel','render_svg(top-down wireframe)'))
add(id='rhythm-overlay',name='Ice-motion × soundtrack rhythm overlay',repo='oroboro-skeletal',mode='logic-chain',sources=[src('oroboro-skeletal','overlay_rhythms.py','783-1060'),src('oroboro-skeletal','tempo_mood.py','1-439')],
 why='Needs ffmpeg, a highlight video and audio files on disk.',cmd='python3 overlay_rhythms.py',
 chain=LC('video → motion_from_video (frame differencing, 4×4 tile grid)','detect_cuts (spikes over rolling median) → mask_and_smooth','audio → onset envelope → bpm_from_onset','zscore both → xcorr_at_lags; block_shuffle null','windowed_matches → merge spans → plots','label every result as correlation only, no song-to-play claim'))
add(id='oro-cli',name='oro launcher CLI',repo='oroboro-launcher',mode='logic-chain',sources=[src('oroboro-launcher','oro'),src('oroboro-launcher','PROCESS.md')],
 why='Bash CLI; serves pages and builds visionOS apps on a Mac with Xcode.',cmd='./oro doctor && ./oro serve <file.html>',box='sports',
 chain=LC('oro doctor → check python3, node, xcodebuild','oro fix <file> → give HTML a .html name','oro serve <file> → local http server','oro xcode <swift folder> → lib/gen_xcode.py → .xcodeproj','oro run → build + launch in visionOS simulator (Mac only)'))
add(id='epilepsy-sim',name='Epilepsy relational simulation',repo='epilepsy-sim',mode='logic-chain',sources=[src('epilepsy-sim','code/run_all.py'),src('epilepsy-sim','code/epi_core.py')],
 why='1.13 M person-runs; Python/NumPy batch study.',cmd='python3 code/preflight.py && python3 code/run_all.py',
 chain=LC('person ← 1–4 foci; medication damps foci','for day in 730: triggers (missed dose, stress, sleep, alcohol, weather, music) raise firing','discharge escapes? → recruit → seizure','sponge absorbs escaped activity and re-wake attempts','whole-brain run == sum of parts (delta reconciliation), checked every run','cell shading bands dark/blue/amber/red; whole = Σ parts','117 conditions, stop at Wilson half-width ≤ 0.01'),
 last='Recorded in repo RESULTS_SUMMARY.md: 117 conditions, 1.13 M person-runs, preflight 50/50 PASS; missed medication was the largest driver (about +7 points seizure-free when removed).')
add(id='dejavu',name='Déjà vu × hive mind × epilepsy tank',repo='oroboro-dejavu-hivemind-epilepsy',mode='logic-chain',sources=[src('oroboro-dejavu-hivemind-epilepsy','sim/engine.py'),src('oroboro-dejavu-hivemind-epilepsy','sim/full_sweep.py')],
 why='Python sweep over 3-D coupled oscillator regions.',cmd='python3 sim/run_v1.py && python3 sim/full_sweep.py',
 chain=LC('regions ← 3-D coupled Kuramoto oscillators','snapshot ← freeze tank; all agents decide from snapshot; apply together','strings stretch / snap / lock (Hebbian)','cilia carpets sweep or trap packets','familiarity high & recollection low → déjà-vu event','ictal tipping in mesial temporal regions','shade bands: whole == Σ regions every step'),
 last='Recorded in repo RESULTS_SUMMARY.md: 198 public CHB-MIT seizures parsed (median 45.5 s); ictal theta R 0.54 vs interictal 0.44.')
add(id='metastasis-eco',name='Concurrent 3-D metastasis ecosystem',repo='oroboro-metastasis-ecosystem',mode='logic-chain',sources=[src('oroboro-metastasis-ecosystem','bio/code/run_eco.py'),src('oroboro-metastasis-ecosystem','bio/code/eco.py')],
 why='Python batch: 242,000 tanks.',cmd='python3 bio/code/preflight.py && python3 bio/code/run_eco.py',
 chain=LC('tank ← organs with physiological niches + ciliated lining','cells disseminate concurrently in 3-D','sponge compartment absorbs; dormancy vs colonise','redstone torch clamps out-of-range params','monthly delta reconciliation + shade reconciliation','34 arms, adaptive seeds to half-width 0.01'),
 last='Recorded in repo bio/RESULTS_SUMMARY.md: 34 arms, 242,000 tanks, 29.04 M shade checks, 0 reconciliation failures; tuned held-out loss 10.98 (from 14.63).')
add(id='metastasis-wall',name='Metastasis wall + ledger',repo='oroboro-metastasis-wall',mode='logic-chain',sources=[src('oroboro-metastasis-wall','code/analyze_wall.py'),src('oroboro-metastasis-wall','code/ledger.py')],
 why='Python batch: 30,000 paired tanks.',cmd='python3 code/preflight_wall.py && python3 code/run_wall.py',
 chain=LC('pair ← (injected, baseline) tanks with same seed','sample 24 candidate inputs (p=0.5 each), act simultaneously','ledger coupling optional','monthly delta + shade reconciliation','paired difference with 95% CI'),
 last='Recorded in repo RESULTS_SUMMARY.md: 15,000 pairs; overt_any 0.1896 → 0.1352 (−0.0544 [−0.0583, −0.0505]); 3.6 M reconciliation checks, 0 failures.')
add(id='multidb-v4',name='Multi-database cascade v4',repo='oroboro-multidb-sim-v4',mode='logic-chain',sources=[src('oroboro-multidb-sim-v4','code/harness_v4.py'),src('oroboro-multidb-sim-v4','code/run_sweep_v4.py')],
 why='Python calibration + sweep chains.',cmd='bash code/run_calib_chain_v4.sh && bash code/run_sweep_chain_v4.sh',
 chain=LC('targets ← MSK-MET, MetMap 500, metsDB, TCGA, SEER aggregates','calibrate 16 scenarios from raw public files','update sequence on every parameter path; torch validates','sponge ON/OFF at equal precision (half-width ≤ 0.01)','determinism + v3 reproducibility checks'),
 last='Recorded in repo RESULTS_SUMMARY.md: determinism 0/200 mismatches; sponge disabled equals absent 0/100.')
add(id='multidb-v3',name='Multi-database cascade v3',repo='oroboro-multidb-sim-v3',mode='logic-chain',sources=[src('oroboro-multidb-sim-v3','code/harness_v3.py')],
 why='Python calibration chain (v4 predecessor).',cmd='bash code/run_calib_chain.sh',
 chain=LC('same as v4 without the rebuilt targets','Wilson CIs; paired same-seed bootstraps (1,000 resamples)'),last='See repo RESULTS_SUMMARY.md.')
add(id='prevention',name='Prevention paper analysis',repo='oroboro-prevention-paper',mode='logic-chain',sources=[src('oroboro-prevention-paper','scripts/analysis.py')],
 why='Python analysis script over recorded sim outputs.',cmd='python3 scripts/analysis.py',
 chain=LC('load recorded prevention-sim outputs','compare arms','write analysis/ tables'))
add(id='oroboro-research',name='Oroboro research passes (launch, integrated, consciousness mapping)',repo='Oroboro',mode='logic-chain',
 sources=[src('Oroboro','research/PIPELINE.md'),src('Oroboro','research/combined-report/integrated-pass/integrated_pass.py'),src('Oroboro','research/magnetic-launch/scripts/run_magnetic_launch_case_study.py')],
 why='29 Python scripts and one JS relay driver; batch studies.',cmd='python3 research/combined-report/integrated-pass/integrated_pass.py',
 chain=LC('Genesis → parts (state reduction)','Oasis salience gate (commit 0.65 / buffer / recycle)','PrinciplesGate','NaCl polarity seat → mesh consensus','Dictator → Transcriber → Levy','Nexus register + recombine','damped delta reconciliation → homeostasis → next Oasis threshold','checks: whole == decomposed, census, Levy, consensus, Genesis closure'))
add(id='orb-core',name='ORB Python core loop + API',repo='ORB',mode='logic-chain',sources=[src('ORB','core/oroboro_mind.py'),src('ORB','ORB/oroboro/core_loop.py'),src('ORB','api_server.py')],
 why='Python + pygame/MIDI bridges; the JS mind is live separately.',cmd='python3 api_server.py',
 chain=LC('input (keyboard / MIDI) → events','mind loop: perceive → interpret → remember → act','entity system + memory','game world/UI update'))
add(id='case-analysis',name='Case analysis ecosystem tank',repo='oroboro-case-analysis',mode='logic-chain',sensitive=True,sources=[src('oroboro-case-analysis','ecosystem/tank.py'),src('oroboro-case-analysis','ecosystem/runner.py')],
 why='Sensitive: real public criminal cases. Shown as structure and flow only; no case content is copied here.',cmd='bash setup_workspace.sh && python3 ecosystem/runner.py',
 chain=LC('observables ← public-record items (structure only, kept in her repo)','all observables enter one synchronous 3-D tank','salience diffusion (water); NaCl mesh on typed edges (plants)','Oasis foragers + Transcriber (fish); relay isolate/recombine (cleaner fish)','Levy / load / temperature bookkeeping (sponge, homeostasis)','run until window partitions agree (Rand ≥ 0.97 three windows)','output: partitions and bond locks only; no conclusion about any person'))
add(id='peterson-sandbox',name='Public-record sandbox (v1–v4)',repo='oroboro-peterson-sandbox',mode='logic-chain',sensitive=True,sources=[src('oroboro-peterson-sandbox','v4-sandbox-current/scripts/analyze.py')],
 why='Sensitive: real public criminal case. Structure and flow only.',cmd='python3 v4-sandbox-current/scripts/analyze.py',
 chain=LC('variables ← quoted public-record items (kept in her repo)','verify each quote against saved source','all variables in one sandbox; concurrent Oroboro pipeline on shared state','mesh locks / frustrated bonds reported','no finding about guilt, innocence or any person'))
add(id='water-rights',name='Colorado water-rights assistant',repo='colorado-water-rights-assistant',mode='logic-chain',sources=[src('colorado-water-rights-assistant','server.py','1-40'),src('colorado-water-rights-assistant','index.html')],
 why='Needs her local Python proxy to reach the state DWR API (CORS).',cmd='python3 server.py  then open http://localhost:8000',
 chain=LC('index.html form → /api/<path>','server.py proxy → Colorado DWR REST API','JSON → result table in page'))
add(id='visionrx',name='VisionRx Guesstimate (visionOS)',repo='VisionRxGuesstimate',mode='logic-chain',sources=[src('VisionRxGuesstimate','VisionRxGuesstimate/Models/PrescriptionModels.swift')],
 why='Swift / visionOS; builds on a Mac with Xcode.',cmd='oro xcode VisionRxGuesstimate && oro run',
 chain=LC('Landolt C acuity → threshold → Snellen / logMAR → rough sphere','blur match slider → second sphere estimate','astigmatism fan → rough axis','results stored locally per eye (demo, not medical advice)'))
add(id='relay-visionos',name='Oroboro Relay visionOS + Swift',repo='oroboro-relay',mode='logic-chain',sources=[src('oroboro-relay','OroboroRelayVisionOS.swift')],
 why='Swift / visionOS.',cmd='oro xcode swift/ && oro run',chain=LC('same pipeline as oroboro-core.js, rendered as a visionOS companion'))
add(id='unified-index',name='Oroboro Unified System index + lexicon',repo='Oroboro-Unified-System',mode='logic-chain',sources=[src('Oroboro-Unified-System','ALL_REPOSITORIES.md'),src('Oroboro-Unified-System','lexicon')],
 why='Documentation and lexicon; no runnable logic beyond its index page.',chain=LC('lexicon term → system → repository','chats/ and publications/ are records, not code'))
add(id='clinical-platform',name='Oro Clinical Simulation Platform (agent-based infection model)',repo='Simulation-Platform-ORO-',mode='logic-chain',sources=[src('Simulation-Platform-ORO-','Clinical Platform','309-520')],
 why='FastAPI server (Python); her 3-D interface page loads three.js from a CDN.',cmd='pip install fastapi uvicorn && python3 "Clinical Platform"',
 chain=LC('OroboroEngine(size=300) → Patients (synthetic agents)','step: Patient.move → RiskEngine.evaluate → Transmission.chance → Resources.update','log events, telemetry() → visual_agents() for the 3-D view'))
add(id='paradox-engine',name='Paradox Engine (OroboroSmartMatrix)',repo='Paradox-Engine-via-Oroboro',mode='logic-chain',sources=[src('Paradox-Engine-via-Oroboro','Paradox Engine CellCELL','1-60')],
 why='React component source (JSX) with no build setup in the repo.',chain=LC('OroboroSmartMatrix state → React artifact renders matrix cells','user paradox input → matrix update → render'))
add(id='sky-oasis-unity',name='Sky OASIS ULTIMATE (C# reasoning core)',repo='sky-ari-ai',mode='logic-chain',sources=[src('sky-ari-ai','sky-ari-OASIS-ULTIMATE/CognitiveReasoningCore_REAL.cs','1-200')],
 why='C# for Unity / .NET; calls an external LLM client.',chain=LC('Initialize(model, instructions)','salience (Oasis) map → CognitiveReasoningCore decides','MetaToolsAndHomeostasis regulates threshold','OroboroDecisionEngineLLM → action'))
APPS=[  # her single-file HTML apps; opened from GitHub at tap time in a sandboxed frame
 ('AegisMesh','sky-logistics-app/index.html','Sky Logistics mesh (AegisMesh)',['sky-logistics-app/app.js','sky-logistics-app/styles.css']),
 ('Orroboro-Wildfire-Sim-3D-Spatial-','Oroboro-Wildfire-3D-Spatial.html','Wildfire 3D ember ecology',[]),
 ('BROADWAY-PROJECTION-MASTER','Broadway Projection Master','Broadway Projection Master',[]),
 ('Full-Interactive-React-App-Firefly-Edition-','Firefly ORB React Mini','Firefly ORB React Mini',[]),
 ('OpenSourceDATASim','DataSim','DataSim (clinical sim visual demo)',[]),
 ('The-Live-Rig-Power-Play','Etulosba-Supreme-Midi-Visualizer.html','Live Rig MIDI visualizer',[]),
 ('Oroboro_Auto','oroboro-netlify-drop/index.html','Oroboro Auto service lane',[]),
 ('Wattson-Widget','index.html','Wattson widget',[]),
 ('wii','index.html','wii',[]),
 ('O.W.L.S','.html','O.W.L.S',[]),
 ('DnD_Widget_ChatGPT','indelx.html','DnD widget',[]),
 ('dnd_ar_widget','Hedwig.html','Hedwig (DnD AR widget)',[]),
 ('Oroboro-Widgets-KISS-Style-...','MetaWidget.html','KISS MetaWidget',[]),
 ('Oroboro-Widgets-KISS-Style-...','Index.html','KISS widget',[]),
 ('ORB','ORB/Index.html','ORB Logico',[]),
 ('ORB','ORB/SproutLab.html','ORB SproutLab',[]),
 ('ORB','ORB/CreativeStudio.html','ORB Creative Studio',[]),
 ('sky-ari-ai','Sky-Ari-Oasis-Roadmap.html','Sky-Ari Oasis roadmap',[]),
 ('oroboro-relay','index.html','Oroboro Relay page',[]),
 ('oroboro-relay','metastasis-sim/index.html','Relay metastasis sim page',[]),
 ('Oroboro-Unified-System','index.html','Unified System index',[]),
 ('Simulation-Platform-ORO-','Oro Clinical Interface','Oro Clinical 3-D interface (three.js CDN)',[]),
 ('Oroboro','⬇️-Download-Oroboro_For_My_Daughters.html','Oroboro For My Daughters',[]),
]
