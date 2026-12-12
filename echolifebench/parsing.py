"""Response parsing for EchoLifeBench model outputs.

Models are asked to return a short evidence statement followed by a structured
answer. Parsers prefer the structured part and fall back to the last plausible
token in the response.
"""

from __future__ import annotations

import math
import re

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
    "px": "display_px",
    "pixel": "display_px",
    "pixels": "display_px",
    "display px": "display_px",
    "display pixel": "display_px",
    "display pixels": "display_px",
    "px2": "display_px2",
    "px^2": "display_px2",
    "px²": "display_px2",
    "display px2": "display_px2",
    "display px^2": "display_px2",
    "display px²": "display_px2",
    "squared display pixel": "display_px2",
    "squared display pixels": "display_px2",
    "square display pixel": "display_px2",
    "square display pixels": "display_px2",
}
_NUMBER_UNIT = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*(squared\s+display\s+pixels?|square\s+display\s+pixels?|"
    r"display\s+px(?:\^2|²|2)?|display\s+pixels?|%|percent|percentage|cm|centimetre|"
    r"centimeter|mm|px\^2|px²|px2|pixels?|px)?",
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
_MEASUREMENT_LABEL = re.compile(
    r"\b(?:final\s+)?(?:answer|measurement|value|estimate|result)\b\s*(?:is|:|=)?",
    re.IGNORECASE,
)


def parse_option_id(text: str, valid_ids: list[str]) -> str | None:
    """Return the option ID the response selects, or ``None`` if unparseable."""
    if not text or not valid_ids:
        return None
    by_folded = {option_id.casefold(): option_id for option_id in valid_ids}
    alternatives = "|".join(
        re.escape(option_id) for option_id in sorted(valid_ids, key=len, reverse=True)
    )
    structured_patterns = [
        re.compile(
            rf"(?:final\s+)?(?:answer|option|choice)\s*(?:is|:|=)?\s*\(?({alternatives})\)?(?=\W|$)",
            re.IGNORECASE,
        ),
        re.compile(rf"^\s*\(?({alternatives})\)?\s*$", re.IGNORECASE | re.MULTILINE),
    ]
    structured_hits: list[tuple[int, str]] = []
    for pattern in structured_patterns:
        for match in pattern.finditer(text):
            candidate = by_folded.get(match.group(1).casefold())
            if candidate is not None:
                structured_hits.append((match.start(), candidate))
    if structured_hits:
        return max(structured_hits, key=lambda hit: hit[0])[1]
    token_pattern = re.compile(rf"(?<!\w)({alternatives})(?!\w)", re.IGNORECASE)
    hits = [by_folded[m.group(1).casefold()] for m in token_pattern.finditer(text)]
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


def _has_supporting_text(text: str, match: re.Match[str]) -> bool:
    remainder = text[: match.start()] + " " + text[match.end() :]
    remainder = _MEASUREMENT_LABEL.sub(" ", remainder)
    words = re.findall(r"[^\W\d_]+", remainder, flags=re.UNICODE)
    structural_words = {"a", "an", "the", "is", "are", "was", "were"}
    return any(word.casefold() not in structural_words for word in words)


def parse_measurement(text: str, default_unit: str) -> tuple[float, str] | None:
    """Return one explicitly unit-tagged finite value in normalized units.

    EchoLifeBench measurement responses must contain exactly one numerical
    value, the requested unit, and non-empty supporting text. Responses with
    multiple numbers, an omitted unit, or only a bare structured value are
    invalid rather than silently guessed.
    """
    if not text:
        return None
    candidates = [m for m in _NUMBER_UNIT.finditer(text) if m.group(1)]
    if len(candidates) != 1:
        return None
    match = candidates[0]
    value = float(match.group(1))
    if not math.isfinite(value) or match.group(2) is None or not _has_supporting_text(text, match):
        return None
    unit = _normalize_unit(match.group(2))
    if unit is None:
        return None
    if unit == "mm":
        value, unit = value / 10.0, "cm"
    if unit not in {"percent", "cm", "display_px", "display_px2"}:
        unit = default_unit
    return value, unit


def parse_point(text: str) -> tuple[float, float] | None:
    if not text:
        return None
    matches = [
        (match.start(), match)
        for pattern in (_POINT, _XY)
        for match in pattern.finditer(text)
    ]
    if not matches:
        return None
    match = max(matches, key=lambda candidate: candidate[0])[1]
    point = float(match.group(1)), float(match.group(2))
    return point if all(0.0 <= value <= 1.0 for value in point) else None


def parse_line(text: str) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Parse two unordered normalized endpoints from a response."""
    if not text:
        return None
    matches = list(_LINE.finditer(text))
    if not matches:
        return None
    match = matches[-1]
    line = (
        (float(match.group(1)), float(match.group(2))),
        (float(match.group(3)), float(match.group(4))),
    )
    return line if all(0.0 <= value <= 1.0 for point in line for value in point) else None
