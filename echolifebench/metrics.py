"""Aggregate metrics for EchoLifeBench predictions."""

from __future__ import annotations

import math
import hashlib
import statistics
from collections import defaultdict
from typing import Any, Callable, Iterable, Sequence

import numpy as np

from .protocol import BOOTSTRAP_MASTER_SEED, BOOTSTRAP_RESAMPLES, PCK_THRESHOLDS

INVALID = "INVALID"


def _confusion(gold: Sequence[str], pred: Sequence[str], labels: Sequence[str]) -> list[list[int]]:
    index = {label: i for i, label in enumerate(labels)}
    n_cols = len(labels) + 1  # last column collects predictions outside the label set
    matrix = [[0] * n_cols for _ in labels]
    for g, p in zip(gold, pred):
        row = index.get(g)
        if row is None:
            continue
        col = index.get(p, len(labels))
        matrix[row][col] += 1
    return matrix


def _mcc_gorodkin(matrix: list[list[int]]) -> float | None:
    """K-category correlation coefficient (Gorodkin, 2004)."""
    n = sum(sum(row) for row in matrix)
    if n == 0:
        return None
    rows = [sum(row) for row in matrix]
    cols = [sum(matrix[i][j] for i in range(len(matrix))) for j in range(len(matrix[0]))]
    trace = sum(matrix[i][i] for i in range(min(len(matrix), len(matrix[0]))))
    # rows cover the reference labels only; the extra predicted column has no row sum
    num = n * trace - sum(r * c for r, c in zip(rows, cols[: len(rows)]))
    den_a = n * n - sum(r * r for r in rows)
    den_b = n * n - sum(c * c for c in cols)
    if den_a <= 0 or den_b <= 0:
        # Match the manuscript analysis and sklearn convention for degenerate
        # predictions (for example, every item predicted as INVALID).
        return 0.0
    return num / math.sqrt(den_a * den_b)


def _prespecified_labels(
    records: Sequence[dict[str, Any]], labels: Sequence[str] | None
) -> list[str]:
    """Resolve the fixed reference-class vocabulary for one scored target."""
    if labels is not None:
        resolved = list(labels)
    else:
        vocabularies = {
            tuple(record["reference_classes"])
            for record in records
            if record.get("reference_classes") is not None
        }
        if len(vocabularies) != 1:
            raise ValueError(
                "classification records must carry one consistent prespecified "
                "reference_classes vocabulary"
            )
        resolved = list(vocabularies.pop())
    if not resolved or len(resolved) != len(set(resolved)):
        raise ValueError("reference classes must be non-empty and unique")
    observed = {record.get("reference_class") for record in records}
    outside = sorted(label for label in observed if label is not None and label not in resolved)
    if outside:
        raise ValueError(f"reference classes missing observed labels: {outside}")
    return resolved


def classification_metrics(
    records: Sequence[dict[str, Any]], labels: Sequence[str] | None = None
) -> dict[str, Any]:
    gold = [r["reference_class"] for r in records]
    pred = [r["prediction_class"] or INVALID for r in records]
    labels = _prespecified_labels(records, labels)
    matrix = _confusion(gold, pred, labels)
    k = len(labels)
    recalls: list[float | None] = []
    f1s: list[float] = []
    for i in range(k):
        tp = matrix[i][i]
        fn = sum(matrix[i]) - tp
        fp = sum(matrix[j][i] for j in range(k)) - tp
        recalls.append(tp / (tp + fn) if tp + fn else None)
        denominator = 2 * tp + fp + fn
        f1s.append(2 * tp / denominator if denominator else 0.0)
    return {
        "n": len(records),
        "n_classes": k,
        "balanced_accuracy": (
            statistics.fmean(recall for recall in recalls if recall is not None)
            if all(recall is not None for recall in recalls)
            else None
        ),
        "macro_f1": statistics.fmean(f1s),
        "mcc": _mcc_gorodkin(matrix),
        "per_class_recall": dict(zip(labels, recalls)),
    }


