# Reproducibility guide

## Reproducible from this repository

- validation of the public JSONL schema;
- option-ID classification scoring;
- frame, point, and unordered line-endpoint localization scoring;
- quantitative-response parsing and error calculation;
- balanced accuracy, macro-F1, multiclass MCC, PCK, MedAE, validity, and
  relative-error success metrics;
- strict patient/video cluster bootstrap with 10,000-resample manuscript
  defaults, SHA-256-derived model/task/metric child seeds and NumPy PCG64;
- a command-line analysis path that emits point estimates, confidence intervals,
  cluster counts and the derived seed for every scalar task metric;
- local browser demo on synthetic examples with no external web assets;

These checks establish the behavior of the public scorer. They do not recreate
the manuscript tables or figures because this repository does not include the
private evaluator manifest, model responses, or paper-analysis exports.

## Required for manuscript-result reproduction

Exact paper tables and figures additionally require:

1. authorized access to the five source cohorts;
2. the frozen full evaluator manifest and option ordering;
3. the exact model identifiers, access dates, prompts, generation settings,
   image preprocessing, and raw final responses;
4. the model-to-item scoring exports used by the analysis;
5. the frozen analysis environment and figure-generation release.

Until those artifacts are released through an authorized mechanism, describe
this repository as the public scoring implementation and synthetic smoke test,
not as a complete reproduction package for the manuscript results.

Restricted artifacts should not be copied into the public Git history. A safe
release can publish hashes, schemas, synthetic examples, and access
instructions while distributing protected data through an approved controlled
mechanism.

## Recommended release identifiers

For a manuscript submission or revision, record:

- repository commit SHA;
- tagged software version;
- Python version and operating system;
- model access date and exact provider identifier;
- item-manifest SHA-256;
- prediction-file SHA-256;
- bootstrap seed and resample count.

For manuscript-aligned runs, also record the full child-seed context
`(model_id, task_id, metric_name)` and the cluster-unit field used for each
dataset.

Run `python scripts/privacy_check.py` and `python -m pytest -q` before tagging a
release.
