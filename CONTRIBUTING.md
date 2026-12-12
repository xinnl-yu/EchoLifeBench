# Contributing

1. Create a focused branch.
2. Add or update tests for every scoring change.
3. Run `python -m pytest -q`.
4. Run `python scripts/privacy_check.py`.
5. Run `python scripts/privacy_check.py --all-files` before a public release.
6. Build and inspect the wheel with `python scripts/check_wheel.py wheelhouse`.
7. Confirm that no clinical data, credentials, private paths, or restricted
   dataset artifacts are included.

Changes to scoring semantics must update `docs/scoring_rules.md` and include a
minimal synthetic regression test. Do not change a metric only to reproduce a
preferred result; the manuscript, code, and frozen analysis must use the same
prespecified rule.
