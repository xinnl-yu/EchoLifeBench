# Item schema

Every line of an item file is one JSON object. The loader in
`echolifebench.schema.parse_item` validates the required fields.

| Field | Type | Required | Description |
|---|---|---|---|
| `item_id` | string | yes | Unique item identifier; used to join predictions |
| `dataset` | string | yes | Source dataset (`CAMUS`, `EchoNet-Dynamic`, `EchoNet-LVH`, `EchoNet-Pediatric`, `Fetal-WCSUH`) |
| `task_id` | string | yes | Task identifier used for grouping, e.g. `CAMUS-VIEW-2C` |
| `task_family` | string | yes | `classification`, `localization` or `measurement` |
| `track` | string | yes | `A` (fixed-choice) or `B` (open response) |
| `prompt` | string | yes | Prompt shown to the model, verbatim |
| `options` | list | Track A | `{"id", "text", "class"}`; `class` is the semantic label used for scoring |
| `answer` | object | yes | Reference answer, see below |
| `input_protocol` | string | no | Image protocol, e.g. `single_frame`, `temporal_montage` |
| `atomic_target` | string | no | Measured quantity or structure |
| `meta` | object | no | Free-form metadata; `meta.cluster` enables cluster bootstrap |

## Reference answers

```json
{"option_id": "A", "class": "a2c"}          // Track A classification
{"option_id": "C", "class": "12"}           // Track A localization (frame index options)
{"frame_index": 12}                          // Track B frame localization
{"x": 0.51, "y": 0.47}                       // Track B point localization (normalized canvas)
{"points": [{"x": 0.2, "y": 0.3},           // Track B unordered line endpoints
            {"x": 0.8, "y": 0.7}]}
{"value": 62.0, "unit": "percent"}           // Track B measurement
```

Units are restricted to `percent`, `cm`, `px` and `px2`. Millimetres are
converted to centimetres during parsing.

## Predictions

A prediction file is JSONL with one record per item:

```json
{"item_id": "example-camus-view-001", "response": "Answer: A"}
```

Responses may contain a short evidence statement before the structured answer;
the parser extracts the option ID, frame index, number/unit, coordinate pair,
or pair of line endpoints.
Items with no prediction are scored as invalid.
