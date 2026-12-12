# Changelog

## 0.2.0

- corrected macro-F1 false-positive counting;
- fixed classification vocabularies to the prespecified option classes;
- matched degenerate MCC values to the manuscript's `0.0` convention;
- required non-empty supporting text for Track B numerical responses;
- rejected out-of-canvas predicted points and line endpoints;
- rejected Track B answers that mix option, localization and measurement shapes,
  and scored fixed choices from `track` instead of a stray `option_id` key;
- rejected non-object demo score requests and stopped coercing request fields
  into strings;
- rejected raster images and videos unless a human-approved entry in
  `docs/media_allowlist.txt` exists;
- added Track A exact-match scoring for localization and measurement;
- made cluster identifiers mandatory for confidence intervals and added stable
  SHA-256 model/task/metric child seeds with the frozen NumPy PCG64 schedule;
- added a manuscript-style confidence-interval analysis API and command line;
- recorded the frozen 8,940-item, 47-task, 68-target manuscript scope;
- removed unverified placeholder package-author metadata;
- added strict coordinate, identifier, and finite-value validation;
- distinguished task definitions from scoring groups;
- packaged synthetic demo data and removed reference answers from demo responses;
- aligned measurement-demo pass/fail with the 10% relative-error threshold;
- made CLI output-directory creation consistent;
- expanded golden metric, schema, CLI, privacy, and demo tests;
- clarified the boundary between scorer reproducibility and manuscript-result
  reproduction.

## 0.1.0

- initial public scoring toolkit and synthetic browser demo.
