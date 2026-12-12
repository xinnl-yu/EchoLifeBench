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
| Localization, Track B (line) | two endpoint pairs | `[0.2, 0.3] to [0.8, 0.7]` |
| Measurement, Track B | value + unit | `58.5%`, `4.2 cm`, `1234 display pixels` |

If nothing parseable is found, the item is recorded as `valid: false`.
Predicted point and line coordinates must lie in the normalized full-canvas
interval `[0, 1]`.

## Metrics

**Classification.** Balanced accuracy, macro-F1 and the multiclass Matthews
correlation coefficient (Gorodkin's K-category correlation) are computed over
the prespecified reference classes represented by the task's option schema.
The vocabulary is never inferred from a bootstrap draw. Predictions that fall outside the label set
(including invalid responses) enter the confusion matrix as an extra
predicted-only column, so they lower every metric instead of being discarded.

- balanced accuracy: unweighted mean of per-class recall
- macro-F1: unweighted mean of per-class F1
- MCC: `(n·tr(N) − Σ R_k C_k) / sqrt((n² − Σ R_k²)(n² − Σ C_k²))`

When the MCC denominator is zero, MCC is reported as `0.0`, matching the
manuscript tables and the convention used by the frozen analysis. A bootstrap
draw missing an entire reference class has undefined balanced accuracy and is
excluded from that metric's percentile calculation.

**Track A exact match.** Fixed-choice localization and measurement items are
scored by option ID and reported as `exact_match_a`. Invalid or refused
responses remain in the denominator as failures.

**Frame localization.** Exact-frame accuracy requires the correct index.
Tolerance accuracy counts predictions within ±1 frame, the benchmark's primary
readout for temporal localization.

**Point localization.** PCK@0.02, PCK@0.05 and PCK@0.10 use the Euclidean distance between
the predicted and reference points in the normalized image canvas; a hit
requires `distance <= threshold`.

**Line localization.** The two predicted endpoints are unordered. They are
matched to the reference endpoints by minimum total Euclidean distance, then
scored separately at PCK@0.02, PCK@0.05 and PCK@0.10. An invalid line response
contributes two failed endpoints.

**Measurement.** A valid Track B response contains exactly one finite value,
the required unit and non-empty supporting text. A bare response such as
`Measurement: 58.5%` is invalid. Absolute error is computed in the reference unit after
unit normalization; relative error is `|pred − ref| / |ref|`. Results include
median absolute error (MedAE) among valid responses, valid-numeric rate, and
relative-error success at 5% and 10%. Invalid responses fail the success-rate
metrics. For a zero reference value, only an exact prediction succeeds.

## Counting tasks

A **task definition** is one unique `task_id`. A **scoring group** is one
separately aggregated result. A localization task that contains both
fixed-choice and open-response items therefore has one task definition but two
scoring groups. Reports expose these as `n_task_definitions` and
`n_scoring_groups`; they must not be interpreted as the same quantity.

Family summaries sum count fields such as `n` and macro-average scalar metric
values across scoring groups. They do not pool incompatible class spaces.

## Confidence intervals

`echolifebench.metrics.cluster_bootstrap` resamples independent units with
replacement and returns linear 2.5th and 97.5th percentiles. The manuscript
uses 10,000 resamples and master seed 0. Model-, task- and metric-specific child
seeds are derived from the first 16 hexadecimal characters of the SHA-256
digest and passed to NumPy's PCG64 generator. The required cluster is the participant for CAMUS,
EchoNet-Pediatric and Fetal-WCSUH, and the source video for EchoNet-Dynamic and
EchoNet-LVH. Missing clusters raise an error; they never silently become
item-level resampling.
