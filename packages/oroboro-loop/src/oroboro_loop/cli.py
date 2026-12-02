"""CLI: oroboro-loop run | show | match

Speculative modeling only.
"""
from __future__ import annotations

import argparse
import json
import sys

from oroboro_loop.core import (
    LoopStop,
    knowledge_path,
    load_knowledge,
    run_loop,
    save_knowledge,
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="oroboro-loop",
        description="Bounded Oroboro Loop (speculative modeling only).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run observe() → Loop until a bound or the stream ends")
    r.add_argument("--adapter", choices=["sports", "stdin"], default="sports")
    r.add_argument("--max-steps", type=int, default=None, dest="max_steps")
    r.add_argument("--seconds", type=float, default=None)
    r.add_argument("--knowledge", default=None, help="JSON path (default: oroboro_loop_knowledge.json)")
    r.add_argument("--data-dir", default=None, dest="data_dir")
    r.add_argument("--reset", action="store_true", help="ignore and replace persisted knowledge")
    r.add_argument("--quiet", action="store_true")
    r.add_argument("--budget", type=int, default=None, help="specifics context budget in bytes")

    s = sub.add_parser("show", help="print the persisted knowledge summary")
    s.add_argument("--knowledge", default=None)

    m = sub.add_parser("match", help="print the pseudocode → function match table")
    m.add_argument("--json", action="store_true", dest="as_json")

    args = p.parse_args(argv)
    if args.cmd == "run":
        return _run(args)
    if args.cmd == "show":
        return _show(args)
    if args.cmd == "match":
        return _match(args)
    return 2


def _run(args) -> int:
    try:
        result = run_loop(
            {},
            max_steps=args.max_steps,
            seconds=args.seconds,
            adapter=args.adapter,
            knowledge_path=args.knowledge,
            data_dir=args.data_dir,
            reset=args.reset,
            quiet=args.quiet,
        )
    except KeyboardInterrupt:
        return 130
    except LoopStop:
        return 0
    knowledge = result.get("knowledge") if isinstance(result, dict) and "knowledge" in result else result
    meta = (knowledge or {}).get("meta") or {}
    stats = ((knowledge or {}).get("heuristics") or {}).get("stats") or {}
    path = args.knowledge or knowledge_path()
    if not args.quiet:
        acc = stats.get("acc")
        acc_s = f"{acc:.3f}" if isinstance(acc, float) else "-"
        print(
            f"done. steps={meta.get('steps', 0)}  acc={acc_s}  "
            f"n={stats.get('n', 0)}  knowledge={path}",
            flush=True,
        )
    return 0


def _show(args) -> int:
    path = args.knowledge or knowledge_path()
    k = load_knowledge(path)
    if not k:
        print(f"no knowledge at {path}", file=sys.stderr)
        return 1
    heur = k.get("heuristics") or {}
    stats = heur.get("stats") or {}
    specs = k.get("specifics") or {}
    recs = specs.get("records") or []
    print(json.dumps({
        "label": k.get("label"),
        "path": str(path),
        "steps": (k.get("meta") or {}).get("steps"),
        "updated_at": (k.get("meta") or {}).get("updated_at"),
        "heuristics": {
            "n_jars": len(heur.get("jars") or []),
            "has_node_weights": bool(heur.get("node_weights")),
            "stats": stats,
        },
        "specifics_n": specs.get("n", len(recs)),
        "last": recs[-3:] if recs else [],
    }, indent=2, default=str))
    return 0


def _match(args) -> int:
    from oroboro_loop.matches import MATCHES, unmatched, summary
    if args.as_json:
        print(json.dumps({"matches": MATCHES, "unmatched": unmatched(), "summary": summary()}, indent=2))
        return 0
    print(summary()["markdown"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
