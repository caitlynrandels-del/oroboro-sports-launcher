#!/usr/bin/env python3
"""Decode assets-b64/**/*.b64 into the matching paths under the repo root."""
from __future__ import annotations
import base64
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "assets-b64"


def main() -> int:
    if not SRC.is_dir():
        print("No assets-b64/ directory; nothing to decode.", file=sys.stderr)
        return 0
    written = 0
    for b64_path in sorted(SRC.rglob("*.b64")):
        rel = b64_path.relative_to(SRC)
        dest = ROOT / rel.with_suffix("")  # drop .b64, keep .png / .xlsx
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = base64.b64decode("".join(b64_path.read_text().split()))
        if dest.exists() and dest.read_bytes() == data:
            continue
        dest.write_bytes(data)
        written += 1
        print(f"wrote {dest.relative_to(ROOT)} ({len(data)} bytes)")
    print(f"decoded {written} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
