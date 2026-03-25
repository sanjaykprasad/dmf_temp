# 08 · Cascade Decision

> DECISION_VERDICT input, gate criterion with on_fail=ESCALATE

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/08-cascade-decision/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/08-cascade-decision){ .md-button }

---

# Template 08 — Cascade Decision

**Pattern:** This decision depends on the verdict of an upstream Decision Unit.

**Compatible with:** DMFL v0.1+

---

## How the cascade gate works

`c1_upstream_validity` with `on_fail: ESCALATE` is the gate criterion. If the upstream DU returns anything other than `PROCEED`, this criterion fails, triggering criteria escalation. The decision never acts autonomously on data from an untrustworthy source.

```yaml
criteria:
  - id: "c1_upstream_validity"
    input_ref: upstream_validity          # DECISION_VERDICT input
    expression: "value == 'PROCEED'"      # Must be PROCEED to pass
    on_fail: ESCALATE                     # Anything else → escalate
```

Combined with criteria_escalation on `c1_upstream_validity.FAIL`, the escalation fires reliably even when other criteria are passing.

---

## Common upstream DU pairings

| Upstream template | What it validates | This decision uses it for |
|---|---|---|
| 05 — Instrument Validity | Sensor trustworthiness | Gate before acting on sensor reading |
| 07 — Scheduled Assessment | Asset within assessment bounds | Gate before autonomous action between assessments |
| 01 — Anomaly Action | Prior anomaly confirmed | Gate for second-stage response to confirmed anomaly |
| 04 — Multi-Signal Fusion | Multi-signal consensus | Gate before irreversible action |

---

## DECISION_VERDICT input format

When the upstream DU produces a verdict, it emits a VerdictEvent. The DECISION_VERDICT input receives:

```json
{
  "verdict": "PROCEED",
  "confidence": 0.94
}
```

The expression `value == 'PROCEED'` evaluates against the `verdict` field (accessed via `field: "verdict"` in the input declaration).

---

## Placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__UPSTREAM_DU_ID__` | `inputs[0].source_ref` | UUID of the upstream Decision Unit | UUID of instrument validity DU |
| `__UPSTREAM_DU_NAME__` | `description`, criterion rationale | Human name of upstream DU | `PT-404A Instrument Validity` |
| `__DECISION_NAME__` | `name` | This decision's purpose | `Pressure Relief Activation` |
| `__TRIGGER_TYPE__` | `event_trigger.type` | Trigger type | `SIGNAL_THRESHOLD`, `MODEL_OUTPUT` |
| `__TRIGGER_SOURCE__` | `event_trigger.source` | Trigger signal or model ID | `sig-rx04-pressure-bar` |
| `__TRIGGER_CONDITION__` | `event_trigger.condition` | Activation condition | `value >= 18.5` |
| `__PRIMARY_SIGNAL_ID__` | `inputs[1].source_ref`, lineage | Primary measurement signal ID | `sig-rx04-pressure-bar` |
| `__PRIMARY_UNIT__` | `inputs[1].unit` | Engineering unit | `bar` |
| `__PRIMARY_SIGNAL_NAME__` | criterion name | Signal display name | `Vessel Pressure` |
| `__PRIMARY_SIGNAL_DESCRIPTION__` | `inputs[1].description` | What it measures | `Reactor vessel pressure` |
| `__PRIMARY_ACTION_EXPRESSION__` | `criteria[1].expression` | Action criterion | `value >= 19.0` |
| `__PRIMARY_THRESHOLD__` | `criteria[1].rationale` | Threshold in rationale text | `19.0` |
| `__MODEL_ID__` | `inputs[2].source_ref`, lineage | AI model ID | `mdl-process-safety-v1` |
| `__MODEL_SCORE_FIELD__` | `inputs[2].field` | Dot-path to model score | `predictions.over_pressure_confidence` |
| `__MODEL_SCORE_DESCRIPTION__` | `inputs[2].description` | What the model scores | `AI confidence this is genuine over-pressure` |
| `__MODEL_SCORE_EXPRESSION__` | `criteria[2].expression` | Model score threshold | `value >= 0.82` |
| `__MODEL_SCORE_THRESHOLD__` | `criteria[2].rationale` | Threshold in rationale text | `0.82` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version | `1.4.0` |
| `__PROCEED_THRESHOLD__` | `verdict_policy.proceed_threshold` | Min confidence for PROCEED | `0.90` |
| `__HOLD_THRESHOLD__` | `verdict_policy.hold_threshold` | Min confidence for HOLD | `0.65` |
| `__ABORT_CRITERION_ID__` | `verdict_policy.abort_conditions` | Criterion that drives ABORT | `c2_primary_condition` or remove |
| `__ESCALATION_CONFIDENCE_THRESHOLD__` | `escalation.threshold_escalation.below` | Confidence below which to escalate | `0.80` |


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 08 — Cascade Decision
# ============================================================
# Pattern: This decision depends on the verdict of an upstream
# Decision Unit. If the upstream DU returns HOLD or ESCALATE,
# this DU escalates rather than acting autonomously.
#
# Most commonly: an instrument validity DU (template 05) feeds
# into an action decision (template 01 or 02).
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__ASSET_TYPE__ Cascade Decision — __DECISION_NAME__"
description: >
  Evaluates __DECISION_NAME__ for __ASSET_ID__. Chains from upstream
  Decision Unit __UPSTREAM_DU_NAME__ (__UPSTREAM_DU_ID__). If the upstream
  verdict is not PROCEED, this DU escalates regardless of other criteria.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: MODEL_OUTPUT
    # Or SIGNAL_THRESHOLD, EXTERNAL — whatever drives this decision.
    # DECISION_VERDICT is NOT a valid trigger type directly. Instead,
    # subscribe to the upstream DU's topic and use a MODEL_OUTPUT trigger.
  source: "__TRIGGER_SOURCE__"
  condition: "__TRIGGER_CONDITION__"
  debounce: "__DEBOUNCE_DURATION__"

