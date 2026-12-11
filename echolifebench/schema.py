"""Item and prediction schemas for EchoLifeBench."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TASK_FAMILIES = {"classification", "localization", "measurement"}
TRACKS = {"A", "B"}
UNITS = {"percent", "cm", "px", "px2"}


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


def parse_item(raw: dict[str, Any]) -> Item:
    """Validate one raw item dict and convert it to an :class:`Item`."""
    where = f"item {raw.get('item_id', '<unknown>')}"
    options = [
        Option(id=o["id"], text=o["text"], cls=o.get("class"))
        for o in raw.get("options", [])
    ]
    item = Item(
        item_id=_require(raw, "item_id", where),
        dataset=_require(raw, "dataset", where),
        task_id=_require(raw, "task_id", where),
        task_family=_require(raw, "task_family", where),
        track=_require(raw, "track", where),
        prompt=_require(raw, "prompt", where),
        answer=_require(raw, "answer", where),
        options=options,
        input_protocol=raw.get("input_protocol", ""),
        atomic_target=raw.get("atomic_target", ""),
        meta=raw.get("meta", {}),
    )
    if item.task_family not in TASK_FAMILIES:
        raise ValueError(f"{where}: unknown task_family {item.task_family!r}")
    if item.track not in TRACKS:
        raise ValueError(f"{where}: unknown track {item.track!r}")
    if item.track == "A" and not item.options:
        raise ValueError(f"{where}: Track A items must define options")
    if item.task_family == "classification":
        if "option_id" not in item.answer:
            raise ValueError(f"{where}: classification answer needs 'option_id'")
        ids = {o.id for o in item.options}
        if item.answer["option_id"] not in ids:
            raise ValueError(f"{where}: gold option {item.answer['option_id']!r} not in options")
    elif item.task_family == "localization":
        if item.track == "A":
            if "option_id" not in item.answer:
                raise ValueError(f"{where}: Track A localization needs 'option_id'")
            if item.answer["option_id"] not in {o.id for o in item.options}:
                raise ValueError(f"{where}: gold option {item.answer['option_id']!r} not in options")
        elif "points" in item.answer:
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
        elif not ({"frame_index"} <= set(item.answer) or {"x", "y"} <= set(item.answer)):
            raise ValueError(
                f"{where}: localization answer needs 'frame_index', 'x'/'y', or two 'points'"
            )
    else:
        if "value" not in item.answer or "unit" not in item.answer:
            raise ValueError(f"{where}: measurement answer needs 'value' and 'unit'")
        if item.answer["unit"] not in UNITS:
            raise ValueError(f"{where}: unknown unit {item.answer['unit']!r}")
    return item


def load_items(path: str | Path) -> list[Item]:
    text = Path(path).read_text(encoding="utf-8")
    return [parse_item(json.loads(line)) for line in text.splitlines() if line.strip()]


def load_predictions(path: str | Path) -> dict[str, str]:
    """Read a JSONL file of ``{"item_id": ..., "response": ...}`` records."""
    out: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        out[rec["item_id"]] = rec.get("response", "") or ""
    return out
