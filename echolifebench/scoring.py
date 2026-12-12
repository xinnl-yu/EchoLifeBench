"""Per-item scoring for EchoLifeBench."""

from __future__ import annotations

import math
from typing import Any

from .parsing import parse_frame_index, parse_line, parse_measurement, parse_option_id, parse_point
from .protocol import FRAME_TOLERANCE, PCK_THRESHOLDS
from .schema import Item


def _distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _match_endpoints(
    predicted: tuple[tuple[float, float], tuple[float, float]],
    reference: tuple[tuple[float, float], tuple[float, float]],
) -> tuple[float, float]:
    """Return endpoint distances after minimum-total-distance matching."""
    direct = (_distance(predicted[0], reference[0]), _distance(predicted[1], reference[1]))
    swapped = (_distance(predicted[0], reference[1]), _distance(predicted[1], reference[0]))
    return direct if sum(direct) <= sum(swapped) else swapped


def score_item(item: Item, response: str) -> dict[str, Any]:
    """Score one model response against one item.

    Invalid or refused responses are recorded with ``valid=False`` and scored as
    failures, matching the benchmark protocol.
    """
    record: dict[str, Any] = {
        "item_id": item.item_id,
        "dataset": item.dataset,
        "task_id": item.task_id,
        "task_family": item.task_family,
        "track": item.track,
        "atomic_target": item.atomic_target,
        "valid": False,
    }
    cluster = item.meta.get("cluster")
    if cluster is not None:
        record["cluster"] = cluster

    if item.track == "A":  # Track A is always an option-ID fixed choice
        candidate = parse_option_id(response, [o.id for o in item.options])
        gold_option = item.answer["option_id"]
        record["valid"] = candidate is not None
        record["correct"] = candidate == gold_option
        record["prediction"] = candidate
        record["reference"] = gold_option
        if item.task_family == "classification":
            record["score_kind"] = "classification"
            record["reference_class"] = item.gold_class()
            record["prediction_class"] = item.class_of_option(candidate)
            record["reference_classes"] = sorted(
                {option.cls or option.id for option in item.options}
            )
        else:
            record["score_kind"] = "fixed_choice"

    elif item.task_family == "localization" and "frame_index" in item.answer:
        candidate = parse_frame_index(response)
        gold = int(item.answer["frame_index"])
        record["loc_kind"] = "frame"
        record["score_kind"] = "frame"
        record["valid"] = candidate is not None
        record["prediction"] = candidate
        record["reference"] = gold
        diff = abs(candidate - gold) if candidate is not None else None
        record["abs_diff"] = diff
        record["exact"] = diff == 0
        record["within_tolerance"] = diff is not None and diff <= FRAME_TOLERANCE

    elif item.task_family == "localization" and "points" in item.answer:
        candidate = parse_line(response)
        gold = tuple((float(point["x"]), float(point["y"])) for point in item.answer["points"])
        record["loc_kind"] = "line"
        record["score_kind"] = "line"
        record["valid"] = candidate is not None
        record["prediction"] = candidate
        record["reference"] = gold
        distances = _match_endpoints(candidate, gold) if candidate else (None, None)
        record["endpoint_distances"] = distances
        for thr in PCK_THRESHOLDS:
            record[f"pck_{thr:.2f}"] = [
                distance is not None and distance <= thr for distance in distances
            ]

    elif item.task_family == "localization":
        candidate = parse_point(response)
        gold = (float(item.answer["x"]), float(item.answer["y"]))
        record["loc_kind"] = "point"
        record["score_kind"] = "point"
        record["valid"] = candidate is not None
        record["prediction"] = candidate
        record["reference"] = gold
        dist = _distance(candidate, gold) if candidate else None
        record["distance"] = dist
        for thr in PCK_THRESHOLDS:
            record[f"pck_{thr:.2f}"] = dist is not None and dist <= thr

    else:  # measurement
        record["score_kind"] = "measurement"
        gold_value = float(item.answer["value"])
        gold_unit = item.answer["unit"]
        parsed = parse_measurement(response, gold_unit)
        record["reference"] = {"value": gold_value, "unit": gold_unit}
        if parsed is None:
            record["prediction"] = None
        else:
            value, unit = parsed
            record["prediction"] = {"value": value, "unit": unit}
            if unit != gold_unit:
                record["unit_mismatch"] = f"{unit} != {gold_unit}"
            else:
                record["valid"] = True
                abs_error = abs(value - gold_value)
                record["abs_error"] = abs_error
                record["rel_error"] = abs_error / abs(gold_value) if gold_value else None
                record["relative_success_5pct"] = (
                    value == gold_value if gold_value == 0 else record["rel_error"] <= 0.05
                )
                record["relative_success_10pct"] = (
                    value == gold_value if gold_value == 0 else record["rel_error"] <= 0.10
                )
    return record
