"""EchoLifeBench evaluation utilities."""

from .api import evaluate
from .analysis import evaluate_with_intervals
from .schema import Item, Option, load_items, load_predictions, parse_item
from .scoring import score_item
from ._version import __version__
from .protocol import MANUSCRIPT_SCOPE

__all__ = [
    "Item",
    "Option",
    "evaluate",
    "evaluate_with_intervals",
    "load_items",
    "load_predictions",
    "parse_item",
    "score_item",
    "__version__",
    "MANUSCRIPT_SCOPE",
]
