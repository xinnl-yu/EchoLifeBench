"""Validation and parser regression tests."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from echolifebench.parsing import parse_option_id, parse_point
from echolifebench.protocol import MANUSCRIPT_SCOPE, scope_counts
from echolifebench.schema import load_items, load_predictions, parse_item


def _classification_item() -> dict:
    return {
        "item_id": "classification-probe",
        "dataset": "synthetic",
        "task_id": "PROBE",
        "task_family": "classification",
        "track": "A",
        "prompt": "Select one option.",
        "options": [{"id": "AA", "text": "first"}, {"id": "B", "text": "second"}],
        "answer": {"option_id": "AA"},
    }


def test_answer_type_and_multi_character_option_ids():
    item = _classification_item()
    item["task_family"] = "localization"
    parsed = parse_item(item)
    assert parsed.answer_type == "option_id"
    assert parse_option_id("Option B is unlikely. Final answer: AA", ["AA", "B"]) == "AA"


def test_schema_rejects_duplicate_options_and_bad_coordinates():
    duplicate = _classification_item()
    duplicate["options"][1]["id"] = "aa"
    with pytest.raises(ValueError, match="option IDs must be unique"):
        parse_item(duplicate)

    point = {
        "item_id": "point-probe",
        "dataset": "synthetic",
        "task_id": "POINT",
        "task_family": "localization",
        "track": "B",
        "prompt": "Return a point.",
        "answer": {"x": 1.5, "y": -0.2},
    }
    with pytest.raises(ValueError, match=r"within \[0, 1\]"):
        parse_item(point)


def test_schema_rejects_inconsistent_gold_class():
    item = _classification_item()
    item["options"][0]["class"] = "first-class"
    item["answer"]["class"] = "different-class"
    with pytest.raises(ValueError, match="does not match gold option class"):
        parse_item(item)


def test_loaders_reject_duplicate_ids():
    item = _classification_item()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory)
        items_path = root / "items.jsonl"
        line = json.dumps(item)
        items_path.write_text(f"{line}\n{line}\n", encoding="utf-8")
        with pytest.raises(ValueError, match="duplicate item_id"):
            load_items(items_path)

        predictions_path = root / "predictions.jsonl"
        prediction = json.dumps({"item_id": "same", "response": "Answer: A"})
        predictions_path.write_text(f"{prediction}\n{prediction}\n", encoding="utf-8")
        with pytest.raises(ValueError, match="duplicate prediction item_id"):
            load_predictions(predictions_path)


def test_coordinate_parser_uses_final_structured_point():
    assert parse_point("Initial [0.1, 0.2]. Final point: [0.7, 0.8]") == (0.7, 0.8)
    assert parse_point("Point: [1.1, 0.8]") is None


def test_track_a_measurement_and_strict_localization_answer_shape():
    measurement = _classification_item()
    measurement["task_family"] = "measurement"
    parsed = parse_item(measurement)
    assert parsed.answer_type == "option_id"

    ambiguous = {
        "item_id": "ambiguous-localization",
        "dataset": "synthetic",
        "task_id": "AMBIGUOUS",
        "task_family": "localization",
        "track": "B",
        "prompt": "Return one location.",
        "answer": {"frame_index": 2, "x": 0.4, "y": 0.5},
    }
    with pytest.raises(ValueError, match="exactly one"):
        parse_item(ambiguous)


def test_track_b_answers_reject_mixed_answer_shapes():
    measurement = {
        "item_id": "mixed-measurement",
        "dataset": "synthetic",
        "task_id": "MIXED",
        "task_family": "measurement",
        "track": "B",
        "prompt": "Return one measurement.",
        "answer": {"option_id": "A", "value": 62.0, "unit": "percent"},
    }
    with pytest.raises(ValueError, match="cannot define \\['option_id'\\]"):
        parse_item(measurement)

    measurement_key = dict(measurement, answer={"value": 62.0, "unit": "percent", "x": 0.5})
    with pytest.raises(ValueError, match="measurement answers cannot define"):
        parse_item(measurement_key)

    localization = {
        "item_id": "mixed-localization",
        "dataset": "synthetic",
        "task_id": "MIXED",
        "task_family": "localization",
        "track": "B",
        "prompt": "Return one location.",
        "answer": {"x": 0.4, "y": 0.5, "value": 62.0, "unit": "percent"},
    }
    with pytest.raises(ValueError, match="localization answers cannot define"):
        parse_item(localization)


def test_frozen_manuscript_scope_constants_and_counting():
    item = parse_item(_classification_item())
    counts = scope_counts([item])
    assert MANUSCRIPT_SCOPE == {
        "items": 8940,
        "task_definitions": 47,
        "scored_targets": 68,
        "classification_targets": 18,
        "localization_targets": 16,
        "measurement_targets": 34,
        "models": 6,
    }
    assert counts["items"] == 1
    assert counts["classification_targets"] == 1
