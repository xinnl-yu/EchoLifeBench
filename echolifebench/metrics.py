"""Aggregate metrics for EchoLifeBench predictions."""

from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict
from typing import Any, Callable, Iterable, Sequence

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
        return None
    return num / math.sqrt(den_a * den_b)


def classification_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    gold = [r["reference_class"] for r in records]
    pred = [r["prediction_class"] or INVALID for r in records]
    labels = sorted({g for g in gold if g is not None})
    if not labels:
        return {"n": len(records)}
    matrix = _confusion(gold, pred, labels)
    k = len(labels)
    recalls, f1s = [], []
    for i in range(k):
        tp = matrix[i][i]
        fn = sum(matrix[i]) - tp
        fp = sum(matrix[j][i] for j in range(k))
        recalls.append(tp / (tp + fn) if tp + fn else 0.0)
        precision = tp / (tp + fp) if tp + fp else 0.0
        f1s.append(2 * precision * recalls[-1] / (precision + recalls[-1]) if precision + recalls[-1] else 0.0)
    return {
        "n": len(records),
        "n_classes": k,
        "balanced_accuracy": statistics.fmean(recalls),
        "macro_f1": statistics.fmean(f1s),
        "mcc": _mcc_gorodkin(matrix),
        "per_class_recall": dict(zip(labels, recalls)),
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
    for thr in (0.02, 0.05, 0.10):
        key = f"pck_{thr:.2f}"
        hits = [bool(r[key]) for r in records]
        out[key] = statistics.fmean(hits) if hits else None
    dists = [r["distance"] for r in records if r["distance"] is not None]
    out["median_distance"] = statistics.median(dists) if dists else None
    return out


def line_metrics(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    records = [r for r in records if "endpoint_distances" in r]
    out: dict[str, Any] = {"n": len(records), "n_endpoints": 2 * len(records)}
    for thr in (0.02, 0.05, 0.10):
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


def cluster_bootstrap(
    records: Sequence[dict[str, Any]],
    metric_fn: Callable[[Sequence[dict[str, Any]]], float | None],
    cluster_key: str = "cluster",
    n_boot: int = 10_000,
    seed: int = 0,
) -> tuple[float | None, float | None]:
    """Percentile cluster bootstrap over independent units (patients or videos)."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for i, r in enumerate(records):
        groups[str(r.get(cluster_key, i))].append(r)
    keys = list(groups)
    if len(keys) < 2:
        return None, None
    rng = random.Random(seed)
    values: list[float] = []
    for _ in range(n_boot):
        sample: list[dict[str, Any]] = []
        for _ in keys:
            sample.extend(groups[rng.choice(keys)])
        v = metric_fn(sample)
        if v is not None and not math.isnan(v):
            values.append(v)
    if not values:
        return None, None
    values.sort()
    lo = values[int(0.025 * (len(values) - 1))]
    hi = values[int(0.975 * (len(values) - 1))]
    return lo, hi
