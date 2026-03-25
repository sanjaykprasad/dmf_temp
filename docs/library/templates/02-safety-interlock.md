# 02 · Safety Interlock

> SIGNAL_THRESHOLD trigger, all criteria HARD_BLOCK, fallback_verdict=ABORT

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/02-safety-interlock/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/02-safety-interlock){ .md-button }

---

# Template 02 — Safety Interlock

**Pattern:** Physical measurements breach hard limits → mandatory action. No AI model in the loop.

**Compatible with:** DMFL v0.1+

---

## When to use

Use when a physical measurement breaching a hard limit must result in ABORT, with a complete audit trail. Every criterion is a HARD_BLOCK. The AI model is not involved.

**Do not use as a replacement for a certified Safety Instrumented System (SIS).** This template sits above the SIS as an auditable decision-logging and escalation layer. The SIS operates independently on its own logic.

**Use when:** you need structured, traceable records that a safety condition was evaluated and acted upon — with lineage back to raw sensor readings.

---

## Key structural rules

- All `on_fail` values are `HARD_BLOCK` — do not change to `REDUCE_CONFIDENCE`
- All criteria are in `abort_conditions` — any single breach must drive `ABORT`
- `fallback_verdict` is `ABORT` — inaction during timeout is more dangerous than stopping
- `capture_mode` is always `FULL` — never reduce for storage reasons
- `retention` minimum: `P3650D` (10 years) for IEC 61511 contexts

## Placeholder reference

| Placeholder | Field | Example |
|---|---|---|
| `__DU_UUID__` | `id` | `uuidgen` |
| `__ASSET_TYPE__` | `name` | `Reactor RX-04` |
| `__ASSET_ID__` | `description`, `tags.asset` | `RX-04` |
| `__N__` | `description` | `3` |
| `__PRIMARY_SAFETY_SIGNAL_ID__` | trigger source, input ref, lineage | `sig-rx04-pressure-bar` |
| `__PRIMARY_UNIT__` | unit | `bar` |
| `__PRIMARY_SIGNAL_NAME__` | criterion name | `Vessel Pressure` |
| `__PRIMARY_SIGNAL_DESCRIPTION__` | input description | `Reactor vessel pressure, primary transmitter` |
| `__PRIMARY_TRIGGER_EXPRESSION__` | trigger condition | `value >= 18.5` |
| `__PRIMARY_SAFETY_EXPRESSION__` | criterion expression | `value <= 19.0` |
| `__PRIMARY_LIMIT__` | rationale text | `19.0` |
| `__SECONDARY_*__` | (same pattern for secondary signal) | — |
| `__TERTIARY_*__` | (same pattern for tertiary signal) | — |
| `__ESCALATION_TIMEOUT__` | timeout | `PT5M` |
| `__RETENTION_PERIOD__` | lineage retention | `P3650D` |
| `__SITE_NAME__` | tags.site | `Refinery-Unit-2` |
| `__SYSTEM_NAME__` | tags.system | `Process-Safety-Automation` |
| `__OWNER_EMAIL__` | tags.owner | `process-safety@plant` |
| `__REGULATORY_STANDARD__` | tags.regulatory | `IEC 61511` |

