# Reproducibility guide

## Publicly reproducible now

- validation of the public JSONL schema;
- option-ID classification scoring;
- frame, point, and unordered line-endpoint localization scoring;
- quantitative-response parsing and error calculation;
- balanced accuracy, macro-F1, multiclass MCC, PCK, MedAE, validity, and
  relative-error success metrics;
- cluster-bootstrap utility with configurable seed and resample count;
- dependency-free browser demo on synthetic examples.

## Required for exact manuscript reproduction

Exact paper tables and figures additionally require:

1. authorized access to the five source cohorts;
2. the frozen 8,940-item evaluator manifest and option ordering;
3. the exact model identifiers, access dates, prompts, generation settings,
   image preprocessing, and raw final responses;
4. the model-to-item scoring exports used by the analysis;
5. the frozen analysis environment and figure-generation release.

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

Run `python scripts/privacy_check.py` and `python -m pytest -q` before tagging a
release.
