# Local demo

The browser demo exercises the real `echolifebench.score_item` implementation
against packaged synthetic records in `demo/data/items.jsonl`. The same records
are mirrored in `examples/items.jsonl` for command-line examples; a regression
test requires the two files to remain identical.

```bash
python -m demo.app
```

Open <http://127.0.0.1:8000>. Use `--port` to select another port.

The demo intentionally contains no clinical images, patient identifiers,
private prompts, or real benchmark reference answers. The ultrasound-like
viewport is CSS-generated and is not medical data.

The score API removes reference-answer fields before returning JSON to the
browser. The server listens on `127.0.0.1` by default; do not bind it to a public
interface when adapting it to non-synthetic material.