## Full placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders (`__DU_UUID__`, `__SITE_NAME__`, etc.).

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__ASSET_TYPE__` | `name` | Equipment type | `Reactor RX-04`, `Vessel V-12` |
| `__N__` | `description` | Number of safety limits | `3` |
| `__PRIMARY_SAFETY_SIGNAL_ID__` | trigger source, input ref, lineage | Primary safety signal ID | `sig-rx04-pressure-bar` |
| `__PRIMARY_UNIT__` | `inputs[0].unit` | Engineering unit | `bar` |
| `__PRIMARY_SIGNAL_NAME__` | criterion name, rationale | Signal display name | `Vessel Pressure` |
| `__PRIMARY_SIGNAL_DESCRIPTION__` | `inputs[0].description` | What it measures | `Reactor vessel pressure` |
| `__PRIMARY_TRIGGER_EXPRESSION__` | `event_trigger.condition` | Trigger activation condition | `value >= 18.5` |
| `__PRIMARY_SAFETY_EXPRESSION__` | `criteria[0].expression` | Safe-side criterion | `value <= 19.0` |
| `__PRIMARY_LIMIT__` | `criteria[0].rationale` | Limit value in rationale | `19.0` |
| `__SECONDARY_SAFETY_SIGNAL_ID__` | `inputs[1].source_ref`, lineage | Second safety signal ID | `sig-rx04-temp-degc` |
| `__SECONDARY_UNIT__` | `inputs[1].unit` | Engineering unit | `degC` |
| `__SECONDARY_SIGNAL_NAME__` | criterion name | Signal display name | `Vessel Temperature` |
| `__SECONDARY_SIGNAL_DESCRIPTION__` | `inputs[1].description` | What it measures | `Process fluid temperature` |
| `__SECONDARY_SAFETY_EXPRESSION__` | `criteria[1].expression` | Safe-side criterion | `value <= 280.0` |
| `__SECONDARY_LIMIT__` | `criteria[1].rationale` | Limit value | `280.0` |
| `__TERTIARY_SAFETY_SIGNAL_ID__` | `inputs[2].source_ref`, lineage | Third safety signal ID | `sig-rx04-flow-kgh` |
| `__TERTIARY_UNIT__` | `inputs[2].unit` | Engineering unit | `kg/h` |
| `__TERTIARY_SIGNAL_NAME__` | criterion name | Signal display name | `Feed Flow Rate` |
| `__TERTIARY_SIGNAL_DESCRIPTION__` | `inputs[2].description` | What it measures | `Reactor feed flow rate` |
| `__TERTIARY_SAFETY_EXPRESSION__` | `criteria[2].expression` | Safe-side criterion | `value <= 5000.0` |
| `__TERTIARY_LIMIT__` | `criteria[2].rationale` | Limit value | `5000.0` |


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 02 — Safety Interlock
# ============================================================
# Pattern: Physical measurements breach hard limits → mandatory
# action regardless of model confidence. No ML model in the loop.
#
# Every criterion is a HARD_BLOCK. Proceed_threshold is very high
# (0.95+) because all signals must be within limits to stay operational.
# A single failure drives ABORT via abort_conditions.
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__ASSET_TYPE__ Safety Interlock Decision"
description: >
  Evaluates __N__ physical safety limits on __ASSET_ID__. All measurements
  must remain within safe operating bounds. Any single breach drives ABORT.
  No AI model is in the evaluation path — decisions are based on raw measurements only.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: SIGNAL_THRESHOLD
  source: "__PRIMARY_SAFETY_SIGNAL_ID__"
    # The signal whose breach is most likely to trigger this decision.
    # DMFR subscribes to this topic. Other signals are evaluated as criteria.
  condition: "__PRIMARY_TRIGGER_EXPRESSION__"
    # e.g. "value >= 18.5"  (pressure at 95% of relief setpoint)
    # e.g. "value >= 90.0"  (temperature at 95% of critical limit)
  debounce: "PT15S"
    # Short debounce for safety decisions — physical conditions can change fast.
    # Typical: PT10S–PT30S. Do not use longer debounce for safety interlocks.

inputs:
  - name: primary_measurement
    source_type: DATA_MODEL
    source_ref: "__PRIMARY_SAFETY_SIGNAL_ID__"
    unit: "__PRIMARY_UNIT__"
    description: "__PRIMARY_SIGNAL_DESCRIPTION__"

  - name: secondary_measurement
    source_type: DATA_MODEL
    source_ref: "__SECONDARY_SAFETY_SIGNAL_ID__"
    unit: "__SECONDARY_UNIT__"
    description: "__SECONDARY_SIGNAL_DESCRIPTION__"

  - name: tertiary_measurement
    source_type: DATA_MODEL
    source_ref: "__TERTIARY_SAFETY_SIGNAL_ID__"
    unit: "__TERTIARY_UNIT__"
    description: "__TERTIARY_SIGNAL_DESCRIPTION__"

# ── Criteria ─────────────────────────────────────────────────────────────────
# Weight allocation rationale:
#   All criteria are HARD_BLOCK. Weights still sum to 1.0 but their relative
#   magnitudes are less significant here — any failure drives ABORT.
#   Weights reflect relative diagnostic importance for the rationale record.
#
# IMPORTANT: Do not change on_fail from HARD_BLOCK for any safety criterion.
# Changing to REDUCE_CONFIDENCE means a limit breach could result in PROCEED.

criteria:
  - id: "c1_primary_safety_limit"
    name: "__PRIMARY_SIGNAL_NAME__ — Safety Limit"
    input_ref: primary_measurement
    expression: "__PRIMARY_SAFETY_EXPRESSION__"
      # Safe-side expression e.g. "value <= 19.0" (pressure below relief setpoint)
    weight: 0.45
    rationale: "__PRIMARY_SIGNAL_NAME__ is {value} __PRIMARY_UNIT__ (safety limit: __PRIMARY_LIMIT__)"
    on_fail: HARD_BLOCK

  - id: "c2_secondary_safety_limit"
    name: "__SECONDARY_SIGNAL_NAME__ — Safety Limit"
    input_ref: secondary_measurement
    expression: "__SECONDARY_SAFETY_EXPRESSION__"
    weight: 0.35
    rationale: "__SECONDARY_SIGNAL_NAME__ is {value} __SECONDARY_UNIT__ (safety limit: __SECONDARY_LIMIT__)"
    on_fail: HARD_BLOCK

  - id: "c3_tertiary_safety_limit"
    name: "__TERTIARY_SIGNAL_NAME__ — Safety Limit"
    input_ref: tertiary_measurement
    expression: "__TERTIARY_SAFETY_EXPRESSION__"
    weight: 0.20
    rationale: "__TERTIARY_SIGNAL_NAME__ is {value} __TERTIARY_UNIT__ (safety limit: __TERTIARY_LIMIT__)"
    on_fail: HARD_BLOCK

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.95
    # Very high: all three signals must be within limits for PROCEED.
    # With HARD_BLOCK on all criteria, any failure → confidence = 0.0 → ABORT.
  hold_threshold: 0.70
    # Below 0.95 but above 0.70 is structurally unreachable with HARD_BLOCK —
    # included for DMFS conformance.
  abort_conditions:
    - "c1_primary_safety_limit"
    - "c2_secondary_safety_limit"
    - "c3_tertiary_safety_limit"
    # All three are abort conditions. Any single breach → ABORT.

escalation:
  threshold_escalation:
    enabled: true
    below: 0.85
      # Catches any partial confidence scenario (structurally rare with HARD_BLOCK).
  criteria_escalation:
    enabled: false
      # All criteria are HARD_BLOCK — failures drive ABORT, not escalation.
      # Enable only if you add a diagnostic criterion that should escalate.
    rules: []
  escalation_target: HUMAN_QUEUE
  timeout: "__ESCALATION_TIMEOUT__"
    # e.g. "PT5M" — keep short for safety decisions.
  fallback_verdict: ABORT
    # If no human responds: ABORT. For safety interlocks, inaction is more
    # dangerous than stopping. This is the rare case where ABORT is the right fallback.

lineage:
  data_sources:
    - "__PRIMARY_SAFETY_SIGNAL_ID__"
    - "__SECONDARY_SAFETY_SIGNAL_ID__"
    - "__TERTIARY_SAFETY_SIGNAL_ID__"
  model_refs: []
    # No model references — this decision is purely measurement-based.
  capture_mode: FULL
    # Always FULL for safety interlocks. Never reduce for storage reasons.
  storage_target: both
  retention: "__RETENTION_PERIOD__"
    # Minimum P3650D (10 years) for IEC 61511 contexts.

ttl: "PT90S"
  # Short TTL: safety conditions can deteriorate quickly.
  # Downstream DUs must re-evaluate frequently.

tags:
  asset: "__ASSET_ID__"
  site: "__SITE_NAME__"
  system: "__SYSTEM_NAME__"
  owner: "__OWNER_EMAIL__"
  criticality: HIGH
    # Safety interlocks are always HIGH criticality. Do not change.
  regulatory: "__REGULATORY_STANDARD__"
    # e.g. "IEC 61511" for process safety, "ISO 13849" for machinery safety

```

---

## Test contexts

These contexts demonstrate the pattern's verdict paths. Use them with `dmf-resolve` after instantiating the template:

```bash
dmf-resolve my-decision.dmf.yaml \
  --context library/templates/02-safety-interlock/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`abort-primary.json`](https://github.com/your-org/dmf/blob/main/library/templates/02-safety-interlock/contexts/abort-primary.json) | `ABORT` | ABORT: primary measurement breaches hard limit. HARD_BLOCK + abort_condition fires. |
| [`abort-secondary.json`](https://github.com/your-org/dmf/blob/main/library/templates/02-safety-interlock/contexts/abort-secondary.json) | `ABORT` | ABORT: secondary measurement breaches limit independently of primary. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/02-safety-interlock/contexts/proceed.json) | `PROCEED` | PROCEED: all three measurements within safety limits. |

---

← [01 · Anomaly → Action](./01-anomaly-action.md) · [03 · Predictive Maintenance](./03-predictive-maintenance.md) →
