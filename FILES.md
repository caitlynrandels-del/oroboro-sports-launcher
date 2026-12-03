# File gallery

Click a thumbnail or name to open the file. This is a snapshot of the Oroboro Sports Launcher screenshots, charts, results, code, and data. **Speculative modeling only.** Unofficial fan concept; not affiliated with EA Sports or any league.

Contact sheet of the interface screenshots: [thumbs/contact_sheet.png](thumbs/contact_sheet.png)

[![Contact sheet of Oroboro Sports Launcher screenshots](thumbs/contact_sheet.png)](thumbs/contact_sheet.png)

Back to the [README](README.md). Live site (once GitHub Pages is enabled): <https://caitlynrandels-del.github.io/oroboro-sports-launcher/>

## Launcher (iPhone app)

Launcher only, auto-runs on open. Folder: [launcher/](launcher/) · [index.html](launcher/index.html) · [manifest](launcher/manifest.webmanifest) · [service worker](launcher/sw.js) · [how to add to Home Screen](launcher/README.md). Live URL once Pages is on: <https://caitlynrandels-del.github.io/oroboro-sports-launcher/launcher/>

Plain-text code: [launcher/code/](launcher/code/) · [oroboro-launcher-autorun.txt](launcher/code/oroboro-launcher-autorun.txt) (save as `index.html` and open) · [engine.js](launcher/code/engine.js)

| | | |
| :---: | :---: | :---: |
| [![Launcher running on iPhone](preview/launcher_iphone_running.png)](preview/launcher_iphone_running.png)<br>[Launcher auto-running (390x844)](preview/launcher_iphone_running.png) | [![Launcher icon](launcher/apple-touch-icon.png)](launcher/apple-touch-icon.png)<br>[Home Screen icon](launcher/apple-touch-icon.png) | |

## Screenshots

| | | |
| :---: | :---: | :---: |
| [![Main menu, v2](preview/v2_menu.png)](preview/v2_menu.png)<br>[Main menu, v2](preview/v2_menu.png) | [![Replay, v2](preview/v2_game_v1.png)](preview/v2_game_v1.png)<br>[Replay, v2](preview/v2_game_v1.png) | [![Framework, v2](preview/v2_fw.png)](preview/v2_fw.png)<br>[Framework, v2](preview/v2_fw.png) |
| [![Audit, v2](preview/v2_audit.png)](preview/v2_audit.png)<br>[Audit, v2](preview/v2_audit.png) | [![Franchise, NHL](preview/v2_franchise_nhl.png)](preview/v2_franchise_nhl.png)<br>[Franchise, NHL](preview/v2_franchise_nhl.png) | [![Franchise, MLB](preview/v2_franchise_mlb.png)](preview/v2_franchise_mlb.png)<br>[Franchise, MLB](preview/v2_franchise_mlb.png) |
| [![Multi-Game, NHL](preview/v2_multi_nhl.png)](preview/v2_multi_nhl.png)<br>[Multi-Game, NHL](preview/v2_multi_nhl.png) | [![Multi-Game, NBA](preview/v2_multi_nba.png)](preview/v2_multi_nba.png)<br>[Multi-Game, NBA](preview/v2_multi_nba.png) | [![Multi-Game, NFL](preview/v2_multi_nfl.png)](preview/v2_multi_nfl.png)<br>[Multi-Game, NFL](preview/v2_multi_nfl.png) |
| [![Multi-Game, MLB](preview/v2_multi_mlb.png)](preview/v2_multi_mlb.png)<br>[Multi-Game, MLB](preview/v2_multi_mlb.png) | [![Multi-Game, soccer](preview/v2_multi_soccer.png)](preview/v2_multi_soccer.png)<br>[Multi-Game, soccer](preview/v2_multi_soccer.png) | [![Original main menu](preview/menu.png)](preview/menu.png)<br>[Original main menu](preview/menu.png) |
| [![Original replay](preview/game.png)](preview/game.png)<br>[Original replay](preview/game.png) | [![Goal camera](preview/goalcam.png)](preview/goalcam.png)<br>[Goal camera](preview/goalcam.png) | [![Section 140 view](preview/s140.png)](preview/s140.png)<br>[Section 140 view](preview/s140.png) |
| [![What-If Lab](preview/lab2.png)](preview/lab2.png)<br>[What-If Lab](preview/lab2.png) | [![Free Skate](preview/free2.png)](preview/free2.png)<br>[Free Skate](preview/free2.png) | [![Framework](preview/fw.png)](preview/fw.png)<br>[Framework](preview/fw.png) |
| [![Audit](preview/audit.png)](preview/audit.png)<br>[Audit](preview/audit.png) | | |

## Charts

October 28 Avalanche–Devils simulation charts (speculative).

| | | |
| :---: | :---: | :---: |
| [![Seat excitement over the game](out/charts/01_timeseries.png)](out/charts/01_timeseries.png)<br>[Seat excitement over the game](out/charts/01_timeseries.png) | [![Oasis scores](out/charts/02_oasis.png)](out/charts/02_oasis.png)<br>[Oasis scores](out/charts/02_oasis.png) | [![What-If results](out/charts/03_whatif.png)](out/charts/03_whatif.png)<br>[What-If results](out/charts/03_whatif.png) |

## Results

