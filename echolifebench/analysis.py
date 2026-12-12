"""Manuscript-aligned point estimates and cluster-bootstrap intervals."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Sequence

from .api import _group_key, evaluate
from .metrics import cluster_bootstrap, derive_bootstrap_seed, task_metrics
from .protocol import BOOTSTRAP_MASTER_SEED, BOOTSTRAP_RESAMPLES
from .schema import Item

_COUNT_METRICS = {"n", "n_valid", "n_classes", "n_endpoints", "unit_mismatch"}


def _metric_specs(metrics: dict[str, Any]) -> list[tuple[str, tuple[str, ...]]]:
    specs: list[tuple[str, tuple[str, ...]]] = []
    for name, value in metrics.items():
        if name in _COUNT_METRICS:
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            specs.append((name, (name,)))
    for unit, values in metrics.get("by_unit", {}).items():
        for name, value in values.items():
            if name in _COUNT_METRICS:
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                specs.append((f"{name}[{unit}]", ("by_unit", unit, name)))
    return specs


def _metric_value(records: Sequence[dict[str, Any]], path: tuple[str, ...]) -> float | None:
    value: Any = task_metrics(records)
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def evaluate_with_intervals(
    items: Iterable[Item],
    predictions: dict[str, str],
    *,
    model_id: str,
    n_boot: int = BOOTSTRAP_RESAMPLES,
    master_seed: int = BOOTSTRAP_MASTER_SEED,
) -> dict[str, Any]:
    """Evaluate one model and add manuscript-style 95% confidence intervals.

    The input items must include ``meta.cluster`` using the dataset-specific
    participant or source-video identifier. Every child seed is derived from
    ``(model_id, scoring_group, metric_name)``.
    """
    if not model_id.strip():
        raise ValueError("model_id must be non-empty")
    report = evaluate(items, predictions)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in report["per_item"]:
        grouped[_group_key(record)].append(record)

    intervals: dict[str, dict[str, Any]] = {}
    for group_name, records in sorted(grouped.items()):
        point = task_metrics(records)
        group_intervals: dict[str, Any] = {}
        for metric_name, path in _metric_specs(point):
            context = (model_id, group_name, metric_name)
            low, high = cluster_bootstrap(
                records,
                lambda sample, metric_path=path: _metric_value(sample, metric_path),
                seed_context=context,
                n_boot=n_boot,
                master_seed=master_seed,
            )
            group_intervals[metric_name] = {
                "estimate": _metric_value(records, path),
                "ci95_low": low,
                "ci95_high": high,
                "child_seed": derive_bootstrap_seed(master_seed, *context),
                "n_boot": n_boot,
                "n_clusters": len({record["cluster"] for record in records}),
            }
        intervals[group_name] = group_intervals

    report["analysis"] = {
        "model_id": model_id,
        "master_seed": master_seed,
        "n_boot": n_boot,
        "method": "nonparametric percentile cluster bootstrap",
        "confidence_intervals": intervals,
    }
    return report

