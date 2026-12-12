"""Command-line entry point: ``python -m echolifebench.score``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .api import evaluate
from .schema import load_items, load_predictions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score EchoLifeBench predictions.")
    parser.add_argument("items", type=Path, help="JSONL file of benchmark items")
    parser.add_argument("predictions", type=Path, help="JSONL file of {'item_id', 'response'} records")
    parser.add_argument("--out", type=Path, default=None, help="optional path for the full report")
    args = parser.parse_args(argv)

    items = load_items(args.items)
    predictions = load_predictions(args.predictions)
    report = evaluate(items, predictions)

    print(json.dumps(report["summary"], indent=2, sort_keys=True, default=str))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str), encoding="utf-8")
        print(f"\nfull report written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
