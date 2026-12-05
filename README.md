# Oroboro Sports Launcher

**Speculative modeling only.**

An unofficial fan concept for exploring sports games through the [Oroboro](https://github.com/caitlynrandels-del/Oroboro-Unified-System) framework. It is **not affiliated with, endorsed by, or associated with EA Sports, the NHL, the NBA, the NFL, MLB, FIFA, or any related league, team, or game publisher.** There are no official logos or licensed assets.

Live GitHub Pages site: <https://caitlynrandels-del.github.io/oroboro-sports-launcher/>

**Oroboro Launcher widget (v2), one screen for all of her systems:** [launcher/](launcher/). Live once Pages is on: <https://caitlynrandels-del.github.io/oroboro-sports-launcher/launcher/>. Instant version (Page, opens in chat): [Oroboro Launcher widget](https://cursor.com/canvas/store-769d6fe5-af03-4d1f-9e5b-cad2b9a24cc0/1a5f0adb-1d06-4b31-8faa-3979f5c577e0). It has 34 systems from her repos (13 run live in the browser, 21 are labeled logic chains), 23 of her apps, a browser for 2,651 study files, and on-device learning. Provenance audit of all 42 repos: [launcher_registry/PROVENANCE.md](launcher_registry/PROVENANCE.md). Registry: [launcher_registry/registry.json](launcher_registry/registry.json).

**Previous iPhone launcher (sports only, v1):** [launcher/](launcher/) · live URL once Pages is on: <https://caitlynrandels-del.github.io/oroboro-sports-launcher/launcher/> · instant version: [Oroboro Launcher page](https://cursor.com/canvas/store-769d6fe5-af03-4d1f-9e5b-cad2b9a24cc0/e23aed26-bc39-4d1e-9d84-93cb7d00f771)

**Plain-text launcher code:** [launcher/code/](launcher/code/) — save [`oroboro-launcher-autorun.txt`](launcher/code/oroboro-launcher-autorun.txt) as `index.html` and open it; the extracted engine is [`engine.js`](launcher/code/engine.js).

Companion widget: [Oroboro Sports Launcher Widget](https://cursor.com/canvas/store-769d6fe5-af03-4d1f-9e5b-cad2b9a24cc0/3622dce8-9691-4b6d-ba2e-909e7f7b53a2)

Thumbnail gallery of every screenshot, chart, results file, and data file: [FILES.md](FILES.md).

## What this is

The launcher runs scoring timelines through Caitlyn Randels' Oroboro engine (`ChunkGrid.locate`, `diffuse_step`, the Oasis salience gate, and the Relay damper) and presents an interactive, NHL 27–style page: a 3D rink replay, camera angles, a What-If Lab, Free Skate, Multi-Game mode for hockey, basketball, football, baseball, and soccer, and a Franchise Mode with team history.

Checked-in results cover **389 games across five sports** (121 Colorado Avalanche, 19 Denver Nuggets, 30 Denver Broncos, 162 Colorado Rockies, and 57 World Cup matches), plus league-history tables. All figures and gates are speculative model output, not official statistics products.

## Credits (framework and code)

This project is glue around Caitlyn Randels' public Oroboro repositories. Nothing in those repositories was modified for this publication.

- [Oroboro-Unified-System](https://github.com/caitlynrandels-del/Oroboro-Unified-System) — framework overview and publications
- [oroboro-os](https://github.com/caitlynrandels-del/oroboro-os) — Oroboro OS notes
- [oroboro-relay](https://github.com/caitlynrandels-del/oroboro-relay) — Relay damper / coherence (`oroboro-core.js`)
- [oroboro-skeletal](https://github.com/caitlynrandels-del/oroboro-skeletal) — `skeletal.py` (`ChunkGrid`, Nexus, Transcriber, Levy) and `diffusion.py`
- [oroboro-redstone-unified](https://github.com/caitlynrandels-del/oroboro-redstone-unified) — Oasis scoring / mapping
- [oroboro-launcher](https://github.com/caitlynrandels-del/oroboro-launcher) — `oro serve` used to host the local page
- [Oroboro](https://github.com/caitlynrandels-del/Oroboro) — related Oroboro work

To re-run the Python simulations you need a local clone of `oroboro-skeletal` (see below). The published `index.html` is self-contained and does not call those repos at runtime.

## Repository layout

| Path | Contents |
| --- | --- |
| `index.html` | GitHub Pages root: self-contained interactive experience |
| `launcher/` | Oroboro Launcher widget v2 (`index.html`), home-screen ready, autoruns; `v1.html` is the sports-only launcher |
| `launcher_registry/` | Provenance audit (`PROVENANCE.md`), systems registry (`registry.json`), study-data index, audit scripts and box-run outputs |
| `launcher/code/` | Plain-text launcher code: full autorun file and extracted engine |
| `src/` | Page source (`body.html`, CSS, JS, including the JS port of the engine) |
| `sim/` | Engine, sport adapters, history/report, chart builder |
| `fetch/` | Scripts that re-download public data into `public_data/` (not committed) |
| `out/` | Simulation results (JSON, CSV) and charts |
| `preview/` | Screenshots of the interface |
| `FILES.md` | Clickable thumbnail gallery of screenshots, charts, results, and data |
| `thumbs/contact_sheet.png` | Contact sheet of the interface screenshots |
| `data/` | Repo-derived NHL extract and audit, plus the Nov 28 Avalanche–Sharks crossref workbook |
| `sources/` | Recorded source URLs and row counts for public-data fetches |
| `build.py` / `run.sh` | Rebuild the page and serve it locally |
| `world/` | WORLD_MODEL app (physical input → Oroboro pipeline tick → rink / charts) |
| `packages/oroboro-loop/` | Pip-installable Oroboro Loop (`oroboro-loop`). Not on PyPI; see that folder's README and MATCH.md |
| `markets/sp500-trend-explorer/` | S&P 500 trend explorer (zoomable linear and exponential fits, oscilloscope and kaleidoscope views, regression demo). Illustration only, not a forecast or financial advice |
| `LICENSE` | MIT License, Copyright (c) 2026 Caitlyn Randels |

`public_data/` (about 95 MB of raw downloads) is **not** included. See `.gitignore` and the fetch instructions below.

## Re-fetching public data

The raw dumps are omitted so the repository stays small and so each data provider's terms stay with the source. Recorded endpoints live in `sources/SOURCES_nhl.json` and `sources/SOURCES_other.json`.

```bash
python3 fetch/fetch_nhl.py      # writes public_data/nhl/
python3 fetch/fetch_others.py   # writes public_data/{nba,nfl,mlb,soccer}/
./run.sh                        # re-run adapters, report, and page build
```

You are responsible for complying with each provider's terms of use, rate limits, and licenses. This repository does not grant any rights to those datasets. Sources include:

- **NHL** web/stats APIs — `https://api.nhle.com/` and `https://api-web.nhle.com/` (team seasons, skater/goalie career summaries, Colorado schedules, play-by-play). Subject to NHL terms.
- **NBA** — ESPN site API team schedule and game summary (`site.api.espn.com`). Subject to ESPN terms. Historical Elo table from [FiveThirtyEight `nba-elo`](https://github.com/fivethirtyeight/data) (`nbaallelo.csv`).
- **NFL** — [nflverse](https://github.com/nflverse) play-by-play releases and [`nfldata` games](https://github.com/nflverse/nfldata). Follow nflverse / source licenses.
- **MLB** — Official [MLB Stats API](https://statsapi.mlb.com/) standings and Colorado Rockies schedules. Subject to MLB terms.
- **Soccer** — [football-data.co.uk](https://www.football-data.co.uk/) Premier League results CSVs, and [openfootball/worldcup.json](https://github.com/openfootball/worldcup.json) for the 2022 World Cup.

## Running locally

```bash
git clone https://github.com/caitlynrandels-del/oroboro-sports-launcher.git
git clone https://github.com/caitlynrandels-del/oroboro-skeletal.git
cd oroboro-sports-launcher
./run.sh
```

`run.sh` looks for `oroboro-skeletal` as a sibling directory, or in `vendor/oroboro-skeletal`, or uses `$ORO_REPOS` (the parent of `oroboro-skeletal`). If [oroboro-launcher](https://github.com/caitlynrandels-del/oroboro-launcher) is also present under `$ORO_REPOS`, the page is served with `oro serve`; otherwise it falls back to `python3 -m http.server` (default port 8765).

Python dependencies used by the sim scripts: `python3`, `numpy`, and `matplotlib` (for charts).

The checked-in `index.html` can also be opened directly in a browser; it does not require the Python pipeline.


## GitHub Pages

The live site is served from the `main` branch root (`index.html`). A `.nojekyll` file is included so GitHub Pages will not run Jekyll on the tree.

To enable it (one time), open the repository on GitHub: **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` → Folder: `/ (root)` → Save.** After GitHub finishes the first build, the URL above should return HTTP 200.


## oroboro-loop (Python package)

**Speculative modeling only.** A pip-installable Loop that makes this one-liner run (bounded; it is not published to PyPI):

```bash
pip install "git+https://github.com/caitlynrandels-del/oroboro-sports-launcher#subdirectory=packages/oroboro-loop"
```

```bash
export OROBORO_LOOP_MAX_STEPS=25
python -c "from oroboro_loop import *; knowledge={}; exec('def Loop(input, knowledge):\n context=process_previous_knowledge(knowledge, heuristics=True, specifics=\"on_demand\", truncate=True)\n output=process(input, context)\n knowledge=update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True)\n return output, knowledge'); exec('while True:\n input=observe()\n output, knowledge=Loop(input, knowledge)')"
```

`observe()` streams the ESPN finals and launcher predictions already in this repo. Heuristics (jars / node weights) persist in JSON across runs. The package also implements the Oroboro pipeline, Oasis / commit-buffer gates, and WORLD_MODEL counterparts; see [packages/oroboro-loop/MATCH.md](packages/oroboro-loop/MATCH.md) and [packages/oroboro-loop/README.md](packages/oroboro-loop/README.md). CLI: `oroboro-loop run --max-steps 50`.

## License

This repository is released under the [MIT License](LICENSE), Copyright (c) 2026 Caitlyn Randels. The launcher embeds five of her JavaScript files verbatim; those copies keep the terms of their source repos (see `launcher_registry/PROVENANCE.md`). The named Oroboro framework repositories (`Oroboro-Unified-System`, `oroboro-os`, `oroboro-relay`) did not declare an OSI license at the time this repo was published, so MIT is used here. Public sports data remains under its original providers' terms.

## Copyright / License
Copyright (c) 2026 Caitlyn Connor Randels. All rights reserved.

Viewing and interacting with the site at https://ccrandels.com/ is permitted. Copying, modifying, redistributing, or reusing the code, design, data, or concepts (including Oroboro, Orb logic, Unified System, and RMF) without written permission is prohibited.
