"""Serve the local EchoLifeBench browser demo.

The demo uses only synthetic records from ``examples/items.jsonl``. It never
loads clinical images, patient identifiers, or private benchmark answers.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from echolifebench import parse_item, score_item

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEMO_ITEMS = files("demo").joinpath("data/items.jsonl")
MAX_REQUEST_BYTES = 64 * 1024


def _load_demo_items() -> list[Any]:
    text = DEMO_ITEMS.read_text(encoding="utf-8")
    return [parse_item(json.loads(line)) for line in text.splitlines() if line.strip()]


def _public_item(item: Any) -> dict[str, Any]:
    """Return a browser-safe item without its reference answer."""
    return {
        "item_id": item.item_id,
        "dataset": item.dataset,
        "task_id": item.task_id,
        "task_family": item.task_family,
        "track": item.track,
        "input_protocol": item.input_protocol,
        "atomic_target": item.atomic_target,
        "prompt": item.prompt,
        "options": [asdict(option) for option in item.options],
    }


def _primary_pass(record: dict[str, Any]) -> bool:
    """Return the demo's primary pass/fail interpretation for one score record."""
    if not record.get("valid"):
        return False
    for key in ("correct", "within_tolerance", "pck_0.05", "relative_success_10pct"):
        if key not in record:
            continue
        value = record[key]
        return all(value) if isinstance(value, list) else bool(value)
    return False


def _public_score_record(record: dict[str, Any]) -> dict[str, Any]:
    """Remove reference answers and attach an explicit demo pass/fail field."""
    public = {
        key: value
        for key, value in record.items()
        if key not in {"reference", "reference_class"}
    }
    public["passed"] = _primary_pass(record)
    return public


class InvalidRequest(Exception):
    """Raised when the score request body is not a well-formed object."""


def _score_request(body: Any, items_by_id: dict[str, Any]) -> dict[str, Any]:
    """Validate a decoded score request and return the public score record.

    The API accepts exactly one JSON object with a string ``item_id`` and an
    optional string ``response``. Arrays, numbers, ``null`` and non-string
    fields are rejected instead of being coerced with ``str()``.
    """
    if not isinstance(body, dict):
        raise InvalidRequest("request body must be a JSON object")
    item_id = body.get("item_id")
    if not isinstance(item_id, str) or not item_id:
        raise InvalidRequest("item_id must be a non-empty string")
    response = body.get("response", "")
    if not isinstance(response, str):
        raise InvalidRequest("response must be a string")
    item = items_by_id.get(item_id)
    if item is None:
        raise InvalidRequest("unknown item_id")
    return _public_score_record(score_item(item, response))


class DemoHandler(SimpleHTTPRequestHandler):
    """Static-file and JSON API handler for the local demo."""

    items = _load_demo_items()
    items_by_id = {item.item_id: item for item in items}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:",
        )
        super().end_headers()

    def _send_json(self, value: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        payload = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        path = urlparse(self.path).path
        if path == "/api/items":
            self._send_json([_public_item(item) for item in self.items])
            return
        if path == "/healthz":
            self._send_json({"status": "ok", "items": len(self.items)})
            return
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        if urlparse(self.path).path != "/api/score":
            self._send_json({"error": "not_found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > MAX_REQUEST_BYTES:
                self._send_json(
                    {"error": "request_too_large", "message": "Request body exceeds 64 KiB."},
                    HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                )
                return
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            payload = _score_request(body, self.items_by_id)
        except (ValueError, InvalidRequest):
            self._send_json(
                {
                    "error": "invalid_request",
                    "message": "Send a JSON object with a known item_id and a string response.",
                },
                HTTPStatus.BAD_REQUEST,
            )
            return
        self._send_json(payload)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[demo] {self.address_string()} - {format % args}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the local EchoLifeBench demo.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    print(f"EchoLifeBench demo: http://{args.host}:{args.port}")
    print("Synthetic examples only. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
