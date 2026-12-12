"""Validate an EchoLifeBench JSONL item file and summarize its composition."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from echolifebench import load_items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path)
    args = parser.parse_args(argv)

    items = load_items(args.items)
    report = {
        "items": len(items),
        "task_definitions": len({item.task_id for item in items}),
        "datasets": dict(sorted(Counter(item.dataset for item in items).items())),
        "families": dict(sorted(Counter(item.task_family for item in items).items())),
        "tracks": dict(sorted(Counter(item.track for item in items).items())),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
