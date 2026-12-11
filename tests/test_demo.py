"""Tests for the synthetic browser demo boundary."""

from demo.app import DemoHandler, _public_item


def test_demo_items_do_not_expose_answers():
    assert DemoHandler.items
    for item in DemoHandler.items:
        public = _public_item(item)
        assert "answer" not in public
        assert public["item_id"].startswith("example-")
