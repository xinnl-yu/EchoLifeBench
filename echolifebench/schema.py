"""Item and prediction schemas for EchoLifeBench."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TASK_FAMILIES = {"classification", "localization", "measurement"}
TRACKS = {"A", "B"}
UNITS = {"percent", "cm", "display_px", "display_px2"}
OPTION_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


@dataclass
class Option:
    id: str
    text: str
    cls: str | None = None


@dataclass
class Item:
    item_id: str
    dataset: str
    task_id: str
    task_family: str
    track: str
    prompt: str
    answer: dict[str, Any]
    options: list[Option] = field(default_factory=list)
    input_protocol: str = ""
    atomic_target: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def answer_type(self) -> str:
        # Track A is always option-scored, including Track A measurement items.
        if self.track == "A":
            return "option_id"
        if self.task_family == "classification":
            return "option_id"
        if self.task_family == "localization":
            if "frame_index" in self.answer:
                return "frame_index"
            if "points" in self.answer:
                return "line"
            return "point"
        return "value"

    @property
    def unit(self) -> str | None:
        return self.answer.get("unit") if self.task_family == "measurement" else None

    def gold_class(self) -> str | None:
        if self.task_family != "classification":
            return None
        if "class" in self.answer:
            return self.answer["class"]
        return self.answer["option_id"]

    def class_of_option(self, option_id: str | None) -> str | None:
        if option_id is None:
            return None
        for option in self.options:
            if option.id == option_id:
                return option.cls or option.id
        return option_id


def _require(d: dict[str, Any], key: str, where: str) -> Any:
    if key not in d:
        raise ValueError(f"{where}: missing required field {key!r}")
    return d[key]


def _require_text(value: Any, field_name: str, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: {field_name} must be a non-empty string")
    return value


def _finite_number(value: Any, field_name: str, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{where}: {field_name} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{where}: {field_name} must be finite")
    return number


def _normalized_coordinate(value: Any, field_name: str, where: str) -> float:
    number = _finite_number(value, field_name, where)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{where}: {field_name} must be within [0, 1]")
    return number


def parse_item(raw: dict[str, Any]) -> Item:
    """Validate one raw item dict and convert it to an :class:`Item`."""
    if not isinstance(raw, dict):
        raise ValueError("item must be a JSON object")
    where = f"item {raw.get('item_id', '<unknown>')}"
    raw_options = raw.get("options", [])
    if not isinstance(raw_options, list):
        raise ValueError(f"{where}: options must be a list")
    options: list[Option] = []
    for index, option in enumerate(raw_options):
        option_where = f"{where} option {index}"
        if not isinstance(option, dict):
            raise ValueError(f"{option_where}: option must be an object")
        option_id = _require_text(_require(option, "id", option_where), "id", option_where)
        if not OPTION_ID_PATTERN.fullmatch(option_id):
            raise ValueError(
                f"{option_where}: id must contain only letters, digits, underscores, or hyphens"
            )
        option_text = _require_text(
            _require(option, "text", option_where), "text", option_where
        )
        option_class = option.get("class")
        if option_class is not None and not isinstance(option_class, str):
            raise ValueError(f"{option_where}: class must be a string when present")
        options.append(Option(id=option_id, text=option_text, cls=option_class))

    folded_ids = [option.id.casefold() for option in options]
    if len(folded_ids) != len(set(folded_ids)):
        raise ValueError(f"{where}: option IDs must be unique (case-insensitive)")

    answer = _require(raw, "answer", where)
    if not isinstance(answer, dict):
        raise ValueError(f"{where}: answer must be an object")
    meta = raw.get("meta", {})
    if not isinstance(meta, dict):
        raise ValueError(f"{where}: meta must be an object")
    item = Item(
        item_id=_require_text(_require(raw, "item_id", where), "item_id", where),
        dataset=_require_text(_require(raw, "dataset", where), "dataset", where),
        task_id=_require_text(_require(raw, "task_id", where), "task_id", where),
        task_family=_require_text(
            _require(raw, "task_family", where), "task_family", where
        ),
        track=_require_text(_require(raw, "track", where), "track", where),
        prompt=_require_text(_require(raw, "prompt", where), "prompt", where),
        answer=answer,
        options=options,
        input_protocol=raw.get("input_protocol", ""),
        atomic_target=raw.get("atomic_target", ""),
        meta=meta,
    )
    if item.task_family not in TASK_FAMILIES:
        raise ValueError(f"{where}: unknown task_family {item.task_family!r}")
    if item.track not in TRACKS:
        raise ValueError(f"{where}: unknown track {item.track!r}")
    if item.track == "A":
        if not item.options:
            raise ValueError(f"{where}: Track A items must define options")
        if "option_id" not in item.answer:
            raise ValueError(f"{where}: Track A answer needs 'option_id'")
        conflicting = {"frame_index", "points", "x", "y", "value", "unit"} & set(item.answer)
        if conflicting:
            raise ValueError(
                f"{where}: Track A answer cannot mix option_id with {sorted(conflicting)}"
            )
        ids = {o.id for o in item.options}
        if item.answer["option_id"] not in ids:
            raise ValueError(f"{where}: gold option {item.answer['option_id']!r} not in options")
        if "class" in item.answer and not isinstance(item.answer["class"], str):
            raise ValueError(f"{where}: answer class must be a string when present")
        if item.task_family == "classification":
            reference_classes = [option.cls or option.id for option in item.options]
            if len(reference_classes) != len(set(reference_classes)):
                raise ValueError(
                    f"{where}: classification option classes must be unique"
                )
            selected_option = next(o for o in item.options if o.id == item.answer["option_id"])
            expected_class = selected_option.cls or selected_option.id
            if "class" in item.answer and item.answer["class"] != expected_class:
                raise ValueError(
                    f"{where}: answer class {item.answer['class']!r} does not match "
                    f"gold option class {expected_class!r}"
                )
    elif item.task_family == "classification":
        raise ValueError(f"{where}: classification tasks must use Track A fixed choices")
    elif item.task_family == "localization":
        if "option_id" in item.answer:
            raise ValueError(f"{where}: Track B answers cannot define 'option_id'")
        stray = {"value", "unit"} & set(item.answer)
        if stray:
            raise ValueError(
                f"{where}: localization answers cannot define {sorted(stray)}"
            )
        kinds = [
            "points" in item.answer,
            "frame_index" in item.answer,
            "x" in item.answer or "y" in item.answer,
        ]
        if sum(kinds) != 1:
            raise ValueError(
                f"{where}: Track B localization answer must define exactly one of "
                "'frame_index', 'x'/'y', or two 'points'"
            )
        if "points" in item.answer:
            points = item.answer["points"]
            if (
                not isinstance(points, list)
                or len(points) != 2
                or any(
                    not isinstance(point, dict) or not {"x", "y"} <= set(point)
                    for point in points
                )
            ):
                raise ValueError(f"{where}: line localization needs two x/y points")
            for index, point in enumerate(points):
                _normalized_coordinate(point["x"], f"points[{index}].x", where)
                _normalized_coordinate(point["y"], f"points[{index}].y", where)
        elif "frame_index" in item.answer:
            frame_index = item.answer["frame_index"]
            if isinstance(frame_index, bool) or not isinstance(frame_index, int) or frame_index < 0:
                raise ValueError(f"{where}: frame_index must be a non-negative integer")
        elif {"x", "y"} <= set(item.answer):
            _normalized_coordinate(item.answer["x"], "x", where)
            _normalized_coordinate(item.answer["y"], "y", where)
        else:
            raise ValueError(
                f"{where}: point localization answer needs both 'x' and 'y'"
            )
    else:
        stray = {"option_id", "frame_index", "points", "x", "y"} & set(item.answer)
        if stray:
            raise ValueError(
                f"{where}: measurement answers cannot define {sorted(stray)}"
            )
        if "value" not in item.answer or "unit" not in item.answer:
            raise ValueError(f"{where}: measurement answer needs 'value' and 'unit'")
        _finite_number(item.answer["value"], "value", where)
        if item.answer["unit"] not in UNITS:
            raise ValueError(f"{where}: unknown unit {item.answer['unit']!r}")
    return item


def load_items(path: str | Path) -> list[Item]:
    text = Path(path).read_text(encoding="utf-8")
    items = [parse_item(json.loads(line)) for line in text.splitlines() if line.strip()]
    item_counts = Counter(item.item_id for item in items)
    duplicates = sorted(item_id for item_id, count in item_counts.items() if count > 1)
    if duplicates:
        raise ValueError(f"duplicate item_id values: {duplicates[:10]}")
    return items


def load_predictions(path: str | Path) -> dict[str, str]:
    """Read a JSONL file of ``{"item_id": ..., "response": ...}`` records."""
    out: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if not isinstance(rec, dict):
            raise ValueError("prediction record must be a JSON object")
        item_id = _require_text(_require(rec, "item_id", "prediction"), "item_id", "prediction")
        if item_id in out:
            raise ValueError(f"duplicate prediction item_id: {item_id!r}")
        response = rec.get("response", "")
        if response is None:
            response = ""
        if not isinstance(response, str):
            raise ValueError(f"prediction {item_id!r}: response must be a string")
        out[item_id] = response
    return out
