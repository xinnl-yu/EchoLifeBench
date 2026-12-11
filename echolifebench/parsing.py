"""Response parsing for EchoLifeBench model outputs.

Models are asked to return a short evidence statement followed by a structured
answer. Parsers prefer the structured part and fall back to the last plausible
token in the response.
"""

from __future__ import annotations

import math
import re

_LETTER = re.compile(r"\b([A-Z])\b")
_OPTION_PATTERNS = [
    re.compile(r"(?:answer|option|choice)\s*(?:is|:|=)?\s*\(?([A-Z])\)?\b", re.IGNORECASE),
    re.compile(r"^\s*\(?([A-Z])\)?\s*$", re.MULTILINE),
]
_FRAME_PATTERNS = [
    re.compile(r"(?:frame\s*(?:index)?|index)\s*(?:is|:|=)?\s*(\d+)", re.IGNORECASE),
    re.compile(r"(\d+)\s*(?:st|nd|rd|th)?\s*frame", re.IGNORECASE),
]
_UNIT_ALIASES = {
    "%": "percent",
    "percent": "percent",
    "percentage": "percent",
    "cm": "cm",
    "centimetre": "cm",
    "centimeter": "cm",
    "mm": "mm",
    "px": "px",
    "pixel": "px",
    "pixels": "px",
    "px2": "px2",
    "px^2": "px2",
    "px²": "px2",
}
_NUMBER_UNIT = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*(%|percent|percentage|cm|centimetre|centimeter|mm|px\^2|px²|px2|pixels?|px)?",
    re.IGNORECASE,
)
_POINT = re.compile(r"[\[(]\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*[\])]")
_XY = re.compile(
    r"x\s*(?:is|:|=)?\s*(-?\d+(?:\.\d+)?)\s*[,;]?\s*y\s*(?:is|:|=)?\s*(-?\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
_LINE = re.compile(
    r"[\[(]\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*[\])]"
    r"\s*(?:,|;|to|and|->|\u2192)\s*"
    r"[\[(]\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*[\])]",
    re.IGNORECASE,
)


def parse_option_id(text: str, valid_ids: list[str]) -> str | None:
    """Return the option ID the response selects, or ``None`` if unparseable."""
    if not text:
        return None
    valid = set(valid_ids)
    structured_hits: list[tuple[int, str]] = []
    for pattern in _OPTION_PATTERNS:
        for match in pattern.finditer(text):
            candidate = match.group(1).upper()
            if candidate in valid:
                structured_hits.append((match.start(), candidate))
    if structured_hits:
        return max(structured_hits, key=lambda hit: hit[0])[1]
    # last resort: the last standalone capital letter that is a valid option
    hits = [m.group(1).upper() for m in _LETTER.finditer(text) if m.group(1).upper() in valid]
    return hits[-1] if hits else None


def parse_frame_index(text: str) -> int | None:
    if not text:
        return None
    for pattern in _FRAME_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            return int(matches[-1])
    numbers = re.findall(r"\b(\d+)\b", text)
    return int(numbers[-1]) if numbers else None


def _normalize_unit(unit: str | None) -> str | None:
    if unit is None:
        return None
    return _UNIT_ALIASES.get(unit.strip().lower())


def parse_measurement(text: str, default_unit: str) -> tuple[float, str] | None:
    """Return one explicitly unit-tagged finite value in normalized units.

    EchoLifeBench measurement responses must contain exactly one numerical
    value and the requested unit. Responses with multiple numbers or an
    omitted unit are invalid rather than silently guessed.
    """
    if not text:
        return None
    candidates = [m for m in _NUMBER_UNIT.finditer(text) if m.group(1)]
    if len(candidates) != 1:
        return None
    match = candidates[0]
    value = float(match.group(1))
    if not math.isfinite(value) or match.group(2) is None:
        return None
    unit = _normalize_unit(match.group(2))
    if unit is None:
        return None
    if unit == "mm":
        value, unit = value / 10.0, "cm"
    if unit not in {"percent", "cm", "px", "px2"}:
        unit = default_unit
    return value, unit


def parse_point(text: str) -> tuple[float, float] | None:
    if not text:
        return None
    match = _POINT.search(text) or _XY.search(text)
    if not match:
        return None
    return float(match.group(1)), float(match.group(2))


def parse_line(text: str) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Parse two unordered normalized endpoints from a response."""
    if not text:
        return None
    match = _LINE.search(text)
    if not match:
        return None
    return (
        (float(match.group(1)), float(match.group(2))),
        (float(match.group(3)), float(match.group(4))),
    )
