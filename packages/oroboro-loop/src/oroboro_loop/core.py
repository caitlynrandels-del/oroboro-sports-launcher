"""Loop, process_previous_knowledge, process, update_knowledge, observe.

Signatures match the one-liner:

    def Loop(input, knowledge):
        context=process_previous_knowledge(knowledge, heuristics=True, specifics="on_demand", truncate=True)
        output=process(input, context)
        knowledge=update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True)
        return output, knowledge

    while True:
        input=observe()
        output, knowledge=Loop(input, knowledge)

Speculative modeling only. The unbounded `while True` is made bounded-safe
by OROBORO_LOOP_MAX_STEPS / OROBORO_LOOP_SECONDS (and the CLI flags).
When the stream is exhausted or a bound is hit, observe() raises LoopStop
(a SystemExit) so the one-liner exits cleanly. Ctrl-C is left to the
interpreter; the CLI catches it and flushes knowledge to JSON.
"""
from __future__ import annotations

import atexit
import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from oroboro_loop.canon import pipeline, WORLD_MODEL

DEFAULT_BUDGET = 16 * 1024  # bytes of specifics kept in the context window
DEFAULT_SPECIFICS_CAP = 2000
DEFAULT_KNOWLEDGE_PATH = "oroboro_loop_knowledge.json"


class LoopStop(SystemExit):
    """Clean end of observe(): stream exhausted or a bound was reached."""


# ----- runtime configuration (env + configure()) -----
_CFG: dict[str, Any] = {
    "adapter": None,          # callable or name, default sports
    "max_steps": None,
    "seconds": None,
    "knowledge_path": None,
    "data_dir": None,
    "reset": False,
    "budget": DEFAULT_BUDGET,
    "quiet": False,
    "started": None,
    "steps": 0,
    "observer": None,
    "seed_heuristics": None,
    "dirty": False,
}


def _env_int(name: str) -> int | None:
    v = os.environ.get(name)
    if v is None or v == "":
        return None
    return int(v)


def _env_float(name: str) -> float | None:
    v = os.environ.get(name)
    if v is None or v == "":
        return None
    return float(v)


def knowledge_path() -> Path:
    p = _CFG.get("knowledge_path") or os.environ.get("OROBORO_LOOP_KNOWLEDGE") or DEFAULT_KNOWLEDGE_PATH
    return Path(p).expanduser()


def configure(
    adapter: Any = None,
    max_steps: int | None = None,
    seconds: float | None = None,
    knowledge_path: str | os.PathLike | None = None,
    data_dir: str | os.PathLike | None = None,
    reset: bool = False,
    budget: int | None = None,
    quiet: bool = False,
    seed_heuristics: Mapping[str, Any] | None = None,
) -> None:
    """Configure observe() / persistence. Safe to call before the one-liner."""
    if adapter is not None:
        _CFG["adapter"] = adapter
    if max_steps is not None:
        _CFG["max_steps"] = int(max_steps)
    if seconds is not None:
        _CFG["seconds"] = float(seconds)
    if knowledge_path is not None:
        _CFG["knowledge_path"] = str(knowledge_path)
    if data_dir is not None:
        _CFG["data_dir"] = str(data_dir)
        os.environ["OROBORO_SPORTS_DATA"] = str(data_dir)
    if reset:
        _CFG["reset"] = True
    if budget is not None:
        _CFG["budget"] = int(budget)
    _CFG["quiet"] = bool(quiet)
    if seed_heuristics is not None:
        _CFG["seed_heuristics"] = dict(seed_heuristics)
    _CFG["observer"] = None
    _CFG["steps"] = 0
    _CFG["started"] = None


def reset_runtime() -> None:
    _CFG["observer"] = None
    _CFG["steps"] = 0
    _CFG["started"] = None
    _CFG["dirty"] = False
    _CFG["reset"] = False
    _CFG["adapter"] = None
    _CFG["max_steps"] = None
    _CFG["seconds"] = None
    _CFG["knowledge_path"] = None
    _CFG["data_dir"] = None
    _CFG["seed_heuristics"] = None
    _CFG["quiet"] = False


