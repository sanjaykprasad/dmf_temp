# Schema Reference

Complete field reference for a DMFL Decision Unit (`dmf_version: "0.1"`).

The canonical schema file is at [`schema/v0.1/dmf-schema.yaml`](../../schema/v0.1/dmf-schema.yaml).

---

## Top level

| Field | Type | Required | Description |
|---|---|---|---|
| `dmf_version` | string | ✓ | Must be `"0.1"` |
| `id` | UUID v4 | ✓ | Globally unique identifier |
| `version` | semver | ✓ | This DU's version |
| `name` | string | ✓ | Human-readable name |
| `description` | string | | Purpose and context |
| `domain` | enum | ✓ | `INDUSTRIAL_OT` \| `AI_ML_PIPELINE` \| `ENTERPRISE_IT` \| `CROSS_DOMAIN` |
| `layer` | enum | ✓ | Must be `DECISION` |
| `event_trigger` | EventSpec | ✓ | Activation trigger |
| `inputs` | list\<InputRef\> | ✓ | Named input references |
| `criteria` | list\<Criterion\> | ✓ | Weighted evaluators |
| `verdict_policy` | VerdictPolicy | ✓ | Verdict determination rules |
| `escalation` | EscalationPolicy | ✓ | Human-in-the-loop rules |
| `lineage` | LineageSpec | ✓ | Provenance requirements |
| `ttl` | duration | ✓ | Verdict validity window |
| `tags` | map\<string\> | | Arbitrary metadata |

---

## EventSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | enum | ✓ | `SIGNAL_THRESHOLD` \| `MODEL_OUTPUT` \| `SCHEDULE` \| `EXTERNAL` \| `COMPOSITE` |
| `source` | string | ✓ (not SCHEDULE/COMPOSITE) | Signal ID, model ID, or event topic |
| `condition` | string | ✓ (not SCHEDULE/COMPOSITE) | Expression evaluated against source value |
| `debounce` | duration | | Minimum interval between activations |
| `schedule.interval` | duration | ✓ if SCHEDULE | Recurring interval |
| `schedule.cron` | string | ✓ if SCHEDULE | Cron expression (alternative to interval) |
| `logic` | enum | ✓ if COMPOSITE | `AND` \| `OR` |
| `sub_triggers` | list\<EventSpec\> | ✓ if COMPOSITE | Sub-trigger definitions |

---

## InputRef

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | ✓ | Local reference name — used in `criterion.input_ref` |
| `source_type` | enum | ✓ | `DATA_MODEL` \| `AI_MODEL_OUTPUT` \| `DECISION_VERDICT` |
| `source_ref` | string | ✓ | ID of the source signal, model, or upstream DU |
| `field` | string | | Dot-path into structured output (e.g. `predictions.anomaly_score`) |
| `unit` | string | | Engineering unit (e.g. `degC`, `bar`, `rpm`) |
| `description` | string | | What this input represents |

---

## Criterion

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | ✓ | Unique within this DU |
| `name` | string | ✓ | Human-readable label |
| `input_ref` | string | ✓ | References an `input.name` |
| `expression` | string | ✓ | Evaluated against resolved input value → boolean |
| `weight` | float | ✓ | Contribution to confidence. All weights must sum to 1.0. |
| `rationale` | string | ✓ | Template for explanation. Supports `{value}`, `{threshold}`, `{name}`. |
| `on_fail` | enum | ✓ | `REDUCE_CONFIDENCE` \| `HARD_BLOCK` \| `ESCALATE` |

---

## VerdictPolicy

| Field | Type | Required | Description |
|---|---|---|---|
| `strategy` | enum | ✓ | `WEIGHTED_SUM` \| `MAJORITY` \| `UNANIMOUS` \| `CUSTOM` |
| `proceed_threshold` | float | ✓ | Minimum confidence for `PROCEED`. Must be > `hold_threshold`. |
| `hold_threshold` | float | ✓ | Minimum confidence for `HOLD`. Below this → `ESCALATE`. |
| `abort_conditions` | list\<string\> | | Criterion IDs whose failure forces `ABORT` |

---

## EscalationPolicy

| Field | Type | Required | Description |
|---|---|---|---|
| `threshold_escalation.enabled` | bool | ✓ | Enable confidence-based escalation |
| `threshold_escalation.below` | float | ✓ if enabled | Escalate when confidence < this value |
| `criteria_escalation.enabled` | bool | ✓ | Enable criteria-based escalation |
| `criteria_escalation.rules` | list | ✓ if enabled | List of `{criterion_id, on_state}` rules |
| `criteria_escalation.rules[].criterion_id` | string | ✓ | References a criterion by `id` |
| `criteria_escalation.rules[].on_state` | enum | ✓ | `FAIL` \| `PASS` |
| `escalation_target` | enum | ✓ if any escalation enabled | `HUMAN_QUEUE` \| `SUPERVISOR_AGENT` \| `DUAL_APPROVAL` |
| `timeout` | duration | | Max wait before fallback |
| `fallback_verdict` | enum | ✓ if timeout set or HUMAN_QUEUE/DUAL_APPROVAL | `HOLD` \| `ABORT` |

---

## LineageSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `data_sources` | list\<string\> | ✓ (unless model_refs populated) | Data signal or dataset IDs consumed |
| `model_refs` | list | ✓ (unless data_sources populated) | Model references |
| `model_refs[].id` | string | ✓ | Model identifier |
| `model_refs[].version` | semver | ✓ | Model version at time of DU definition |
| `capture_mode` | enum | ✓ | `FULL` \| `SUMMARY` \| `HASH_ONLY` |
| `storage_target` | enum | ✓ | `edge-local` \| `cloud` \| `both` |
| `retention` | duration | | Retention window. Default: governed by runtime policy. |

---

## Tags (recommended keys)

| Key | Description |
|---|---|
| `asset` | Physical asset or system ID |
| `site` | Facility or deployment site |
| `system` | Subsystem or functional area |
| `owner` | Responsible team or email |
| `criticality` | `HIGH` \| `MEDIUM` \| `LOW` |
| `regulatory` | Applicable standard (e.g. `IEC 61511`, `ISO 13849`, `NERC CIP`) |

---

## Duration format

All duration fields use [ISO 8601 duration syntax](https://en.wikipedia.org/wiki/ISO_8601#Durations):

| Value | Meaning |
|---|---|
| `PT30S` | 30 seconds |
| `PT5M` | 5 minutes |
| `PT1H` | 1 hour |
| `P1D` | 1 day |
| `P90D` | 90 days |
| `P365D` | 1 year |
