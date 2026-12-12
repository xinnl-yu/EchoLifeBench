"""Validate a private evaluator JSONL manifest against the published scope."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from echolifebench.protocol import validate_manuscript_scope
from echolifebench.schema import load_items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path, help="frozen evaluator JSONL")
    args = parser.parse_args(argv)
    counts = validate_manuscript_scope(load_items(args.items))
    print(json.dumps(counts, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
