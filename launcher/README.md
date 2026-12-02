# Oroboro Launcher widget (v2): one screen for all of her systems

**Speculative modeling only.** Unofficial; no EA, league or team logos.

A single tappable screen. Her repos run behind it as the processing layer, and it learns her habits on the device.

- **Open it:** `index.html` (one file, about 330 KB). Live URL once GitHub Pages is on: <https://caitlynrandels-del.github.io/oroboro-sports-launcher/launcher/>. On iPhone: Safari → Share → Add to Home Screen. It opens full-screen, works offline (service worker `sw.js`), and **autoruns** a system on open.
- **Previous launcher:** [`v1.html`](v1.html) (sports only).

## What is on the screen

| Area | What it does |
| --- | --- |
| For you | The autorun result, plus a suggested next run with the reason |
| Systems (34) | Grid of system cards with status (idle / running / done / error) and last result. Tap for parameters, Run, output, source links, the command to run it on a computer, and the logic chain |
| Study data | 2,651 files from 42 repos with GitHub and raw links. Tap a file to preview it live from GitHub (text, JSON, CSV table, images) and search inside it. Flagged files are link only |
| Apps (23) | Her single-file HTML apps, loaded from GitHub into a sandboxed frame |
| What I learned | Run counts, favourites, habits, remembered settings, next autorun, and a reset button |
| Results drawer | Bottom bar with every run this session |
| Search | One box across systems, apps and study files |

## Systems and how they run

| Mode | Count | Meaning |
| --- | --- | --- |
| live · her code | 5 | Her JavaScript embedded verbatim: relay `OroboroPipeline`, ORB `OroboroMind`, Stateful Particle Engine, Oroboro OS runtime, Track Generator |
| live · port | 4 | Faithful JS ports by the executor, with source lines cited: Sports engine (parity 40/40 games vs Python), SignalField diffusion, NaCl polarity mesh, State-Engine World/Particle/FSM |
| live · python | 4 | Her Python files fetched from GitHub and run unmodified in Pyodide (downloads about 10 MB the first time): redstone circuit, Sky bridge, metastatic cascade model, NaCl mesh. Output matched the box runs |
| logic chain | 21 | Pseudo-code chains of systems that can't run in a browser (Python batch studies, Swift/visionOS, C#, servers, the two sensitive case repos). Labeled as logic chains and never as verified code. Each shows the last recorded output and the command to run it for real |

## Learning (on-device only)

It keeps counts in `localStorage` (`oroboro.widget.learn.v2`): runs and taps per system, recency (7-day half-life), which system follows which, sports and games, hour of day, searches and the last parameters used. From those it orders the grid, stars favourites, picks the next autorun, suggests a next run, and pre-fills the last settings. It trains no model and sends nothing anywhere. **Reset** in "What I learned" clears it.

## Build and test

```bash
python3 ../launcher_registry/audit.py          # needs clones in /workspace/oroboro-repos
python3 ../launcher_registry/build_registry.py
python3 ../launcher_registry/make_provenance.py
python3 build_widget.py                        # widget_template.html + data -> index.html
python3 test_widget.py --py                    # Playwright at 390x844 (needs a local server on :8799)
```

Provenance and sensitive-data flags: [`../launcher_registry/PROVENANCE.md`](../launcher_registry/PROVENANCE.md).
