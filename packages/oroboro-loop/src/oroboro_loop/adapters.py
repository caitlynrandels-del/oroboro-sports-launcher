"""Observers: sports (ESPN finals + launcher predictions) and stdin.

Heuristics are the jars / node weights already fit in the sports-launcher
backtests. Specifics are the per-game records. Speculative modeling only.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Iterator

_BUNDLE = Path(__file__).resolve().parent / "data" / "bundle.json"
_CACHED_BUNDLE: dict[str, Any] | None = None

# well-known locations for the already-published scored games
_SEARCH = [
    "out/backtests/2026-12-01/scored_all_games.csv",
    "out/backtests/2026-12-01/dec1_2026_games.json",
]


def _load_bundle() -> dict[str, Any]:
    global _CACHED_BUNDLE
    if _CACHED_BUNDLE is None:
        if _BUNDLE.is_file():
            _CACHED_BUNDLE = json.loads(_BUNDLE.read_text())
        else:
            _CACHED_BUNDLE = {"heuristics": {}, "dec1_games": [], "history_sample": []}
    return _CACHED_BUNDLE


def bundled_heuristics() -> dict[str, Any]:
    return dict(_load_bundle().get("heuristics") or {})


def _candidate_roots(data_dir: str | os.PathLike | None = None) -> list[Path]:
    roots: list[Path] = []
    env = os.environ.get("OROBORO_SPORTS_DATA") or data_dir
    if env:
        roots.append(Path(env).expanduser())
    cwd = Path.cwd()
    roots.append(cwd)
    roots.extend(cwd.parents)
    # box workdirs used while building this package
    for extra in (
        Path("/workspace/oroboro-sports"),
        Path("/workspace/oroboro-sports-launcher"),
        Path(__file__).resolve().parents[4] if len(__file__.split("/")) > 4 else Path("."),
    ):
        if extra.exists():
            roots.append(extra)
    # unique, existing
    out, seen = [], set()
    for r in roots:
        try:
            r = r.resolve()
        except OSError:
            continue
        if r in seen or not r.exists():
            continue
        seen.add(r)
        out.append(r)
    return out


def find_repo_games(data_dir: str | os.PathLike | None = None) -> list[dict[str, Any]] | None:
    """Load the full scored_all_games.csv if the launcher repo (or a data dir) is present."""
    for root in _candidate_roots(data_dir):
        csv_path = root / "out/backtests/2026-12-01/scored_all_games.csv"
        if not csv_path.is_file():
            # maybe data_dir *is* the 2026-12-01 folder or out/
            for cand in (
                root / "scored_all_games.csv",
                root / "2026-12-01/scored_all_games.csv",
                root / "backtests/2026-12-01/scored_all_games.csv",
            ):
                if cand.is_file():
                    csv_path = cand
                    break
            else:
                continue
        games = []
        with csv_path.open(newline="") as f:
            for row in csv.DictReader(f):
                def fnum(x):
                    try:
                        return float(x) if x not in (None, "") else None
                    except ValueError:
                        return None
                def inum(x):
                    try:
                        return int(float(x)) if x not in (None, "") else None
                    except ValueError:
                        return None
                games.append({
                    "kind": "game",
                    "sport": (row.get("sport") or "").upper(),
                    "day": row.get("day"),
                    "home": row.get("ha"),
                    "away": row.get("aa"),
                    "p_launcher": fnum(row.get("p_launcher")),
                    "p_elo": fnum(row.get("p_elo")),
                    "p_record": fnum(row.get("p_record_baseline")),
                    "pred_home": fnum(row.get("pred_home")),
                    "pred_away": fnum(row.get("pred_away")),
                    "home_score": inum(row.get("hs")),
                    "away_score": inum(row.get("as_")),
                    "y": inum(row.get("y")),
                    "source": "scored_all_games",
                })
        if games:
            return games
    return None


def bundled_games() -> list[dict[str, Any]]:
    b = _load_bundle()
    # history sample first (chronological), then Dec 1 richer records
    hist = list(b.get("history_sample") or [])
    dec1 = list(b.get("dec1_games") or [])
    # drop history rows that are already in dec1 (same day 20261201)
    dec1_keys = {(g.get("sport"), g.get("day"), g.get("home"), g.get("away")) for g in dec1}
    out = []
    for g in hist:
        key = (g.get("sport"), g.get("day"), g.get("home"), g.get("away"))
        if key in dec1_keys:
            continue
        rec = dict(g)
        rec["kind"] = "game"
        out.append(rec)
    for g in dec1:
        rec = dict(g)
        rec["kind"] = "game"
        out.append(rec)
    return out


def iter_sports_games(data_dir: str | os.PathLike | None = None) -> Iterator[dict[str, Any]]:
    games = find_repo_games(data_dir)
    if games is None:
        games = bundled_games()
    for g in games:
        yield g


def sports_observer(data_dir: str | os.PathLike | None = None) -> Callable[[], dict[str, Any]]:
    it = iter_sports_games(data_dir)
    def _next():
        return next(it)
    return _next


def stdin_observer(stream=None) -> Callable[[], dict[str, Any]]:
    src = stream if stream is not None else sys.stdin
    def _next():
        line = src.readline()
        if line == "":
            raise StopIteration
        text = line.rstrip("\n")
        if not text:
            return {"kind": "stdin", "text": "", "line": text}
        if text.lstrip().startswith("{") or text.lstrip().startswith("["):
            try:
                obj = json.loads(text)
                if isinstance(obj, dict):
                    obj.setdefault("kind", obj.get("kind") or "stdin")
                    return obj
                return {"kind": "stdin", "value": obj, "line": text}
            except json.JSONDecodeError:
                pass
        return {"kind": "stdin", "text": text, "line": text, "value": text}
    return _next
