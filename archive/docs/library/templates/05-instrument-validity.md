# 05 · Instrument Validity

> SIGNAL_THRESHOLD trigger, upstream gate DU for cascade patterns

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/05-instrument-validity/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/05-instrument-validity){ .md-button }

---

# Template 05 — Instrument Validity

**Pattern:** Verify an instrument is trustworthy before its readings are used downstream.

**Compatible with:** DMFL v0.1+

Almost always used as an upstream DU consumed via `DECISION_VERDICT` input in template 08 (cascade decision). PROCEED = trusted. HOLD = suspect (downstream escalates). ABORT = failed (downstream must not act autonomously).

## Key placeholders
| Placeholder | Example |
|---|---|
| `__INSTRUMENT_ID__` | `PT-404A` |
| `__PRIMARY_MEASUREMENT_SIGNAL_ID__` | `sig-rx04-pressure-pt404a` |
| `__ROC_SIGNAL_ID__` | `sig-rx04-pressure-pt404a-roc` |
| `__CALIBRATION_STATUS_SIGNAL_ID__` | `sig-pt404a-calibration-status` |
| `__REDUNDANT_MEASUREMENT_SIGNAL_ID__` | `sig-rx04-pressure-pt404b` |
| `__MEASUREMENT_UNIT__` | `bar` |
| `__MIN_ENGINEERING_RANGE__` | `0.0` |
| `__MAX_ENGINEERING_RANGE__` | `25.0` |
| `__MAX_PLAUSIBLE_ROC__` | `2.0` |
| `__REDUNDANT_LOWER_BOUND__` | `16.0` |
| `__REDUNDANT_UPPER_BOUND__` | `22.0` |
| `__TRIGGER_CONDITION__` | `value > 0.0` |


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 05 — Instrument Validity
# ============================================================
# Pattern: Verify an instrument is trustworthy before its
# readings are used in downstream decisions. Almost always
# used as an upstream DU in cascade patterns (template 08).
#
# PROCEED = instrument is trusted (downstream DUs may use it).
# HOLD    = instrument is suspect (downstream DUs should escalate).
# ABORT   = instrument has failed (downstream DUs must not act).
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__INSTRUMENT_ID__ Validity Decision"
description: >
  Validates the health and trustworthiness of instrument __INSTRUMENT_ID__
  before its readings are consumed by downstream Decision Units.
  Checks: engineering range, rate of change plausibility, calibration status,
  and redundant measurement agreement.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: SIGNAL_THRESHOLD
  source: "__PRIMARY_MEASUREMENT_SIGNAL_ID__"
  condition: "__TRIGGER_CONDITION__"
    # Trigger when the primary measurement is active (not zero/offline).
    # e.g. "value > 0.0" or "value >= __MIN_ENGINEERING_RANGE__"
  debounce: "PT1M"

inputs:
  - name: primary_reading
    source_type: DATA_MODEL
    source_ref: "__PRIMARY_MEASUREMENT_SIGNAL_ID__"
    unit: "__MEASUREMENT_UNIT__"
    description: "Primary measurement from instrument __INSTRUMENT_ID__"

  - name: reading_rate_of_change
    source_type: DATA_MODEL
    source_ref: "__ROC_SIGNAL_ID__"
    unit: "__MEASUREMENT_UNIT__/min"
    description: "Rate of change of primary measurement per minute"

  - name: calibration_status
    source_type: DATA_MODEL
    source_ref: "__CALIBRATION_STATUS_SIGNAL_ID__"
    description: "Calibration validity flag: 1 = valid, 0 = expired or failed"

  - name: redundant_reading
    source_type: DATA_MODEL
    source_ref: "__REDUNDANT_MEASUREMENT_SIGNAL_ID__"
    unit: "__MEASUREMENT_UNIT__"
    description: "Reading from redundant/backup instrument for cross-check"

