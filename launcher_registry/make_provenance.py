#!/usr/bin/env python3
"""Writes PROVENANCE.md from registry.json. Glue by Grok Bot executor. Speculative modeling only."""
import json,os
H=os.path.dirname(os.path.abspath(__file__)); G=json.load(open(f'{H}/registry.json')); c=G['counts']
L=[]; w=L.append
w('# Provenance audit: Oroboro Launcher widget\n')
w(f"Generated {G['generated']} (America/Chicago). Speculative modeling only.\n")
w(f"Scope: every repository owned by `caitlynrandels-del` on GitHub on 2 Dec 2026. GitHub lists **43**; **{c['repos']}** are her systems and were audited file by file. The 43rd, `oroboro-sports-launcher`, is this launcher itself and is covered under \"Launcher code\" below. All {c['public']} audited repos are **public**; **{c['private']} are private** (checked through the authenticated GitHub connector and the public API). No repo is a fork.\n")
w('## Conclusion, plainly\n')
w('- **Ownership:** every audited repo is owned by her account, and every commit in them is attributed to her account (`caitlynrandels-del`). The one exception is `ORB`, whose 10 commits use a local git identity `Caitl` from her own machine.')
w('- **Commit authorship is not the same as who typed the code.** Many November repos contain text written by AI assistants at her direction (they refer to "Caitlyn\'s Oroboro architecture", "her repos", "Speculative modeling only"). The column "assistant-text files" counts files with those markers. The August repos (single-file widgets and apps) have none. Treat those repos as hers by ownership and direction, with assistant-written content inside.')
w('- **Third-party code inside her repos:** no `node_modules`, `vendor/` or `.min.js` files are committed. Several single-file apps are compiled builds that bundle **React** and **Tailwind CSS v3.4.18** (both MIT) inside the HTML. Some pages load **Google Fonts**, **three.js r128** (Oro Clinical Interface) or **GSAP** (a saved WHO web page) from CDNs. Study repos keep copied **public reference material** under `sources/` (Wikipedia CC BY-SA 4.0, MIT OCW, PubMed abstracts, PhysioNet dataset pages, a WHO factsheet, NOAA/USGS metadata).')
nm=sum(r['license']=='MIT' for r in G['repos']); w(f"- **Licences:** {nm} repos carry an MIT licence naming her (\"caitlynrandels-del\" or \"Caitlyn Connor Randels\"). {len(G['repos'])-nm} have no licence file, which means all rights reserved by default.\n")
w('### Launcher code: hers, mine, third-party\n')
w('| Part of the launcher | Whose | Notes |\n|---|---|---|')
w('| `oroboro-core.js` OroboroPipeline (relay), `brain.js` OroboroMind (ORB), `Reusable Simulation Architecture.js` (particle engine), `oroboro-os/oroboro` runtime, Track Generator class | **Hers, verbatim** | Embedded byte-for-byte; the only edit is ORB\'s last line `window.OroboroMind = …` dropped. |')
w('| Redstone unified circuit, Sky bridge, metastatic cascade model, NaCl mesh (Python) | **Hers, verbatim, fetched live** | Downloaded from her GitHub at tap time and run unmodified in Pyodide. Not copied into the launcher. |')
w('| Sports engine JS, SignalField JS, NaCl mesh JS, State-Engine JS | **Mine: faithful ports of her code** | Source file and line ranges are cited on each card. Sports engine matches the Python reference on all 40 embedded games. |')
w('| UI, learning, registry, data browser, scenario feeds, shims (`THREE.Vector3` stand-in, console/setTimeout capture), demo FSM rules, build and test scripts, sports adapters (`sim/*.py`) | **Mine (executor glue)** | Written in Grok Bot sessions, 1–2 Dec 2026. |')
w('| Logic chains (pseudo-code) for 21 systems | **Mine, describing hers** | Labeled "logic chain (pseudo-code)". Not verified code. Each cites the source file it summarises. |')
w('| Pyodide runtime (MPL-2.0) from cdn.jsdelivr.net | **Third-party** | Loaded only when she taps a Pyodide system. Nothing third-party is bundled in the launcher file. |')
w('| Embedded copies of her files | **Terms note** | The launcher repo is MIT for the executor glue. Her five embedded JS files keep the terms of their source repos: `Track-Generator` and `SimulationEngine…` are MIT; `oroboro-relay`, `oroboro-os` and `ORB` have no licence file, so those three copies are published here as her own work with her approval, not relicensed. |')
w('| Her HTML apps opened in the app frame | **Hers, with bundled React/Tailwind in some** | Fetched from GitHub at tap time; not copied into the launcher. |\n')
w(f"### Systems wired: {c['systems']} systems and {c['apps']} apps\n")
w(f"- Live in the browser: {c['live-verbatim']} her JS verbatim, {c['live-port']} faithful ports, {c['live-pyodide']} her Python through Pyodide.")
w(f"- Logic chain (pseudo-code) only: {c['logic-chain']} (Python batch studies, Swift/visionOS, C#, servers, and the two sensitive case repos).")
w(f"- Apps: {c['apps']} of her single-file HTML apps open in a sandboxed frame inside the widget (PWA only).\n")
w('| System | Repo | Mode | Source |\n|---|---|---|---|')
for s in G['systems']:
    x=s['sources'][0]; w(f"| {s['name']} | `{s['repo']}` | {s['mode']} | [{x['path']}{(' L'+x['lines']) if x['lines'] else ''}]({x['url']}) |")
w('\n## Sensitive data flags\n')
for r in G['repos']:
    for f in r['sensitivity']:
        if not f.startswith('NOTE'): w(f"- `{r['name']}`: {f}")
w('\nRule applied: flagged files are listed by name with GitHub links only. The widget does not preview them and no Page or public file embeds their content. The two case repos appear as structure-only logic chains.\n')
w('## Per-repo audit\n')
w('| Repo | Lang | Licence | Files | Data files (link-only) | Assistant-text files | Third-party signals | Systems / apps |\n|---|---|---|---|---|---|---|---|')
for r in G['repos']:
    tp='; '.join(t['what'] for t in r['third_party']) or '—'
    sa=', '.join(r['systems']+[a.split('/')[-1] for a in r['apps']]) or '—'
    w(f"| [{r['name']}]({r['url']}) | {r['language'] or '—'} | {r['license']} | {r['n_files']} | {r['data_files']} ({r['data_link_only']}) | {r['assistant_text_markers']} | {tp} | {sa} |")
w('\nFull per-file detail (entry points, third-party file paths, data index) is in `registry.json` and `data_index.json`.\n')
w('## Method\n')
w('- `git pull` of all 42 local clones on 2 Dec 2026; repo list, visibility, licence and contributors from the GitHub API.')
w('- `audit.py` walks every tracked file: type sniffing (including extensionless files), entry points, bundled-library banners, CDN references, email/phone/address/SSN patterns, and legal/medical/personal keywords.')
w('- Box runs (2 Dec 2026): her relay pipeline (Node), Oroboro OS runtime (Node), NaCl mesh, redstone `run.py --seed 7`, Sky bridge, metastatic cascade model, skeletal pipeline and 25 skeletal unit tests (all pass). Outputs are in `box_runs/`.')
open(f'{H}/PROVENANCE.md','w').write('\n'.join(L)+'\n'); print(len(L),'lines')
