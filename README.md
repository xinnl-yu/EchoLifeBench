# EchoLifeBench

Evaluation code for **EchoLifeBench**, a multitask echocardiography vision–language
benchmark spanning fetal, pediatric and adult studies (8,940 items; 47 tasks;
18 classification, 16 localization and 34 measurement targets).

This repository contains the scoring utilities, the item/response schema, and a
small set of de-identified example items. Raw images and patient identifiers are
not distributed here.

## Install

```bash
pip install -r requirements.txt
pip install -e .
```

Python 3.10+ is required. The scoring code has no dependencies outside the
standard library; `requirements.txt` only pins the optional utilities used by
the example script.

## Quick start

Score a prediction file against the example items:

```bash
python -m echolifebench.score examples/items.jsonl examples/predictions.jsonl
```

Programmatic use:

```python
from echolifebench import load_items, load_predictions, evaluate

items = load_items("examples/items.jsonl")
preds = load_predictions("examples/predictions.jsonl")
report = evaluate(items, preds)
print(report["summary"])
```

## Item schema

See [`docs/item_schema.md`](docs/item_schema.md). In short, every item carries a
prompt, a task family, a track and a structured reference answer:

```json
{
  "item_id": "camus-view-example-001",
  "dataset": "CAMUS",
  "task_id": "CAMUS-VIEW-2C",
  "task_family": "classification",
  "track": "A",
  "input_protocol": "single_frame",
  "prompt": "Which echocardiographic view is shown in the image? ...",
  "options": [{"id": "A", "text": "Apical two-chamber view (A2C)"},
              {"id": "B", "text": "Apical four-chamber view (A4C)"}],
  "answer": {"option_id": "A"}
}
```

Track A items are fixed-choice and always carry `options`. Track B items are
open-response and carry a structured `answer` (`frame_index`, `value`/`unit`, or
normalized `x`/`y`).

## Scoring rules

See [`docs/scoring_rules.md`](docs/scoring_rules.md). Summarised:

| Family | Track | Metric | Rule |
|---|---|---|---|
| classification | A | balanced accuracy, macro-F1, MCC | option ID must match; invalid responses count as failures |
| localization (frame) | A/B | exact and ±1 frame accuracy | `|pred − gold| <= 1` for the tolerance metric |
| localization (point) | B | PCK@0.02, PCK@0.10 | Euclidean distance in normalized canvas ≤ threshold |
| measurement | B | MedAE, median relative error | unit-normalized absolute error |

## Data

The benchmark is built from public datasets (CAMUS, EchoNet-Dynamic,
EchoNet-LVH, EchoNet-Pediatric) and an institutional fetal cohort (Fetal-WCSUH).
Image data are not redistributed in this repository; obtain the public cohorts
from their original sources and the fetal cohort under the corresponding data
agreement.

`examples/items.jsonl` contains synthetic, de-identified items that illustrate
each task family without exposing real patient material.

## Citation

If you use this code, please cite the EchoLifeBench manuscript.

## License

MIT — see [`LICENSE`](LICENSE).