def load_knowledge(path: str | os.PathLike | None = None) -> dict[str, Any]:
    p = Path(path) if path is not None else knowledge_path()
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_knowledge(knowledge: Mapping[str, Any], path: str | os.PathLike | None = None) -> Path:
    p = Path(path) if path is not None else knowledge_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    payload = dict(knowledge)
    payload.setdefault("label", "speculative modeling only")
    payload.setdefault("world_model", dict(WORLD_MODEL))
    tmp.write_text(json.dumps(payload, indent=2, default=str))
    tmp.replace(p)
    _CFG["dirty"] = False
    return p


def _atexit_flush() -> None:
    if not _CFG.get("dirty"):
        return
    # last knowledge is stored here when update_knowledge runs
    k = _CFG.get("last_knowledge")
    if isinstance(k, dict):
        try:
            save_knowledge(k)
        except OSError:
            pass


atexit.register(_atexit_flush)


def _empty(k: Mapping[str, Any] | None) -> bool:
    if not k:
        return True
    return not (k.get("heuristics") or k.get("specifics") or k.get("meta"))


def _hydrate(knowledge: dict[str, Any] | None) -> dict[str, Any]:
    """Fill an empty knowledge dict from the persisted JSON (heuristics survive runs)."""
    if knowledge is None:
        knowledge = {}
    reset = _CFG.get("reset") or os.environ.get("OROBORO_LOOP_RESET") in {"1", "true", "yes"}
    if (not reset) and _empty(knowledge):
        loaded = load_knowledge()
        if loaded:
            knowledge.update(loaded)
    if not (knowledge.get("heuristics") or {}).get("jars"):
        seed = _CFG.get("seed_heuristics")
        if not seed:
            try:
                from oroboro_loop.adapters import bundled_heuristics
                seed = bundled_heuristics()
            except Exception:
                seed = None
        if seed:
            knowledge.setdefault("heuristics", {})
            for k, v in seed.items():
                knowledge["heuristics"].setdefault(k, v)
    knowledge.setdefault("heuristics", {})
    knowledge.setdefault("specifics", {"records": []})
    knowledge.setdefault("meta", {"steps": 0, "label": "speculative modeling only"})
    knowledge.setdefault("world_model", dict(WORLD_MODEL))
    return knowledge


