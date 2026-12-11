# EchoLifeBench

Evaluation code and a local demo for **EchoLifeBench**, a multitask
echocardiography vision-language benchmark spanning fetal, pediatric, and adult
populations.

The benchmark contains 8,940 visual-question-answering items across 47 task
definitions and 68 scored targets. It evaluates fixed-choice classification,
frame/point/line localization, and quantitative measurement.

> **Data boundary:** this public repository contains code and synthetic examples
> only. It does not contain clinical images, DICOM files, patient identifiers,
> private benchmark items, credentials, or raw private-cohort responses.

## What is included

| Path | Contents |
|---|---|
| `echolifebench/` | Schemas, response parsing, item scoring, metrics, and CLI |
| `demo/` | Dependency-free local browser demo using synthetic examples |
| `examples/` | Seven synthetic JSONL items and example predictions |
| `scripts/` | Item validation, multi-model evaluation, and privacy checks |
| `tests/` | Unit tests for scoring, demo boundaries, and release safety |
| `docs/` | Item schema, scoring rules, data access, and reproducibility notes |

Historical server snapshots and one-off experimental scripts are intentionally
not part of the public release. The repository exposes the maintained scoring
path used for reproducible evaluation instead of hundreds of environment-bound
intermediate scripts.

## Install

Python 3.10 or newer is required.

```bash
python -m pip install -e .
```

For development and tests:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

## Score predictions

```bash
python -m echolifebench.score \
  examples/items.jsonl \
  examples/predictions.jsonl \
  --out reports/example-report.json
```

The installed command is equivalent:

```bash
echolifebench-score examples/items.jsonl examples/predictions.jsonl
```

Programmatic use:

```python
from echolifebench import evaluate, load_items, load_predictions

items = load_items("examples/items.jsonl")
predictions = load_predictions("examples/predictions.jsonl")
report = evaluate(items, predictions)
print(report["summary"])
```

## Run the demo

```bash
python -m demo.app
```

Open <http://127.0.0.1:8000>. The interface sends responses to the same
`score_item` function used by the Python API. Its ultrasound-like viewport is
CSS-generated and contains no medical data.

## Public item format

Every item is one JSON object. Track A classification is scored by **option
ID**, not by comparing free-text semantic labels:

```json
{
  "item_id": "example-camus-view-001",
  "dataset": "CAMUS",
  "task_id": "CAMUS-VIEW-2C",
  "task_family": "classification",
  "track": "A",
  "prompt": "Which echocardiographic view is shown?",
  "options": [
    {"id": "A", "text": "Apical two-chamber view", "class": "a2c"},
    {"id": "B", "text": "Apical four-chamber view", "class": "a4c"}
  ],
  "answer": {"option_id": "A", "class": "a2c"}
}
```

See [the item schema](docs/item_schema.md) and
[the scoring rules](docs/scoring_rules.md) for all response types.

## Core scoring rules

| Family | Primary readout | Invalid-response handling |
|---|---|---|
| Classification | balanced accuracy, macro-F1, MCC | retained as failures; MCC uses a predicted-only `INVALID` category |
| Frame localization | exact and within ±1 frame | retained as failures |
| Point/line localization | PCK@0.02, PCK@0.05, PCK@0.10 | invalid point fails once; invalid line fails both endpoints |
| Measurement | MedAE among valid responses, validity rate, relative-error success | invalid responses fail 5%/10% success rates |

For line localization, unordered endpoints are matched by minimum total
Euclidean distance before each endpoint is scored.

## Data and privacy

Public source datasets must be obtained from their original providers under
their own terms. The institutional fetal cohort is not redistributed here.
See [data access](docs/data_access.md) for the release boundary.

Before every push, run:

```bash
python scripts/privacy_check.py
```

The check rejects common clinical-image extensions, credential files, private
keys, token patterns, and files larger than 20 MiB. It supplements rather than
replaces manual review.

## Reproducibility

The repository pins the public scoring contract and provides synthetic smoke
tests. Exact manuscript reproduction additionally requires the frozen private
item manifest, source-dataset access, model responses, and analysis release.
See [reproducibility](docs/reproducibility.md) for the expected artifact set.

## Citation

If you use this code, cite the EchoLifeBench manuscript. A final BibTeX entry
will be added after publication metadata are available.

## License

Code is released under the [MIT License](LICENSE). Dataset licenses and access
conditions are separate and are not changed by this repository.
