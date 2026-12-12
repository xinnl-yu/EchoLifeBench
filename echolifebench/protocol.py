"""Frozen protocol constants for the 8,940-item EchoLifeBench manuscript."""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

MANUSCRIPT_SCOPE = {
    "items": 8_940,
    "task_definitions": 47,
    "scored_targets": 68,
    "classification_targets": 18,
    "localization_targets": 16,
    "measurement_targets": 34,
    "models": 6,
}

BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_MASTER_SEED = 0
BOOTSTRAP_INTERVAL = (0.025, 0.975)

CLUSTER_UNIT_BY_DATASET = {
    "CAMUS": "participant",
    "EchoNet-Dynamic": "source_video",
    "EchoNet-LVH": "source_video",
    "EchoNet-Pediatric": "participant",
    "Fetal-WCSUH": "participant",
}

PCK_THRESHOLDS = (0.02, 0.05, 0.10)
PRIMARY_PCK_THRESHOLD = 0.05
FRAME_TOLERANCE = 1


def scope_counts(items: Iterable[Any]) -> dict[str, Any]:
    """Count manuscript task definitions and scored targets from item objects."""
    items = list(items)
    targets = {
        (item.task_family, item.task_id, item.atomic_target or item.task_id)
        for item in items
    }
    by_family = Counter(family for family, _, _ in targets)
    return {
        "items": len(items),
        "task_definitions": len({item.task_id for item in items}),
        "scored_targets": len(targets),
        "classification_targets": by_family["classification"],
        "localization_targets": by_family["localization"],
        "measurement_targets": by_family["measurement"],
    }


def validate_manuscript_scope(items: Iterable[Any]) -> dict[str, Any]:
    """Require an evaluator manifest to match the frozen manuscript scope."""
    observed = scope_counts(items)
    expected = {key: MANUSCRIPT_SCOPE[key] for key in observed}
    if observed != expected:
        differences = {
            key: {"observed": observed[key], "expected": expected[key]}
            for key in observed
            if observed[key] != expected[key]
        }
        raise ValueError(f"evaluator manifest does not match manuscript scope: {differences}")
    return observed