def fixed_choice_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Track A exact-match accuracy with invalid responses retained as failures."""
    correct = [bool(record.get("correct")) for record in records]
    return {
        "n": len(records),
        "n_valid": sum(bool(record.get("valid")) for record in records),
        "exact_match_a": statistics.fmean(correct) if correct else None,
    }


def frame_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    records = [r for r in records if "exact" in r]
    exact = [bool(r["exact"]) for r in records]
    tol = [bool(r["within_tolerance"]) for r in records]
    diffs = [r["abs_diff"] for r in records if r["abs_diff"] is not None]
    return {
        "n": len(records),
        "exact_accuracy": statistics.fmean(exact) if exact else None,
        "tolerance_accuracy": statistics.fmean(tol) if tol else None,
        "median_abs_frame_error": statistics.median(diffs) if diffs else None,
    }


def point_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    records = [r for r in records if "distance" in r]
    out: dict[str, Any] = {"n": len(records)}
    for thr in PCK_THRESHOLDS:
        key = f"pck_{thr:.2f}"
        hits = [bool(r[key]) for r in records]
        out[key] = statistics.fmean(hits) if hits else None
    dists = [r["distance"] for r in records if r["distance"] is not None]
    out["median_distance"] = statistics.median(dists) if dists else None
    return out


def line_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    records = [r for r in records if "endpoint_distances" in r]
    out: dict[str, Any] = {"n": len(records), "n_endpoints": 2 * len(records)}
    for thr in PCK_THRESHOLDS:
        key = f"pck_{thr:.2f}"
        hits = [bool(hit) for record in records for hit in record[key]]
        out[key] = statistics.fmean(hits) if hits else None
    distances = [
        distance
        for record in records
        for distance in record["endpoint_distances"]
        if distance is not None
    ]
    out["median_endpoint_distance"] = statistics.median(distances) if distances else None
    return out


def measurement_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    by_unit: dict[str, list[float]] = defaultdict(list)
    rel_by_unit: dict[str, list[float]] = defaultdict(list)
    mismatched = 0
    for r in records:
        ref = r["reference"]
        unit = ref["unit"]
        if r.get("unit_mismatch"):
            mismatched += 1
            continue
        if "abs_error" in r:
            by_unit[unit].append(r["abs_error"])
        if r.get("rel_error") is not None:
            rel_by_unit[unit].append(r["rel_error"])
    out: dict[str, Any] = {
        "n": len(records),
        "n_valid": sum(bool(r.get("valid")) for r in records),
        "valid_numeric_rate": statistics.fmean(bool(r.get("valid")) for r in records)
        if records
        else None,
        "relative_success_5pct": statistics.fmean(
            bool(r.get("relative_success_5pct")) for r in records
        )
        if records
        else None,
        "relative_success_10pct": statistics.fmean(
            bool(r.get("relative_success_10pct")) for r in records
        )
        if records
        else None,
        "unit_mismatch": mismatched,
        "by_unit": {},
    }
    for unit in sorted(by_unit):
        out["by_unit"][unit] = {
            "n": len(by_unit[unit]),
            "median_absolute_error": statistics.median(by_unit[unit]),
            "median_relative_error": statistics.median(rel_by_unit[unit]) if rel_by_unit[unit] else None,
        }
    return out


def task_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        raise ValueError("task_metrics requires at least one record")
    if records[0].get("score_kind") == "fixed_choice":
        return fixed_choice_metrics(records)
    family = records[0]["task_family"]
    if family == "classification":
        return classification_metrics(records)
    if family == "localization":
        if records[0].get("loc_kind") == "point":
            return point_metrics(records)
        if records[0].get("loc_kind") == "line":
            return line_metrics(records)
        return frame_metrics(records)
    return measurement_metrics(records)


def derive_bootstrap_seed(master_seed: int, *components: str) -> int:
    """Derive a stable child seed using the manuscript's SHA-256 schedule."""
    if not components or any(not str(component).strip() for component in components):
        raise ValueError("bootstrap seed components must be non-empty")
    context = "|".join(str(component) for component in components)
    digest = hashlib.sha256(f"{master_seed}|{context}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def _linear_quantile(values: Sequence[float], probability: float) -> float:
    """NumPy-compatible linear quantile for an already sorted sequence."""
    if not values:
        raise ValueError("quantile requires at least one value")
    position = (len(values) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return values[lower]
    weight = position - lower
    return values[lower] * (1.0 - weight) + values[upper] * weight


def cluster_bootstrap(
    records: Sequence[dict[str, Any]],
    metric_fn: Callable[[Sequence[dict[str, Any]]], float | None],
    *,
    seed_context: Sequence[str],
    cluster_key: str = "cluster",
    n_boot: int = BOOTSTRAP_RESAMPLES,
    master_seed: int = BOOTSTRAP_MASTER_SEED,
) -> tuple[float | None, float | None]:
    """Manuscript-style percentile bootstrap over patient/video clusters.

    ``seed_context`` must identify the model, task and metric (additional
    components are allowed). Missing cluster identifiers are rejected instead
    of silently changing the resampling unit.
    """
    if n_boot <= 0:
        raise ValueError("n_boot must be positive")
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, record in enumerate(records):
        cluster = record.get(cluster_key)
        if cluster is None or not str(cluster).strip():
            raise ValueError(f"record {index} is missing required cluster key {cluster_key!r}")
        groups[str(cluster)].append(record)
    keys = sorted(groups)
    if len(keys) < 2:
        return None, None
    rng = np.random.Generator(
        np.random.PCG64(derive_bootstrap_seed(master_seed, *seed_context))
    )
    values: list[float] = []
    for _ in range(n_boot):
        sample: list[dict[str, Any]] = []
        indices = rng.integers(0, len(keys), size=len(keys))
        for index in indices:
            sample.extend(groups[keys[int(index)]])
        v = metric_fn(sample)
        if v is not None and not math.isnan(v):
            values.append(v)
    if not values:
        return None, None
    values.sort()
    lo = _linear_quantile(values, 0.025)
    hi = _linear_quantile(values, 0.975)
    return lo, hi
