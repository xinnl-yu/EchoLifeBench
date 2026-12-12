"""Tests for the synthetic browser demo boundary."""

from importlib.resources import files
from pathlib import Path

import pytest

from demo.app import DemoHandler, InvalidRequest, _public_item, _public_score_record, _score_request
from echolifebench import score_item


def test_demo_items_do_not_expose_answers():
    assert DemoHandler.items
    for item in DemoHandler.items:
        public = _public_item(item)
        assert "answer" not in public
        assert public["item_id"].startswith("example-")


def test_demo_package_data_matches_public_examples():
    packaged = files("demo").joinpath("data/items.jsonl").read_text(encoding="utf-8")
    public = (Path(__file__).resolve().parents[1] / "examples" / "items.jsonl").read_text(
        encoding="utf-8"
    )
    assert packaged.strip() == public.strip()


def test_demo_score_hides_reference_and_uses_metric_threshold():
    measurement = next(item for item in DemoHandler.items if item.task_family == "measurement")
    public = _public_score_record(
        score_item(measurement, "The ventricular contraction appears severely reduced. Measurement: 1%")
    )
    assert public["valid"] is True
    assert public["relative_success_10pct"] is False
    assert public["passed"] is False
    assert "reference" not in public
    assert "reference_class" not in public


@pytest.mark.parametrize(
    "body",
    [
        [],
        [{"item_id": "example-camus-view-001"}],
        42,
        "example-camus-view-001",
        None,
        True,
    ],
)
def test_demo_rejects_non_object_bodies(body):
    with pytest.raises(InvalidRequest, match="JSON object"):
        _score_request(body, DemoHandler.items_by_id)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"response": "Answer: A"},
        {"item_id": 3, "response": "Answer: A"},
        {"item_id": None, "response": "Answer: A"},
        {"item_id": "example-camus-view-001", "response": 7},
        {"item_id": "example-camus-view-001", "response": ["A"]},
        {"item_id": "example-camus-view-001", "response": None},
        {"item_id": "missing-item", "response": "Answer: A"},
    ],
)
def test_demo_rejects_malformed_fields(body):
    with pytest.raises(InvalidRequest):
        _score_request(body, DemoHandler.items_by_id)


def test_demo_accepts_object_with_string_fields():
    record = _score_request(
        {"item_id": "example-camus-view-001", "response": "Answer: A"},
        DemoHandler.items_by_id,
    )
    assert record["item_id"] == "example-camus-view-001"
    assert record["valid"] is True
    assert record["passed"] is True
    assert "reference" not in record
