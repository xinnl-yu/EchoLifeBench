# EchoLifeBench scoring toolkit

This repository contains the maintained scoring implementation and a local
synthetic-data demo for the EchoLifeBench echocardiography benchmark.

The manuscript benchmark contains **8,940 items**, **47 task definitions** and
**68 scored targets**: 18 classification, 16 localization and 34 quantitative
measurement targets across fetal, pediatric and adult populations. These
frozen scope constants are also recorded in `echolifebench/protocol.py`.

It is intentionally narrower than the complete manuscript artifact. The public
tree does not include clinical images, patient identifiers, private evaluator
items, raw model responses, provider credentials, or paper-result exports.
Consequently, it can reproduce the public scoring behavior and smoke tests, but
not the manuscript tables and figures by itself.

## Repository contents

| Path | Contents |
|---|---|
| `echolifebench/` | Schema validation, response parsing, item scoring, metrics, and API |
| `demo/` | Installable local browser demo with packaged synthetic records |
| `examples/` | Synthetic command-line items and predictions |
| `scripts/` | Validation, multi-model evaluation, wheel, and privacy checks |
| `tests/` | Golden metric, schema, CLI, demo, and release-safety tests |
| `docs/` | Scoring contract, data boundary, layout, and reproducibility scope |

See `docs/repository_layout.md` for the execution path and ownership of each
module.

## Install

Python 3.10 or newer and NumPy 1.24 or newer are required.

```bash
python -m pip install -e .
```

For development:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

## Score one prediction file

All paths below are relative to the repository root.

```bash
python -m echolifebench.score \
  examples/items.jsonl \
  examples/predictions.jsonl \
  --out reports/example-report.json
```

The CLI creates the output directory when necessary. After installation, the
equivalent command is:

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

The summary distinguishes:

- `n_task_definitions`: unique `task_id` values;
- `n_scoring_groups`: separately aggregated task/type combinations.

## Evaluate multiple models

```bash
python scripts/evaluate_models.py \
  examples/items.jsonl \
  model_a=examples/predictions.jsonl \
  --out reports/model-summary.json
```

## Compute manuscript-style confidence intervals

The evaluator manifest must provide `meta.cluster` for every item. Use the
participant identifier for CAMUS, EchoNet-Pediatric and Fetal-WCSUH, and the
source-video identifier for EchoNet-Dynamic and EchoNet-LVH.

```bash
python scripts/evaluate_with_intervals.py \
  path/to/normalized-private-items.jsonl \
  path/to/model-predictions.jsonl \
  --model-id model-name \
  --out reports/model-with-ci.json
```

The default is the manuscript protocol: 10,000 resamples, master seed 0,
SHA-256-derived model/task/metric child seeds and NumPy's PCG64 generator.

`normalized-private-items.jsonl` means a private evaluator export converted to
the public item schema in `docs/item_schema.md`; the internal acquisition
manifest is not accepted directly. This explicit adapter boundary prevents
provider fields and private paths from leaking into the public scorer.

## Run the demo

```bash
python -m demo.app
```

Open <http://127.0.0.1:8000>. The installed `echolifebench-demo` command is
equivalent. The demo uses packaged synthetic JSONL records and a CSS-generated
ultrasound-like field; it does not load clinical images. Its score API removes
reference-answer fields before returning results to the browser.

## Scoring contract

Track A fixed-choice tasks are scored by **option ID**. Semantic classes are
looked up only after the selected option has been parsed, for aggregate class
metrics.

| Family | Readouts | Invalid-response handling |
|---|---|---|
| Classification | balanced accuracy, macro-F1, multiclass MCC | retained as failures in the prespecified reference classes |
| Track A localization/measurement | exact-match accuracy | retained as failures |
| Frame localization | exact and within one frame | retained as failures |
| Point/line localization | PCK@0.02, PCK@0.05, PCK@0.10 | retained as failed points/endpoints |
| Measurement | validity, MedAE, relative-error success at 5% and 10% | invalid responses fail success rates |

Line endpoints are unordered and matched by minimum total Euclidean distance.
Measurement responses must contain exactly one finite value, the required unit
and non-empty supporting text. Point and line coordinates outside the normalized
full-canvas interval `[0, 1]` are invalid.

Confidence intervals use 10,000 nonparametric percentile bootstrap resamples.
The master seed is 0; stable model-, task- and metric-specific child seeds are
derived from the first 16 hexadecimal characters of a SHA-256 digest and used
with NumPy's PCG64 generator. Every bootstrap record must carry the required
participant or source-video cluster identifier.

The complete item contract is in `docs/item_schema.md`; metric definitions are
in `docs/scoring_rules.md`.

## Data and reproducibility boundary

The files in `examples/` and `demo/data/` are invented software fixtures. They
are not sampled from a patient, source dataset, model response, or private
benchmark answer.

Source datasets must be obtained from their providers under their own terms.
The institutional cohort is not redistributed here. See `docs/data_access.md`.

Exact manuscript-result reproduction additionally requires the frozen private
manifest, model configurations and responses, analysis outputs, and
figure-generation release. See `docs/reproducibility.md`. Do not describe this
repository alone as a complete reproduction package for manuscript results.

## Release checks

Before publishing a commit or tag, follow `docs/release_checklist.md`. The
minimum checks are:

```bash
python -m pytest -q
python scripts/validate_items.py examples/items.jsonl
python scripts/privacy_check.py
python scripts/privacy_check.py --all-files
node --check demo/static/app.js
```

The default privacy scan covers tracked and unignored files. `--all-files`
also scans ignored local material. Neither mode replaces manual review or Git
history remediation after a credential or clinical-data exposure.

## Citation and versioning

Software changes are recorded in `CHANGELOG.md`. Add verified manuscript
authors, title, DOI or preprint identifier to a `CITATION.cff` file only when
the publication metadata are final. This repository intentionally does not
invent placeholder citation metadata.

## License

Code is released under the MIT License in `LICENSE`. Dataset licenses and
access conditions are separate and are not changed by this repository.
