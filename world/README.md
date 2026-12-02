# Oroboro World Model (new app)

Standalone iPhone-friendly app: `index.html` (self-contained, world-model.js inlined). Speculative modeling only.

- `world-model.js` runtime: physical input (drag, tilt, shake, long-press) -> Oroboro pipeline tick (Isolate, Reduce, Process, Reconcile, Recombine) -> rink + projection charts + haptics; Hebbian relationship learning; IndexedDB/localStorage memory with JSON export/import.
- Self-recognition: `recognize()` / `consolidate()` / `undo()` fold equivalent nodes (same role, close value, similar coupling) and equivalent jars; every merge is logged with provenance.
- `ALIGNMENT.md`, `alignment.json`: all repos mapped to the world-model fields.
- `CONSOLIDATION.md`, `consolidation_log.json`: build-time detection of equivalent components across repos (source repos untouched).
- Tests: `node test_core.js`, `test_ui.js` (jsdom). Rebuild: `build_alignment.py`, `consolidate.py`, `make_md.py`, `build.py`.