def process_previous_knowledge(
    knowledge,
    heuristics=True,
    specifics="on_demand",
    truncate=True,
):
    """Build a compact context from prior knowledge.

    heuristics=True keeps jars / node weights / running stats compact in context.
    specifics="on_demand" loads only a recent window (not the full record list).
    truncate=True enforces a byte budget on that window.
    """
    if knowledge is None:
        knowledge = {}
    if isinstance(knowledge, dict):
        _hydrate(knowledge)
    src = knowledge or {}
    heur = dict(src.get("heuristics") or {}) if heuristics else {}
    recs = list((src.get("specifics") or {}).get("records") or [])
    budget = int(_CFG.get("budget") or DEFAULT_BUDGET)
    recent = recs
    truncated = False
    if specifics in (False, None, "none"):
        recent = []
    elif specifics == "all":
        recent = recs
    else:  # "on_demand" and anything else: recent window only
        recent = recs[-50:]
    if truncate:
        packed = json.dumps(recent, default=str)
        while recent and len(packed) > budget:
            recent = recent[len(recent) // 4 or 1 :]
            packed = json.dumps(recent, default=str)
            truncated = True
    return {
        "heuristics": heur,
        "specifics": {
            "mode": specifics if specifics is not False else "none",
            "recent": recent,
            "n_total": len(recs),
        },
        "meta": dict(src.get("meta") or {}),
        "truncated": truncated,
        "budget": budget,
        "world_model": dict(src.get("world_model") or WORLD_MODEL),
        "label": "speculative modeling only",
    }


def process(input, context):
    """Run the Oroboro pipeline on one observation (game, stdin line, or event)."""
    if input is None or (isinstance(input, Mapping) and input.get("kind") == "end"):
        raise LoopStop(0)
    ctx = context or {}
    out = pipeline(input, ctx)
    # attach running accuracy from prior specifics so the output is self-contained
    prior = (ctx.get("specifics") or {}).get("recent") or []
    n_ok = sum(1 for r in prior if r.get("correct") is True) + (out.get("n_correct") or 0)
    n_sc = sum(1 for r in prior if r.get("correct") is not None) + (out.get("n_scored") or 0)
    out["running_n"] = n_sc
    out["running_correct"] = n_ok
    out["running_acc"] = (n_ok / n_sc) if n_sc else None
    out["context_truncated"] = bool(ctx.get("truncated"))
    return out


def update_knowledge(
    previous=None,
    new=None,
    preserve_heuristics=True,
    retain_specifics=True,
):
    """Merge a process() output into knowledge and persist JSON."""
    prev = dict(previous or {})
    prev.setdefault("heuristics", {})
    prev.setdefault("specifics", {"records": []})
    prev.setdefault("meta", {"steps": 0, "label": "speculative modeling only"})
    prev.setdefault("world_model", dict(WORLD_MODEL))
    heur = dict(prev["heuristics"]) if preserve_heuristics else {}
    recs = list((prev.get("specifics") or {}).get("records") or []) if retain_specifics else []
    output = new or {}
    item = output.get("item") or {}
    if retain_specifics and item:
        rec = {
            "sport": item.get("sport"),
            "day": item.get("day"),
            "home": item.get("home"),
            "away": item.get("away"),
            "matchup": item.get("matchup"),
            "p": item.get("p") if item.get("p") is not None else item.get("p_launcher"),
            "p_launcher": item.get("p_launcher"),
            "winner": item.get("winner"),
            "correct": item.get("correct"),
            "gate": item.get("gate"),
            "residual": item.get("residual"),
            "source": item.get("source"),
        }
        recs.append(rec)
        if len(recs) > DEFAULT_SPECIFICS_CAP:
            recs = recs[-DEFAULT_SPECIFICS_CAP:]
    # running heuristic stats (compact, preserved across runs)
    stats = dict(heur.get("stats") or {})
    if item.get("correct") is not None:
        stats["n"] = int(stats.get("n") or 0) + 1
        stats["n_correct"] = int(stats.get("n_correct") or 0) + (1 if item.get("correct") else 0)
        sport = str(item.get("sport") or "UNK")
        by = dict(stats.get("by_sport") or {})
        slot = dict(by.get(sport) or {"n": 0, "n_correct": 0})
        slot["n"] += 1
        slot["n_correct"] += 1 if item.get("correct") else 0
        by[sport] = slot
        stats["by_sport"] = by
        stats["acc"] = stats["n_correct"] / stats["n"] if stats["n"] else None
    heur["stats"] = stats
    heur.setdefault("jars", prev.get("heuristics", {}).get("jars") or heur.get("jars") or [])
    heur.setdefault("node_weights", prev.get("heuristics", {}).get("node_weights") or heur.get("node_weights") or {})
    if not preserve_heuristics:
        # still keep any newly computed stats; drop prior jars only if explicitly asked
        pass
    meta = dict(prev.get("meta") or {})
    meta["steps"] = int(meta.get("steps") or 0) + 1
    meta["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    meta["label"] = "speculative modeling only"
    knowledge = {
        "label": "speculative modeling only",
        "world_model": dict(prev.get("world_model") or WORLD_MODEL),
        "heuristics": heur,
        "specifics": {"records": recs, "n": len(recs)},
        "meta": meta,
    }
    _CFG["last_knowledge"] = knowledge
    _CFG["dirty"] = True
    # persist incrementally so a crash still keeps heuristics
    try:
        save_knowledge(knowledge)
    except OSError:
        pass
    return knowledge


def Loop(input, knowledge):
    context = process_previous_knowledge(knowledge, heuristics=True, specifics="on_demand", truncate=True)
    output = process(input, context)
    knowledge = update_knowledge(previous=knowledge, new=output, preserve_heuristics=True, retain_specifics=True)
    return output, knowledge


def _bounds() -> tuple[int | None, float | None]:
    max_steps = _CFG.get("max_steps")
    if max_steps is None:
        max_steps = _env_int("OROBORO_LOOP_MAX_STEPS")
    seconds = _CFG.get("seconds")
    if seconds is None:
        seconds = _env_float("OROBORO_LOOP_SECONDS")
    return max_steps, seconds


def _get_observer() -> Callable[[], Any]:
    obs = _CFG.get("observer")
    if obs is not None:
        return obs
    adapter = _CFG.get("adapter") or os.environ.get("OROBORO_LOOP_ADAPTER") or "sports"
    if callable(adapter):
        fn = adapter
    elif adapter == "stdin":
        from oroboro_loop.adapters import stdin_observer
        fn = stdin_observer()
    else:
        from oroboro_loop.adapters import sports_observer
        fn = sports_observer(data_dir=_CFG.get("data_dir"))
    _CFG["observer"] = fn
    return fn


def observe():
    """Next input from the configured adapter (sports stream or stdin).

    Raises LoopStop (SystemExit) when the stream ends or a bound is hit.
    """
    max_steps, seconds = _bounds()
    if _CFG.get("started") is None:
        _CFG["started"] = time.monotonic()
    if seconds is not None and (time.monotonic() - _CFG["started"]) >= seconds:
        raise LoopStop(0)
    if max_steps is not None and _CFG["steps"] >= max_steps:
        raise LoopStop(0)
    fn = _get_observer()
    try:
        item = fn()
    except StopIteration:
        raise LoopStop(0) from None
    if item is None:
        raise LoopStop(0)
    _CFG["steps"] += 1
    return item


def run_loop(
    knowledge: dict[str, Any] | None = None,
    *,
    max_steps: int | None = None,
    seconds: float | None = None,
    adapter: Any = None,
    knowledge_path: str | os.PathLike | None = None,
    data_dir: str | os.PathLike | None = None,
    reset: bool = False,
    quiet: bool = False,
    on_step: Callable[[dict, dict], None] | None = None,
) -> dict[str, Any]:
    """Bounded `while True: input=observe(); output, knowledge=Loop(...)`."""
    configure(
        adapter=adapter, max_steps=max_steps, seconds=seconds,
        knowledge_path=knowledge_path, data_dir=data_dir, reset=reset, quiet=quiet,
    )
    if knowledge is None:
        knowledge = {}
    last_output = None
    try:
        while True:
            inp = observe()
            last_output, knowledge = Loop(inp, knowledge)
            if on_step:
                on_step(last_output, knowledge)
            elif not quiet:
                _print_step(last_output, knowledge)
    except LoopStop:
        pass
    except KeyboardInterrupt:
        if not quiet:
            print("\ninterrupted; knowledge flushed", flush=True)
        if knowledge:
            save_knowledge(knowledge)
        raise
    if knowledge:
        save_knowledge(knowledge)
    return knowledge if last_output is None else {"knowledge": knowledge, "last": last_output}


def _print_step(output: Mapping[str, Any], knowledge: Mapping[str, Any]) -> None:
    it = output.get("item") or {}
    acc = output.get("running_acc")
    acc_s = f"{acc:.3f}" if isinstance(acc, float) else "-"
    n = output.get("running_n") or 0
    flag = "OK" if it.get("correct") is True else ("MISS" if it.get("correct") is False else "—")
    who = it.get("matchup") or f"{it.get('away','?')} @ {it.get('home','?')}"
    sport = it.get("sport") or it.get("kind") or ""
    p = it.get("p") if it.get("p") is not None else it.get("p_launcher")
    p_s = f"{float(p):.3f}" if p is not None else "-"
    step = (knowledge.get("meta") or {}).get("steps")
    print(f"step {step}: {sport} {who}  p={p_s}  {flag}  acc={acc_s} n={n}", flush=True)