criteria:
  - id: "c1_engineering_range"
    name: "Reading Within Engineering Range"
    input_ref: primary_reading
    expression: "value >= __MIN_ENGINEERING_RANGE__ AND value <= __MAX_ENGINEERING_RANGE__"
    weight: 0.35
    rationale: "Reading {value} __MEASUREMENT_UNIT__ within engineering range [__MIN_ENGINEERING_RANGE__, __MAX_ENGINEERING_RANGE__]"
    on_fail: HARD_BLOCK

  - id: "c2_rate_of_change"
    name: "Rate of Change — Plausible"
    input_ref: reading_rate_of_change
    expression: "value <= __MAX_PLAUSIBLE_ROC__"
    weight: 0.25
    rationale: "Rate of change {value} __MEASUREMENT_UNIT__/min within plausible limit __MAX_PLAUSIBLE_ROC__"
    on_fail: ESCALATE

  - id: "c3_calibration_current"
    name: "Calibration Status — Valid"
    input_ref: calibration_status
    expression: "value == 1"
    weight: 0.25
    rationale: "Calibration status is {value} (1 = valid, 0 = expired)"
    on_fail: ESCALATE

  - id: "c4_redundant_agreement"
    name: "Redundant Measurement Agreement"
    input_ref: redundant_reading
    expression: "value >= __REDUNDANT_LOWER_BOUND__ AND value <= __REDUNDANT_UPPER_BOUND__"
      # Agreement band around primary reading: e.g. primary ± 5%
    weight: 0.15
    rationale: "Redundant reading {value} within agreement band of primary measurement"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.90
    # High threshold: instrument must be very clearly healthy to be trusted.
  hold_threshold: 0.55
  abort_conditions:
    - "c1_engineering_range"
      # Reading outside engineering range = instrument has failed. Do not trust.

escalation:
  threshold_escalation:
    enabled: true
    below: 0.70
  criteria_escalation:
    enabled: true
    rules:
      - criterion_id: "c2_rate_of_change"
        on_state: FAIL
      - criterion_id: "c3_calibration_current"
        on_state: FAIL
  escalation_target: HUMAN_QUEUE
  timeout: "__ESCALATION_TIMEOUT__"
  fallback_verdict: HOLD

lineage:
  data_sources:
    - "__PRIMARY_MEASUREMENT_SIGNAL_ID__"
    - "__ROC_SIGNAL_ID__"
    - "__CALIBRATION_STATUS_SIGNAL_ID__"
    - "__REDUNDANT_MEASUREMENT_SIGNAL_ID__"
  model_refs: []
  capture_mode: FULL
  storage_target: both
  retention: "__RETENTION_PERIOD__"

ttl: "PT5M"
  # Short TTL: instrument status can change quickly. Downstream DUs
  # should always use a fresh validity verdict.

tags:
  asset: "__INSTRUMENT_ID__"
  site: "__SITE_NAME__"
  system: "__SYSTEM_NAME__"
  owner: "__OWNER_EMAIL__"
  criticality: HIGH
  regulatory: "__REGULATORY_STANDARD__"

```

---

## Test contexts

These contexts demonstrate the pattern's verdict paths. Use them with `dmf-resolve` after instantiating the template:

```bash
dmf-resolve my-decision.dmf.yaml \
  --context library/templates/05-instrument-validity/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`abort-range.json`](https://github.com/your-org/dmf/blob/main/library/templates/05-instrument-validity/contexts/abort-range.json) | `ABORT` | ABORT: reading outside engineering range. Instrument failed. |
| [`escalate-calibration.json`](https://github.com/your-org/dmf/blob/main/library/templates/05-instrument-validity/contexts/escalate-calibration.json) | `ESCALATE` | ESCALATE: calibration expired. Instrument suspect. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/05-instrument-validity/contexts/proceed.json) | `PROCEED` | PROCEED: all validity checks pass. Instrument is trusted. |

---

← [04 · Multi-Signal Fusion](./04-multi-signal-fusion.md) · [06 · Human Confirmation Gate](./06-human-confirmation-gate.md) →
