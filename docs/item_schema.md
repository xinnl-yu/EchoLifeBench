# Item schema

Every line of an item file is one JSON object. The loader in
`echolifebench.schema.parse_item` validates the required fields.

| Field | Type | Required | Description |
|---|---|---|---|
| `item_id` | string | yes | Non-empty identifier, unique within the item file; used to join predictions |
| `dataset` | string | yes | Source dataset (`CAMUS`, `EchoNet-Dynamic`, `EchoNet-LVH`, `EchoNet-Pediatric`, `Fetal-WCSUH`) |
| `task_id` | string | yes | Task identifier used for grouping, e.g. `CAMUS-VIEW-2C` |
| `task_family` | string | yes | `classification`, `localization` or `measurement` |
| `track` | string | yes | `A` (fixed-choice) or `B` (open response) |
| `prompt` | string | yes | Prompt shown to the model, verbatim |
| `options` | list | Track A | `{"id", "text", "class"}`; IDs use letters, digits, `_` or `-` and are unique ignoring case |
| `answer` | object | yes | Reference answer, see below |
| `input_protocol` | string | no | Image protocol, e.g. `single_frame`, `temporal_montage` |
| `atomic_target` | string | no | Measured quantity or structure |
| `meta` | object | no | Free-form metadata; `meta.cluster` enables cluster bootstrap |

## Reference answers

```json
{"option_id": "A", "class": "a2c"}          // Track A classification
{"option_id": "C", "class": "12"}           // Track A localization (frame index options)
{"option_id": "B"}                            // Track A quantitative estimate
{"frame_index": 12}                          // Track B frame localization
{"x": 0.51, "y": 0.47}                       // Track B point localization (normalized canvas)
{"points": [{"x": 0.2, "y": 0.3},           // Track B unordered line endpoints
            {"x": 0.8, "y": 0.7}]}
{"value": 62.0, "unit": "percent"}           // Track B measurement
```

Canonical units are restricted to `percent`, `cm`, `display_px` and
`display_px2`. Text aliases such as `px`, `pixels`, `display pixels`, `px^2`
and `squared display pixels` normalize to the corresponding display-pixel key.
Millimetres are converted to centimetres during parsing.

Point and line coordinates are finite full-canvas coordinates in the closed
interval `[0, 1]`. Frame indices are non-negative integers. Reference
measurement values must be finite.

## Predictions

A prediction file is JSONL with one record per item:

```json
{"item_id": "example-camus-view-001", "response": "Answer: A"}
```

Responses may contain a short evidence statement before the structured answer;
the parser extracts the option ID, frame index, number/unit, coordinate pair,
or pair of line endpoints.
Items with no prediction are scored as invalid.
Duplicate prediction `item_id` values are rejected rather than silently
overwriting an earlier response.

Track A answers use exactly one `option_id`. Track B localization answers use
exactly one of `frame_index`, `x`/`y`, or two `points`; mixed answer shapes are
rejected. Track B measurement answers use `value` and `unit`. Track B answers
may not define `option_id`, and an answer may not mix keys from two families.

`meta.cluster` is optional for item-level scoring but mandatory when computing
the manuscript's confidence intervals. Its value must identify the source
participant or source video specified in `docs/scoring_rules.md`.
