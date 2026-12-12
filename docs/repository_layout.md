# Repository layout

All paths in the project are relative to the repository root.

| Path | Responsibility |
|---|---|
| `echolifebench/schema.py` | Validate item and prediction JSONL records |
| `echolifebench/parsing.py` | Parse structured answers from model text |
| `echolifebench/scoring.py` | Produce one score record per item |
| `echolifebench/metrics.py` | Aggregate task metrics and cluster bootstrap intervals |
| `echolifebench/protocol.py` | Frozen manuscript scope, thresholds, cluster units, and bootstrap defaults |
| `echolifebench/api.py` | Coordinate item scoring and report construction |
| `echolifebench/analysis.py` | Add model/task/metric cluster-bootstrap confidence intervals |
| `echolifebench/score.py` | Single-model command-line interface |
| `demo/` | Packaged local browser demo using synthetic data only |
| `examples/` | Command-line example items and predictions |
| `scripts/` | Item/scope validation, multi-model evaluation, wheel, and privacy checks |
| `tests/` | Regression tests for schemas, metrics, CLI, demo, and release safety |
| `docs/` | Public contracts, data boundary, and reproducibility scope |

The maintained execution path is:

```text
items + predictions
  -> schema validation
  -> response parsing
  -> per-item scoring
  -> task metrics
  -> report / CLI / demo
```

Historical server snapshots, provider credentials, private manifests, clinical
data, raw model responses, and one-off analysis scripts are outside this public
tree. Paper-analysis scripts should be added only when their inputs and output
provenance can be documented without exposing restricted material.
