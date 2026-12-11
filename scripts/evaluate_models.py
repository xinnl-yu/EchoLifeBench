"""Evaluate one or more prediction JSONL files with the same item set."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from echolifebench import evaluate, load_items, load_predictions


def _model_spec(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("use MODEL=predictions.jsonl")
    name, path = value.split("=", 1)
    if not name.strip() or not path.strip():
        raise argparse.ArgumentTypeError("model name and path must be non-empty")
    return name.strip(), Path(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path)
    parser.add_argument("models", nargs="+", type=_model_spec, metavar="MODEL=FILE")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    items = load_items(args.items)
    report = {
        name: evaluate(items, load_predictions(path))["summary"]
        for name, path in args.models
    }
    payload = json.dumps(report, indent=2, sort_keys=True)
    print(payload)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
