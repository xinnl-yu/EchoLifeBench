"""Smoke tests for the EchoLifeBench scoring utilities."""

import dataclasses
from pathlib import Path

import pytest

from echolifebench import (
    evaluate,
    evaluate_with_intervals,
    load_items,
    load_predictions,
    score_item,
)
from echolifebench.metrics import task_metrics

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "examples" / "items.jsonl"
PREDICTIONS = ROOT / "examples" / "predictions.jsonl"


@pytest.fixture(scope="module")
def items():
    return load_items(ITEMS)


@pytest.fixture(scope="module")
def predictions():
    return load_predictions(PREDICTIONS)


def _by_id(items):
    return {item.item_id: item for item in items}


def test_examples_load(items):
    assert len(items) == 7
    assert {i.task_family for i in items} == {"classification", "localization", "measurement"}


def test_classification_correct_and_invalid(items):
    by_id = _by_id(items)
    correct = score_item(by_id["example-camus-view-001"], "The geometry is two-chamber. Answer: A")
    assert correct["valid"] and correct["correct"]

    invalid = score_item(by_id["example-fetal-diagnostic-001"], "I cannot determine this.")
    assert not invalid["valid"] and not invalid["correct"]

    final_answer_wins = score_item(
        by_id["example-camus-view-001"],
        "Option B is less likely. Final answer: A",
    )
    assert final_answer_wins["correct"]


def test_track_a_measurement_uses_option_id_exact_match(items):
    item = dataclasses.replace(
        _by_id(items)["example-camus-view-001"],
        task_family="measurement",
        task_id="SYNTHETIC-MEASUREMENT-A",
    )
    record = score_item(item, "The displayed interval best matches the first bin. Answer: A")
    metrics = task_metrics([record])
    assert record["score_kind"] == "fixed_choice"
    assert metrics["exact_match_a"] == 1.0


def test_classification_vocabulary_is_stable_when_option_order_changes(items):
    item = _by_id(items)["example-camus-view-001"]
    reordered = dataclasses.replace(item, options=list(reversed(item.options)))
    first = score_item(item, "The chamber geometry supports A2C. Answer: A")
    second = score_item(reordered, "The chamber geometry supports A2C. Answer: A")
    assert first["reference_classes"] == second["reference_classes"] == ["a2c", "a4c"]


def test_frame_tolerance(items):
    by_id = _by_id(items)
    record = score_item(by_id["example-camus-frame-b-001"], "Frame index: 13")
    assert record["valid"] and not record["exact"] and record["within_tolerance"]


def test_measurement_errors(items):
    by_id = _by_id(items)
    record = score_item(
        by_id["example-camus-ef-001"],
        "Systolic excursion appears reduced. Measurement: 58.5%",
    )
    assert record["valid"] and record["abs_error"] == pytest.approx(3.5)
    assert record["rel_error"] == pytest.approx(3.5 / 62.0)


def test_measurement_unit_conversion(items):
    by_id = _by_id(items)
    item = dataclasses.replace(by_id["example-camus-ef-001"], answer={"value": 5.0, "unit": "cm"})
    record = score_item(item, "The linear dimension is approximately five centimetres. Measurement: 50 mm")
    assert record["valid"] and record["prediction"]["value"] == pytest.approx(5.0)


def test_display_pixel_units_match_manuscript_schema(items):
    by_id = _by_id(items)
    perimeter = dataclasses.replace(
        by_id["example-camus-ef-001"],
        answer={"value": 120.0, "unit": "display_px"},
    )
    area = dataclasses.replace(
        by_id["example-camus-ef-001"],
        answer={"value": 2500.0, "unit": "display_px2"},
    )
    perimeter_record = score_item(
        perimeter,
        "The contour perimeter spans the displayed cavity boundary. Measurement: 123 display pixels",
    )
    area_record = score_item(
        area,
        "The enclosed contour covers the ventricular cavity. Measurement: 2400 squared display pixels",
    )
    assert perimeter_record["valid"]
    assert perimeter_record["prediction"]["unit"] == "display_px"
    assert area_record["valid"]
    assert area_record["prediction"]["unit"] == "display_px2"


def test_point_distance(items):
    by_id = _by_id(items)
    record = score_item(by_id["example-camus-point-001"], "Point: [0.52, 0.46]")
    assert record["valid"]
    assert record["distance"] == pytest.approx(0.0141421, abs=1e-6)
    assert record["pck_0.02"] and record["pck_0.05"] and record["pck_0.10"]


def test_line_endpoint_matching(items):
    by_id = _by_id(items)
    record = score_item(
        by_id["example-lvh-line-001"],
        "Endpoints: [0.80, 0.70] to [0.20, 0.30]",
    )
    assert record["valid"]
    assert all(record["pck_0.02"])


def test_measurement_requires_one_number_and_unit(items):
    by_id = _by_id(items)
    no_unit = score_item(by_id["example-camus-ef-001"], "Measurement: 58.5")
    assert not no_unit["valid"]
    two_numbers = score_item(by_id["example-camus-ef-001"], "Between 55% and 60%")
    assert not two_numbers["valid"]
    no_supporting_text = score_item(by_id["example-camus-ef-001"], "Measurement: 58.5%")
    assert not no_supporting_text["valid"]
    structural_words_only = score_item(
        by_id["example-camus-ef-001"], "The measurement is 58.5%"
    )
    assert not structural_words_only["valid"]


def test_out_of_canvas_localization_is_invalid(items):
    by_id = _by_id(items)
    point = score_item(by_id["example-camus-point-001"], "Point: [1.5, -0.2]")
    line = score_item(
        by_id["example-lvh-line-001"],
        "Endpoints: [0.2, 0.3] to [1.2, 0.7]",
    )
    assert not point["valid"]
    assert not line["valid"]


def test_evaluate_report(items, predictions):
    report = evaluate(items, predictions)
    assert report["summary"]["n_items"] == 7
    assert report["summary"]["n_valid"] == 6
    assert report["summary"]["n_task_definitions"] == 6
    assert report["summary"]["n_scoring_groups"] == 7
    assert report["summary"]["by_family"]["classification"]["n"] == 2
    assert report["summary"]["by_family"]["classification"]["n_scoring_groups"] == 2
    classification = report["by_task"]["CAMUS-VIEW-2C [view_label; classification]"]
    assert classification["balanced_accuracy"] is None
    assert classification["n_classes"] == 2
    frame = report["by_task"]["CAMUS-KEYFRAME-LOC [ed_frame; frame]"]
    assert frame["exact_accuracy"] == 0.0 and frame["tolerance_accuracy"] == 1.0


def test_evaluate_with_manuscript_intervals(items):
    first = dataclasses.replace(
        _by_id(items)["example-camus-view-001"],
        item_id="interval-a",
        meta={"cluster": "participant-a"},
    )
    second = dataclasses.replace(
        first,
        item_id="interval-b",
        answer={"option_id": "B", "class": "a4c"},
        meta={"cluster": "participant-b"},
    )
    report = evaluate_with_intervals(
        [first, second],
        {"interval-a": "Evidence supports A2C. Answer: A", "interval-b": "Evidence supports A4C. Answer: B"},
        model_id="synthetic-model",
        n_boot=200,
    )
    group = report["analysis"]["confidence_intervals"][
        "CAMUS-VIEW-2C [view_label; classification]"
    ]
    assert group["balanced_accuracy"]["estimate"] == 1.0
    assert group["balanced_accuracy"]["n_clusters"] == 2
    assert group["mcc"]["ci95_low"] is not None
