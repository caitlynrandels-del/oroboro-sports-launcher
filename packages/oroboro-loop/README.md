# oroboro-loop

**Speculative modeling only.** This package is not a forecasting product and does not claim predictive skill. In-sample or hindsight figures are mappings of already-known results.

A pip-installable Oroboro Loop: `observe()` → `Loop(input, knowledge)` → updated `knowledge`. It implements Caitlyn's one-liner (`process_previous_knowledge`, `process`, `update_knowledge`, `observe`) and maps the other loop / pipeline / Oasis / WORLD_MODEL specs in the sports launcher (and the Oroboro repos it draws on) to concrete, tested functions. See [MATCH.md](MATCH.md).

Not published to PyPI. `pip install oroboro-loop` from the public index will fail — that name was unused as of 2 Dec 2026 (America/Chicago). Install from this repository instead.

## Install

From a clone of [oroboro-sports-launcher](https://github.com/caitlynrandels-del/oroboro-sports-launcher):

```bash
pip install ./packages/oroboro-loop
```

Or directly from git:

```bash
pip install "git+https://github.com/caitlynrandels-del/oroboro-sports-launcher#subdirectory=packages/oroboro-loop"
```

Requires Python 3.10+. No third-party dependencies.

## The one-liner (bounded)

Her original snippet loops forever and calls helpers that did not exist yet. After install, prepend the import and set a bound so it exits cleanly (`observe()` raises `LoopStop`, a `SystemExit`, when the stream ends or the bound is hit). Ctrl-C is also safe: the CLI flushes knowledge to JSON.

```bash
export OROBORO_LOOP_MAX_STEPS=25
python -c "from oroboro_loop import *; knowledge={}; exec('def Loop(input, knowledge):\n context=process_previous_knowledge(knowledge, heuristics=True, specifics=\"on_demand\", truncate=True)\n output=process(input, context)\n knowledge=update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True)\n return output, knowledge'); exec('while True:\n input=observe()\n output, knowledge=Loop(input, knowledge)')"
```

Default `observe()` streams ESPN finals plus sealed launcher predictions already in this repo (or a bundled sample if you installed only the subdirectory). Heuristics are the jars and node weights; specifics are the per-game records. Knowledge is written to `oroboro_loop_knowledge.json` (override with `OROBORO_LOOP_KNOWLEDGE`). A later run that starts with `knowledge={}` reloads those heuristics.

## CLI

```bash
oroboro-loop run --adapter sports --max-steps 50
oroboro-loop run --adapter stdin --seconds 10
oroboro-loop show
oroboro-loop match
```

Flags: `--max-steps`, `--seconds`, `--knowledge PATH`, `--data-dir PATH`, `--reset`, `--quiet`.

`OROBORO_LOOP_ADAPTER=stdin|sports`, `OROBORO_LOOP_RESET=1`, `OROBORO_SPORTS_DATA=/path/to/repo-or-out`.

## What is implemented

- The Loop itself, with on-demand specifics, truncation to a budget, and persisted heuristics.
- Oroboro pipeline: Isolate → Reduce → Process → Reconcile → Recombine.
- Oasis salience `S = .30N + .25T + .25C + .20R`, stressed weights when `1-H > 0.8`, commit ≥ 0.65 / buffer ≥ 0.325 / recycle, pressure-breathing thresholds, PrinciplesGate / AdaptOrDie rules.
- Relay damper, R1 `reduce_state`, 4-neighbor `diffuse_step`.
- WORLD_MODEL fields; a Python `World` with tick, Hebbian learn, recognize / consolidate / undo, snapshot memory, bookmarks.
- Hindsight node-graph formula `p = sigmoid(sal(S)*gate(S)/T * …)`.

Full source-line mapping: [MATCH.md](MATCH.md).

## License

MIT, Copyright (c) 2026 Caitlyn Randels. Same license as the parent repository.
