# Oroboro Launcher (iPhone / Home Screen app)

**Speculative modeling only.** Unofficial fan concept; no EA, league, or team logos.

Just the launcher, not the whole game. It opens already running `oro run --sport nhl --game AVALANCHE_1028 --autorun`, streams the Oroboro stages (Isolate, Reduce, Process, Reconcile, Recombine, Observable equivalence) with exact results, then shows the results. Big buttons switch sport (NHL, NBA, NFL, MLB, Soccer) and game, re-run, or run every embedded game.

- Live URL (once GitHub Pages is on): <https://caitlynrandels-del.github.io/oroboro-sports-launcher/launcher/>
- Single file `index.html` (about 54 KB, inline CSS and JS, no network after load), `manifest.webmanifest`, `sw.js` (offline), icons.
- Engine: the same JS port of the Oroboro engine as `src/v2.js` (ChunkGrid.locate, diffuse_step, Oasis gate, Relay damper, R1 reduction). Its output matches the Python reference for all 40 embedded games (largest peak difference 1.4e-9).
- Data: 8 games per sport, a compact subset of `out/v2/*.json`. Rebuild with `python3 build_launcher.py`.
- Deep link: `.../launcher/#NBA/NUGGETS_1023`.

Add to Home Screen on iPhone: open the URL in Safari, tap Share, choose Add to Home Screen, then Add.
