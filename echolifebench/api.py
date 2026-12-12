"""High-level evaluation entry point."""

from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any, Iterable

from .metrics import task_metrics
from .schema import Item
from .scoring import score_item


def _group_key(record: dict[str, Any]) -> str:
    """Split one task definition into its prespecified scored targets."""
    score_kind = record.get("score_kind", record["task_family"])
    target = record.get("atomic_target")
    suffix = score_kind if not target else f"{target}; {score_kind}"
    return f"{record['task_id']} [{suffix}]"


def _family_key(record: dict[str, Any]) -> str:
    score_kind = record.get("score_kind", record["task_family"])
    if score_kind == "fixed_choice":
        return f"{record['task_family']}_fixed_choice"
    if record["task_family"] == "localization":
        return f"localization_{score_kind}"
    return record["task_family"]


def _average_metrics(per_task: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate counts and macro-average scalar metrics across scoring groups."""
    out: dict[str, Any] = {"n_scoring_groups": len(per_task)}
    count_keys = {"n", "n_valid", "n_endpoints", "unit_mismatch"}
    excluded_keys = {"n_classes"}
    keys = sorted(
        {
            key
            for metrics in per_task
            for key, value in metrics.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        }
    )
    for key in keys:
        if key in excluded_keys:
            continue
        values = [m[key] for m in per_task if isinstance(m.get(key), (int, float)) and not isinstance(m.get(key), bool)]
        if not values:
            out[key] = None
        elif key in count_keys:
            out[key] = sum(values)
        else:
            out[key] = statistics.fmean(values)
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
    items = list(items)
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
            "n_task_definitions": len({item.task_id for item in items}),
            "n_scoring_groups": len(grouped),
            "by_family": {fam: _average_metrics(m) for fam, m in sorted(families.items())},
        },
    }
