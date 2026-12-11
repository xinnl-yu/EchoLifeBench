"""Serve the dependency-free EchoLifeBench browser demo.

The demo uses only synthetic records from ``examples/items.jsonl``. It never
loads clinical images, patient identifiers, or private benchmark answers.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from echolifebench import load_items, score_item

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = Path(__file__).resolve().parent / "static"
EXAMPLE_ITEMS = ROOT / "examples" / "items.jsonl"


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


class DemoHandler(SimpleHTTPRequestHandler):
    """Static-file and JSON API handler for the local demo."""

    items = load_items(EXAMPLE_ITEMS)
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
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            item_id = str(body.get("item_id", ""))
            response = str(body.get("response", ""))
            item = self.items_by_id[item_id]
        except (ValueError, json.JSONDecodeError, KeyError):
            self._send_json(
                {"error": "invalid_request", "message": "Provide a known item_id and response."},
                HTTPStatus.BAD_REQUEST,
            )
            return
        self._send_json(score_item(item, response))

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
