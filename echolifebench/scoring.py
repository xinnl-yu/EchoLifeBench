"""Per-item scoring for EchoLifeBench."""

from __future__ import annotations

import math
from typing import Any

from .parsing import parse_frame_index, parse_measurement, parse_option_id, parse_point
from .schema import Item

FRAME_TOLERANCE = 1
PCK_THRESHOLDS = (0.02, 0.10)


def score_item(item: Item, response: str) -> dict[str, Any]:
    """Score one model response against one item.

    Invalid or refused responses are recorded with ``valid=False`` and scored as
    failures, matching the benchmark protocol.
    """
    record: dict[str, Any] = {
        "item_id": item.item_id,
        "task_id": item.task_id,
        "task_family": item.task_family,
        "track": item.track,
        "valid": False,
    }
    cluster = item.meta.get("cluster")
    if cluster is not None:
        record["cluster"] = cluster

    if "option_id" in item.answer:  # Track A fixed choice
        candidate = parse_option_id(response, [o.id for o in item.options])
        gold_option = item.answer["option_id"]
        record["valid"] = candidate is not None
        record["correct"] = candidate == gold_option
        record["prediction"] = candidate
        record["reference"] = gold_option
        if item.task_family == "classification":
            record["reference_class"] = item.gold_class()
            record["prediction_class"] = item.class_of_option(candidate)
        elif item.task_family == "localization":
            record["loc_kind"] = "option"
            record["exact"] = record["correct"]
            record["within_tolerance"] = record["correct"]
            record["abs_diff"] = 0 if record["correct"] else None

    elif item.task_family == "localization" and "frame_index" in item.answer:
        candidate = parse_frame_index(response)
        gold = int(item.answer["frame_index"])
        record["loc_kind"] = "frame"
        record["valid"] = candidate is not None
        record["prediction"] = candidate
        record["reference"] = gold
        diff = abs(candidate - gold) if candidate is not None else None
        record["abs_diff"] = diff
        record["exact"] = diff == 0
        record["within_tolerance"] = diff is not None and diff <= FRAME_TOLERANCE

    elif item.task_family == "localization":
        candidate = parse_point(response)
        gold = (float(item.answer["x"]), float(item.answer["y"]))
        record["loc_kind"] = "point"
        record["valid"] = candidate is not None
        record["prediction"] = candidate
        record["reference"] = gold
        dist = math.hypot(candidate[0] - gold[0], candidate[1] - gold[1]) if candidate else None
        record["distance"] = dist
        for thr in PCK_THRESHOLDS:
            record[f"pck_{thr:.2f}"] = dist is not None and dist <= thr

    else:  # measurement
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
    return record
