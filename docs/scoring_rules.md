# Scoring rules

EchoLifeBench scores every item independently and treats invalid or refused
responses as failures rather than dropping them.

## Response parsing

| Family / track | Parsed value | Accepted patterns |
|---|---|---|
| Classification, Track A | option ID | `Answer: B`, `Option B`, `Choice B`, a final standalone letter |
| Localization, Track A | option ID | same as above |
| Localization, Track B (frame) | integer | `Frame index: 12`, `index 12`, `12th frame` |
| Localization, Track B (point) | `(x, y)` | `[0.51, 0.47]`, `x=0.51, y=0.47` |
| Measurement, Track B | value + unit | `58.5%`, `4.2 cm`, `1 234 px` |

If nothing parseable is found, the item is recorded as `valid: false`.

## Metrics

**Classification.** Balanced accuracy, macro-F1 and the multiclass Matthews
correlation coefficient (Gorodkin's K-category correlation) are computed over
the reference classes of the task. Predictions that fall outside the label set
(including invalid responses) enter the confusion matrix as an extra
predicted-only column, so they lower every metric instead of being discarded.

- balanced accuracy: unweighted mean of per-class recall
- macro-F1: unweighted mean of per-class F1
- MCC: `(n·tr(N) − Σ R_k C_k) / sqrt((n² − Σ R_k²)(n² − Σ C_k²))`

**Frame localization.** Exact-frame accuracy requires the correct index.
Tolerance accuracy counts predictions within ±1 frame, the benchmark's primary
readout for temporal localization.

**Point localization.** PCK@0.02 and PCK@0.10 use the Euclidean distance between
the predicted and reference points in the normalized image canvas; a hit
requires `distance <= threshold`.

**Measurement.** Absolute error is computed in the reference unit after unit
normalization; relative error is `|pred − ref| / |ref|`. Results are reported as
median absolute error (MedAE) and median relative error, grouped by unit, so
percentages and centimetres are never pooled.

## Confidence intervals

`echolifebench.metrics.cluster_bootstrap` resamples independent units
(patients or videos supplied as `meta.cluster`) with replacement and returns
percentile intervals. The manuscript reports 10,000 resamples with seed 0.
