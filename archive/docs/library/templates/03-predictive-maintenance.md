# 03 · Predictive Maintenance

> MODEL_OUTPUT trigger, RUL + degradation + trend, HOLD is steady-state

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/03-predictive-maintenance/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/03-predictive-maintenance){ .md-button }

---

# Template 03 — Predictive Maintenance

**Pattern:** Degradation model + RUL estimate → schedule now / soon / defer / monitor.

**Compatible with:** DMFL v0.1+

PROCEED = schedule maintenance now. HOLD = continue monitoring (most common verdict for healthy assets). ESCALATE = degradation accelerating faster than model predicted.

No HARD_BLOCK criteria. No abort_conditions. This is the only core template where HOLD is the expected steady-state verdict for a healthy, operational asset.

## Key placeholders

| Placeholder | Example |
|---|---|
| `__DEGRADATION_MODEL_ID__` | `mdl-pump-rul-v3` |
| `__DEGRADATION_SCORE_FIELD__` | `predictions.degradation_score` |
| `__RUL_FIELD__` | `predictions.rul_days` |
| `__TREND_FIELD__` | `predictions.degradation_rate_per_day` |
| `__MAINTENANCE_HISTORY_SIGNAL_ID__` | `sig-pump-12a-last-maintenance-days` |
| `__IMMEDIATE_ACTION_DAYS__` | `7` |
| `__DEGRADATION_ACTION_THRESHOLD__` | `0.70` |
| `__TREND_RATE_THRESHOLD__` | `0.02` |
| `__MAINTENANCE_INTERVAL_DAYS__` | `180` |
| `__MODEL_VERSION__` | `3.0.1` |
| `__DEBOUNCE_DURATION__` | `PT30M` |
| `__ESCALATION_TIMEOUT__` | `PT4H` |
| `__RETENTION_PERIOD__` | `P730D` |
| `__TTL__` | `PT1H` |

## Full placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__SHORT_HORIZON__` | `description` | Near-term action horizon in days | `7` |
| `__LONG_HORIZON__` | `description` | Long-term defer horizon in days | `30` |
| `__DEGRADATION_MODEL_ID__` | trigger source, input refs, lineage | Degradation/RUL model ID | `mdl-pump-rul-v3` |
| `__DEGRADATION_SCORE_FIELD__` | `inputs[0].field` | Dot-path to degradation score | `predictions.degradation_score` |
| `__RUL_FIELD__` | `inputs[1].field` | Dot-path to RUL estimate | `predictions.rul_days` |
| `__TREND_FIELD__` | `inputs[2].field` | Dot-path to trend rate | `predictions.degradation_rate_per_day` |
| `__MAINTENANCE_HISTORY_SIGNAL_ID__` | `inputs[3].source_ref`, lineage | Last-maintenance signal ID | `sig-pump-12a-last-maintenance-days` |
| `__IMMEDIATE_ACTION_DAYS__` | `criteria[0].expression`, rationale | RUL immediate-action window | `7` |
| `__DEGRADATION_ACTION_THRESHOLD__` | `criteria[1].expression`, rationale | Degradation severity threshold | `0.70` |
| `__TREND_RATE_THRESHOLD__` | `criteria[2].expression`, rationale | Trend acceleration threshold | `0.02` |
| `__MAINTENANCE_INTERVAL_DAYS__` | `criteria[3].expression`, rationale | Maximum maintenance interval | `180` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version | `3.0.1` |


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 03 — Predictive Maintenance
# ============================================================
# Pattern: Degradation model + remaining useful life estimate
# → schedule maintenance now / soon / defer / monitor.
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__ASSET_TYPE__ Predictive Maintenance Decision"
description: >
  Evaluates degradation model output and remaining useful life estimate for
  __ASSET_ID__ to determine whether to schedule immediate maintenance,
  schedule within __SHORT_HORIZON__ days, defer __LONG_HORIZON__ days, or continue monitoring.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: MODEL_OUTPUT
  source: "__DEGRADATION_MODEL_ID__"
  condition: "confidence >= 0.65"
    # Lower threshold than anomaly-action: predictive models are evaluated
    # more frequently and at earlier degradation stages.
  debounce: "__DEBOUNCE_DURATION__"
    # Typical: PT15M–PT1H for predictive maintenance (less time-critical than anomaly action).

inputs:
  - name: degradation_score
    source_type: AI_MODEL_OUTPUT
    source_ref: "__DEGRADATION_MODEL_ID__"
    field: "__DEGRADATION_SCORE_FIELD__"
    description: "Degradation severity score [0.0=new, 1.0=end of life]"

  - name: remaining_useful_life_days
    source_type: AI_MODEL_OUTPUT
    source_ref: "__DEGRADATION_MODEL_ID__"
    field: "__RUL_FIELD__"
      # e.g. "predictions.rul_days"
    unit: "days"
    description: "Estimated remaining useful life in days"

  - name: trend_rate
    source_type: AI_MODEL_OUTPUT
    source_ref: "__DEGRADATION_MODEL_ID__"
    field: "__TREND_FIELD__"
      # e.g. "predictions.degradation_rate_per_day"
    description: "Rate of degradation change per day. Positive = deteriorating."

  - name: last_maintenance_days_ago
    source_type: DATA_MODEL
    source_ref: "__MAINTENANCE_HISTORY_SIGNAL_ID__"
    unit: "days"
    description: "Days since last maintenance event for this asset"