- [out/sim_results.json](out/sim_results.json)
- [out/goal_table.csv](out/goal_table.csv)
- [out/sim_timeseries.csv](out/sim_timeseries.csv)
- [out/ui_data.json](out/ui_data.json)
- [out/v2/report.json](out/v2/report.json)
- [out/v2/history.json](out/v2/history.json)
- [out/v2/nhl_games.json](out/v2/nhl_games.json)
- [out/v2/nba_games.json](out/v2/nba_games.json)
- [out/v2/nfl_games.json](out/v2/nfl_games.json)
- [out/v2/mlb_games.json](out/v2/mlb_games.json)
- [out/v2/soccer_games.json](out/v2/soccer_games.json)

## Code

- [README.md](README.md)
- [LICENSE](LICENSE) (MIT)
- [launcher/code/](launcher/code/) — plain-text auto-run launcher and extracted engine
- [launcher/code/oroboro-launcher-autorun.txt](launcher/code/oroboro-launcher-autorun.txt)
- [launcher/code/engine.js](launcher/code/engine.js)
- [build.py](build.py)
- [run.sh](run.sh)
- [sim/oroboro_engine.py](sim/oroboro_engine.py)
- [sim/run_sim.py](sim/run_sim.py)
- [sim/adapt_nhl.py](sim/adapt_nhl.py)
- [sim/adapt_others.py](sim/adapt_others.py)
- [sim/history.py](sim/history.py)
- [sim/report.py](sim/report.py)
- [sim/charts.py](sim/charts.py)
- [sim/common.py](sim/common.py)
- [fetch/fetch_nhl.py](fetch/fetch_nhl.py)
- [fetch/fetch_others.py](fetch/fetch_others.py)
- [src/body.html](src/body.html)
- [src/main.js](src/main.js)
- [src/style.css](src/style.css)
- [src/v2.js](src/v2.js)
- [index.html](index.html)

## Data

- [data/Avalanche_Ball_Arena_2026-11-28_Oroboro_CrossRef.xlsx](data/Avalanche_Ball_Arena_2026-11-28_Oroboro_CrossRef.xlsx) — November 28, 2026 Sharks at Avalanche cross-reference workbook (official period clocks plus chat-window notes; family names and secrets omitted). Scanned for emails, phone numbers, and addresses before publishing.
- [data/nhl_repo_extract.json](data/nhl_repo_extract.json)
- [data/audit.json](data/audit.json)
- [sources/SOURCES_nhl.json](sources/SOURCES_nhl.json)
- [sources/SOURCES_other.json](sources/SOURCES_other.json)

Raw public downloads (~95 MB) are not in this repository. Re-fetch them with the scripts in `fetch/`.


## Oroboro Launcher widget v2 (2 Dec 2026)

Tap any image to open it full size. Speculative modeling only.

| | | |
|---|---|---|
| [![Home](preview/widget_home.png)](preview/widget_home.png)<br>Home: autorun, next run, systems grid | [![Relay run](preview/widget_relay_run.png)](preview/widget_relay_run.png)<br>Relay pipeline (her code) run | [![Logic chain](preview/widget_logic_chain_case.png)](preview/widget_logic_chain_case.png)<br>Logic chain, structure only |
| [![Learned](preview/widget_learned.png)](preview/widget_learned.png)<br>What I learned | [![Data](preview/widget_data_preview.png)](preview/widget_data_preview.png)<br>Study data live preview | [![Search](preview/widget_search.png)](preview/widget_search.png)<br>Search |
| [![App](preview/widget_app_aegismesh.png)](preview/widget_app_aegismesh.png)<br>AegisMesh app in the frame | [![Pyodide](preview/widget_pyodide_redstone.png)](preview/widget_pyodide_redstone.png)<br>Redstone circuit via Pyodide | [![Results](preview/widget_results_drawer.png)](preview/widget_results_drawer.png)<br>Results drawer |

- Widget: [launcher/index.html](launcher/index.html) · [launcher/README.md](launcher/README.md)
- Audit: [launcher_registry/PROVENANCE.md](launcher_registry/PROVENANCE.md) · [registry.json](launcher_registry/registry.json) · [data_index.json](launcher_registry/data_index.json)


## oroboro-loop (Python package)

**Speculative modeling only.** Pip-installable Loop (not on PyPI). Install from this repo:

`pip install "git+https://github.com/caitlynrandels-del/oroboro-sports-launcher#subdirectory=packages/oroboro-loop"`

- [packages/oroboro-loop/README.md](packages/oroboro-loop/README.md)
- [packages/oroboro-loop/MATCH.md](packages/oroboro-loop/MATCH.md) — pseudocode → function map
- [packages/oroboro-loop/examples/loop_snippet.py](packages/oroboro-loop/examples/loop_snippet.py)
- [packages/oroboro-loop/pyproject.toml](packages/oroboro-loop/pyproject.toml)
- [packages/oroboro-loop/src/oroboro_loop/](packages/oroboro-loop/src/oroboro_loop/)
- [packages/oroboro-loop/tests/test_oroboro_loop.py](packages/oroboro-loop/tests/test_oroboro_loop.py)


## S&P 500 trend explorer (markets/)

**Illustration only, not a forecast or financial advice.** Open [index.html](markets/sp500-trend-explorer/index.html) in a browser (live once Pages is on: <https://caitlynrandels-del.github.io/oroboro-sports-launcher/markets/sp500-trend-explorer/>).

- [markets/sp500-trend-explorer/README.md](markets/sp500-trend-explorer/README.md)
- [markets/sp500-trend-explorer/regression_demo.py](markets/sp500-trend-explorer/regression_demo.py)
- [markets/sp500-trend-explorer/sp500_year_end.csv](markets/sp500-trend-explorer/sp500_year_end.csv)
