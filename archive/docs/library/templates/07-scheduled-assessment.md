# 07 · Scheduled Assessment

> SCHEDULE trigger, PROCEED means defer, TTL equals assessment interval

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/07-scheduled-assessment/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/07-scheduled-assessment){ .md-button }

---

# Template 07 — Scheduled Assessment

**Pattern:** Time-based trigger → condition evaluation → defer / schedule intervention / escalate.

**Compatible with:** DMFL v0.1+

---

## Verdict semantics (reversed from other patterns)

In this template, PROCEED means **defer** — the condition is acceptable and the next assessment can proceed on schedule. This is the opposite intuition from anomaly-action patterns where PROCEED means "take the action."

| Verdict | Meaning |
|---|---|
| PROCEED | Condition acceptable — defer to next scheduled assessment |
| HOLD | Condition degraded — schedule intervention before next interval |
| ESCALATE | Deterioration faster than schedule anticipated — urgent human review |

The `ttl` is set to equal the assessment interval. The verdict is valid until the next assessment fires.

---

## Schedule configuration

```yaml
# Interval-based (every N days/hours)
event_trigger:
  type: SCHEDULE
  schedule:
    interval: "P7D"      # Every 7 days

# Cron-based (specific time)
event_trigger:
  type: SCHEDULE
  schedule:
    cron: "0 6 * * 1"   # Every Monday at 06:00 UTC
```

---

## Placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__ASSESSMENT_INTERVAL__` | `event_trigger.schedule.interval`, `ttl` | How often to assess | `P7D`, `P30D`, `P1D` |
| `__CONDITION_MODEL_ID__` | `inputs[0].source_ref`, `inputs[2].source_ref`, lineage | Condition/degradation model ID | `mdl-valve-condition-v2` |
| `__CONDITION_SCORE_FIELD__` | `inputs[0].field` | Dot-path to score in model output | `predictions.condition_score` |
| `__TREND_FIELD__` | `inputs[2].field` | Dot-path to trend in model output | `predictions.trend_per_period` |
| `__INTERVENTION_HISTORY_SIGNAL_ID__` | `inputs[1].source_ref`, lineage | Days-since-maintenance signal ID | `sig-valve-days-since-service` |
| `__CONDITION_ACCEPTANCE_THRESHOLD__` | `criteria[0].expression` | Max acceptable condition score | `0.60` |
| `__MAX_INTERVENTION_INTERVAL_DAYS__` | `criteria[1].expression` | Maximum days between interventions | `180` |
| `__TREND_CONCERN_THRESHOLD__` | `criteria[2].expression` | Max acceptable trend rate | `0.01` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version | `2.0.1` |


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 07 — Scheduled Assessment
# ============================================================
# Pattern: Time-based trigger → evaluate condition data at
# assessment time → defer / schedule / escalate.
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__ASSET_TYPE__ Scheduled Assessment Decision"
description: >
  Periodic __ASSESSMENT_INTERVAL__ assessment of __ASSET_ID__ condition.
  Evaluates current readings against acceptance criteria to determine
  whether to defer next assessment, schedule intervention, or escalate.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: SCHEDULE
  schedule:
    interval: "__ASSESSMENT_INTERVAL__"
      # ISO 8601 duration e.g. "P7D" (weekly), "P30D" (monthly), "P1D" (daily)
      # Or use cron: "cron: '0 6 * * 1'" for every Monday at 06:00

inputs:
  - name: current_condition_score
    source_type: AI_MODEL_OUTPUT
    source_ref: "__CONDITION_MODEL_ID__"
    field: "__CONDITION_SCORE_FIELD__"
    description: "Current condition score at assessment time [0.0=perfect, 1.0=critical]"

  - name: days_since_last_intervention
    source_type: DATA_MODEL
    source_ref: "__INTERVENTION_HISTORY_SIGNAL_ID__"
    unit: "days"
    description: "Days elapsed since last maintenance or intervention"

  - name: trend_direction
    source_type: AI_MODEL_OUTPUT
    source_ref: "__CONDITION_MODEL_ID__"
    field: "__TREND_FIELD__"
    description: "Condition trend: positive = deteriorating, negative = improving"