inputs:
  # The upstream verdict is consumed as a DECISION_VERDICT input.
  - name: upstream_validity
    source_type: DECISION_VERDICT
    source_ref: "__UPSTREAM_DU_ID__"
      # The UUID of the upstream Decision Unit (e.g. instrument validity DU).
    field: "verdict"
    description: "Verdict from upstream DU: __UPSTREAM_DU_NAME__"

  - name: primary_measurement
    source_type: DATA_MODEL
    source_ref: "__PRIMARY_SIGNAL_ID__"
    unit: "__PRIMARY_UNIT__"
    description: "__PRIMARY_SIGNAL_DESCRIPTION__"

  - name: model_score
    source_type: AI_MODEL_OUTPUT
    source_ref: "__MODEL_ID__"
    field: "__MODEL_SCORE_FIELD__"
    description: "__MODEL_SCORE_DESCRIPTION__"

# Weight rationale:
#   c1 (0.35): Upstream validity is a gate. ESCALATE on fail means if the
#              upstream DU returns anything other than PROCEED, this DU escalates.
#   c2 (0.40): Primary measurement — main evaluation criterion.
#   c3 (0.25): Model score — AI corroboration.

criteria:
  - id: "c1_upstream_validity"
    name: "Upstream Decision Unit — Trusted"
    input_ref: upstream_validity
    expression: "value == 'PROCEED'"
      # If upstream DU verdict is anything other than PROCEED: escalate.
    weight: 0.35
    rationale: "Upstream DU __UPSTREAM_DU_NAME__ verdict is {value} (must be PROCEED to act autonomously)"
    on_fail: ESCALATE
      # ESCALATE on fail: if upstream instrument is suspect or failed,
      # never act autonomously on its readings. Always route to human.

  - id: "c2_primary_condition"
    name: "__PRIMARY_SIGNAL_NAME__ — Action Threshold"
    input_ref: primary_measurement
    expression: "__PRIMARY_ACTION_EXPRESSION__"
    weight: 0.40
    rationale: "__PRIMARY_SIGNAL_NAME__ is {value} __PRIMARY_UNIT__ (threshold: __PRIMARY_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c3_model_score"
    name: "AI Model Score — Threshold"
    input_ref: model_score
    expression: "__MODEL_SCORE_EXPRESSION__"
    weight: 0.25
    rationale: "AI model score is {value} (threshold: __MODEL_SCORE_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: "__PROCEED_THRESHOLD__"
  hold_threshold: "__HOLD_THRESHOLD__"
  abort_conditions:
    - "__ABORT_CRITERION_ID__"
      # If applicable. Use "c1_upstream_validity" if upstream failure should drive ABORT.
      # Or use a physical safety criterion as in template 01.

escalation:
  threshold_escalation:
    enabled: true
    below: "__ESCALATION_CONFIDENCE_THRESHOLD__"
  criteria_escalation:
    enabled: true
    rules:
      - criterion_id: "c1_upstream_validity"
        on_state: FAIL
          # Upstream DU not trusted → always escalate this decision.
  escalation_target: HUMAN_QUEUE
  timeout: "__ESCALATION_TIMEOUT__"
  fallback_verdict: HOLD

lineage:
  data_sources:
    - "__PRIMARY_SIGNAL_ID__"
  model_refs:
    - id: "__MODEL_ID__"
      version: "__MODEL_VERSION__"
  capture_mode: FULL
  storage_target: both
  retention: "__RETENTION_PERIOD__"

ttl: "__TTL__"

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
  --context library/templates/08-cascade-decision/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`escalate-confidence.json`](https://github.com/your-org/dmf/blob/main/library/templates/08-cascade-decision/contexts/escalate-confidence.json) | `ESCALATE` | ESCALATE: upstream trusted but model confidence low. |
| [`escalate-upstream.json`](https://github.com/your-org/dmf/blob/main/library/templates/08-cascade-decision/contexts/escalate-upstream.json) | `ESCALATE` | ESCALATE: upstream instrument suspect. Gate criterion fails → criteria escalation. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/08-cascade-decision/contexts/proceed.json) | `PROCEED` | PROCEED: upstream trusted + conditions met. |

---

← [07 · Scheduled Assessment](./07-scheduled-assessment.md)
