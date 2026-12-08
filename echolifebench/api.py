"""High-level evaluation entry point."""

from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any, Iterable

from .metrics import task_metrics
from .schema import Item
from .scoring import score_item


def _group_key(record: dict[str, Any]) -> str:
    """Split tasks that appear on both tracks or with two localization kinds."""
    suffix = record.get("loc_kind", "")
    return f"{record['task_id']} [{suffix}]" if suffix else record["task_id"]


def _family_key(record: dict[str, Any]) -> str:
    if record["task_family"] != "localization":
        return record["task_family"]
    return f"localization_{record.get('loc_kind', 'frame')}"


def _average_metrics(per_task: list[dict[str, Any]]) -> dict[str, Any]:
    """Average scalar task-level metrics instead of pooling different class spaces."""
    out: dict[str, Any] = {"n_tasks": len(per_task)}
    keys = [k for k, v in per_task[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    for key in keys:
        values = [m[key] for m in per_task if isinstance(m.get(key), (int, float)) and not isinstance(m.get(key), bool)]
        out[key] = statistics.fmean(values) if values else None
    return out


def evaluate(items: Iterable[Item], predictions: dict[str, str]) -> dict[str, Any]:
    """Score a prediction dictionary against a list of items.

    Parameters
    ----------
    items:
        Items loaded with :func:`echolifebench.schema.load_items`.
    predictions:
        Mapping from ``item_id`` to the raw model response. Missing items are
        scored as invalid, so a model that refuses to answer is penalised.
    """
    per_item: list[dict[str, Any]] = []
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        record = score_item(item, predictions.get(item.item_id, ""))
        per_item.append(record)
        grouped[_group_key(record)].append(record)

    by_task = {task: task_metrics(recs) for task, recs in sorted(grouped.items())}

    families: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for task, recs in grouped.items():
        families[_family_key(recs[0])].append(by_task[task])

    return {
        "per_item": per_item,
        "by_task": by_task,
        "summary": {
            "n_items": len(per_item),
            "n_valid": sum(1 for r in per_item if r["valid"]),
            "n_tasks": len(grouped),
            "by_family": {fam: _average_metrics(m) for fam, m in sorted(families.items())},
        },
    }