criteria:
  - id: "c1_condition_score"
    name: "Condition Score — Acceptance Threshold"
    input_ref: current_condition_score
    expression: "value <= __CONDITION_ACCEPTANCE_THRESHOLD__"
      # e.g. "value <= 0.60" — condition must be below 60% degradation to defer
    weight: 0.50
    rationale: "Condition score at assessment is {value} (acceptance threshold: __CONDITION_ACCEPTANCE_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c2_interval_compliance"
    name: "Intervention Interval — Within Schedule"
    input_ref: days_since_last_intervention
    expression: "value <= __MAX_INTERVENTION_INTERVAL_DAYS__"
    weight: 0.30
    rationale: "Days since last intervention: {value} (maximum interval: __MAX_INTERVENTION_INTERVAL_DAYS__ days)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c3_trend_stable"
    name: "Condition Trend — Stable or Improving"
    input_ref: trend_direction
    expression: "value <= __TREND_CONCERN_THRESHOLD__"
      # e.g. "value <= 0.01" — not deteriorating faster than 1% per assessment period
    weight: 0.20
    rationale: "Condition trend is {value} per period (concern threshold: __TREND_CONCERN_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.70
    # PROCEED = defer assessment to next scheduled interval. All criteria acceptable.
  hold_threshold: 0.40
    # HOLD = schedule intervention before next scheduled interval.
  abort_conditions: []

escalation:
  threshold_escalation:
    enabled: true
    below: 0.40
      # Condition deteriorating faster than assessment schedule anticipated.
  criteria_escalation:
    enabled: false
    rules: []
  escalation_target: HUMAN_QUEUE
  timeout: "__ESCALATION_TIMEOUT__"
    # Can be longer for scheduled assessments: e.g. "PT24H"
  fallback_verdict: HOLD
    # If no operator responds by next business day: schedule intervention anyway.

lineage:
  data_sources:
    - "__INTERVENTION_HISTORY_SIGNAL_ID__"
  model_refs:
    - id: "__CONDITION_MODEL_ID__"
      version: "__MODEL_VERSION__"
  capture_mode: SUMMARY
  storage_target: both
  retention: "__RETENTION_PERIOD__"

ttl: "__ASSESSMENT_INTERVAL__"
  # TTL equals the assessment interval — verdict is valid until the next assessment fires.

tags:
  asset: "__ASSET_ID__"
  site: "__SITE_NAME__"
  system: "__SYSTEM_NAME__"
  owner: "__OWNER_EMAIL__"
  criticality: "__CRITICALITY__"
  regulatory: "__REGULATORY_STANDARD__"

```

---

## Test contexts

These contexts demonstrate the pattern's verdict paths. Use them with `dmf-resolve` after instantiating the template:

```bash
dmf-resolve my-decision.dmf.yaml \
  --context library/templates/07-scheduled-assessment/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`escalate.json`](https://github.com/your-org/dmf/blob/main/library/templates/07-scheduled-assessment/contexts/escalate.json) | `ESCALATE` | ESCALATE: trend accelerating faster than assessment schedule anticipated. |
| [`hold.json`](https://github.com/your-org/dmf/blob/main/library/templates/07-scheduled-assessment/contexts/hold.json) | `HOLD` | HOLD: condition degraded, intervention overdue. Schedule before next interval. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/07-scheduled-assessment/contexts/proceed.json) | `PROCEED` | PROCEED: condition acceptable, interval compliant, trend stable. Defer to next assessment. |

---

← [06 · Human Confirmation Gate](./06-human-confirmation-gate.md) · [08 · Cascade Decision](./08-cascade-decision.md) →
