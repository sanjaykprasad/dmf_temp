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