# Weight rationale:
#   c1 (0.35): RUL is the most actionable metric — directly answers "when?"
#   c2 (0.30): Degradation severity confirms the RUL estimate.
#   c3 (0.20): Trend rate catches accelerating degradation before RUL crosses threshold.
#   c4 (0.15): Time since last maintenance provides context for RUL confidence.

criteria:
  - id: "c1_rul_immediate"
    name: "Remaining Useful Life — Immediate Action Window"
    input_ref: remaining_useful_life_days
    expression: "value <= __IMMEDIATE_ACTION_DAYS__"
      # e.g. "value <= 7" — RUL within 7 days requires immediate scheduling
    weight: 0.35
    rationale: "Remaining useful life is {value} days (immediate action threshold: __IMMEDIATE_ACTION_DAYS__ days)"
    on_fail: REDUCE_CONFIDENCE
      # If RUL is beyond immediate window, confidence drops but decision continues.

  - id: "c2_degradation_severity"
    name: "Degradation Score — Action Threshold"
    input_ref: degradation_score
    expression: "value >= __DEGRADATION_ACTION_THRESHOLD__"
      # e.g. "value >= 0.70" — degradation past 70% of life
    weight: 0.30
    rationale: "Degradation score is {value} (action threshold: __DEGRADATION_ACTION_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c3_trend_acceleration"
    name: "Degradation Trend — Accelerating"
    input_ref: trend_rate
    expression: "value >= __TREND_RATE_THRESHOLD__"
      # e.g. "value >= 0.02" — degrading at 2% per day or faster
    weight: 0.20
    rationale: "Degradation rate is {value} per day (acceleration threshold: __TREND_RATE_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c4_maintenance_overdue"
    name: "Maintenance Interval — Overdue"
    input_ref: last_maintenance_days_ago
    expression: "value >= __MAINTENANCE_INTERVAL_DAYS__"
      # e.g. "value >= 180" — 6 months since last maintenance
    weight: 0.15
    rationale: "Last maintenance was {value} days ago (interval: __MAINTENANCE_INTERVAL_DAYS__ days)"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.75
    # PROCEED = schedule maintenance now (all or majority of criteria indicate urgency).
  hold_threshold: 0.40
    # HOLD = continue monitoring. Most activations of healthy equipment land here.
    # Below 0.40 = ESCALATE (RUL shorter than expected given recent trends).
  abort_conditions: []
    # No abort conditions for predictive maintenance — ABORT is not appropriate.
    # Accelerating degradation routes to ESCALATE, not ABORT.

escalation:
  threshold_escalation:
    enabled: true
    below: 0.40
      # Escalate when confidence is very low — degradation faster than model expected.
  criteria_escalation:
    enabled: false
      # Criteria escalation is off: REDUCE_CONFIDENCE on all criteria lets the
      # WEIGHTED_SUM determine the verdict naturally.
    rules: []
  escalation_target: HUMAN_QUEUE
  timeout: "__ESCALATION_TIMEOUT__"
    # e.g. "PT4H" — predictive maintenance is less time-critical than safety decisions.
  fallback_verdict: HOLD
    # If no operator responds: HOLD (continue monitoring). Safe default.

lineage:
  data_sources:
    - "__MAINTENANCE_HISTORY_SIGNAL_ID__"
  model_refs:
    - id: "__DEGRADATION_MODEL_ID__"
      version: "__MODEL_VERSION__"
  capture_mode: SUMMARY
    # SUMMARY is sufficient for maintenance decisions — not safety-critical.
    # Change to FULL if your regulatory context requires complete input snapshots.
  storage_target: both
  retention: "__RETENTION_PERIOD__"
    # e.g. "P730D" (2 years) — covers warranty and maintenance history analysis.

ttl: "__TTL__"
  # e.g. "PT1H" — predictive verdicts remain valid for longer than anomaly verdicts.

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
  --context library/templates/03-predictive-maintenance/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`escalate.json`](https://github.com/your-org/dmf/blob/main/library/templates/03-predictive-maintenance/contexts/escalate.json) | `ESCALATE` | ESCALATE: RUL very short, trend accelerating faster than model expected. |
| [`hold.json`](https://github.com/your-org/dmf/blob/main/library/templates/03-predictive-maintenance/contexts/hold.json) | `HOLD` | HOLD: healthy asset, degradation low, RUL comfortable, trend stable. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/03-predictive-maintenance/contexts/proceed.json) | `PROCEED` | PROCEED: RUL within immediate window, high degradation score, accelerating trend. |

---

← [02 · Safety Interlock](./02-safety-interlock.md) · [04 · Multi-Signal Fusion](./04-multi-signal-fusion.md) →
