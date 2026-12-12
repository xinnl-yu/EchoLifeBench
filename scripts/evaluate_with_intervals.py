"""Evaluate one model and write manuscript-style cluster-bootstrap intervals."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from echolifebench.analysis import evaluate_with_intervals
from echolifebench.schema import load_items, load_predictions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--n-boot", type=int, default=10_000)
    parser.add_argument("--master-seed", type=int, default=0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    report = evaluate_with_intervals(
        load_items(args.items),
        load_predictions(args.predictions),
        model_id=args.model_id,
        n_boot=args.n_boot,
        master_seed=args.master_seed,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["analysis"], ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

