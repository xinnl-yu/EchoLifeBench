# Local demo

The browser demo exercises the real `echolifebench.score_item` implementation
against the synthetic records in `examples/items.jsonl`.

```bash
python -m demo.app
```

Open <http://127.0.0.1:8000>. Use `--port` to select another port.

The demo intentionally contains no clinical images, patient identifiers,
private prompts, or real benchmark reference answers. The ultrasound-like
viewport is CSS-generated and is not medical data.
