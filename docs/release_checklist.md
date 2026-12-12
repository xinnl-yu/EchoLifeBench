# Public release checklist

Run these checks from the repository root:

```bash
python -m pytest -q
python scripts/validate_items.py examples/items.jsonl
# Run the next check only with its schema-normalized private export:
python scripts/validate_manuscript_scope.py path/to/normalized-private-items.jsonl
python scripts/privacy_check.py
python scripts/privacy_check.py --all-files
python -m pip wheel . --no-deps -w wheelhouse
python scripts/check_wheel.py wheelhouse
node --check demo/static/app.js
```

Before publishing, also confirm manually:

- the manuscript and code use the same scoring commit;
- task-definition, scoring-group, and target counts are not conflated;
- every reported number traces to a frozen output file;
- no private item, response, image, identifier, credential, or machine-specific
  path is present in the staged diff or Git history;
- every media file is listed in `docs/media_allowlist.txt` after a human check
  that it carries no patient pixels or identifiers; the privacy scan rejects all
  raster images and videos that are not on that list;
- citation metadata contains verified authors and publication identifiers;
- the target venue and institution's AI-disclosure requirements are satisfied.
