# 01 · Anomaly → Action

> MODEL_OUTPUT trigger, AI score + physical corroboration, HARD_BLOCK safety stop

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/01-anomaly-action/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/01-anomaly-action){ .md-button }

---

# Template 01 — Anomaly → Action

**Pattern:** AI model scores equipment health → score crossing a threshold drives a shutdown, alert, or hold decision.

**Compatible with:** DMFL v0.1+

---

## When to use this template

Use this template when you have a trained health or anomaly model whose output score should drive an operational action, and you want to corroborate that score with direct sensor readings before acting.

The pattern is appropriate when:
- An ML model produces a continuous score in [0.0, 1.0] representing health or anomaly severity
- You have 2–4 physical sensor readings that should corroborate the model's conclusion
- At least one physical signal has a hard safety limit above which action is mandatory regardless of confidence
- Autonomous action is acceptable when confidence is high; human confirmation is needed when confidence is borderline

**Do not use this template when:**
- The model is not involved — use `02-safety-interlock` for pure physical limit decisions
- Every activation must involve a human — use `06-human-confirmation-gate`
- The decision depends on a verdict from another Decision Unit — use `08-cascade-decision`

---

## Placeholder reference

Every `__PLACEHOLDER__` in `template.dmf.yaml` must be replaced before use.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__DU_UUID__` | `id` | UUID v4 — globally unique | `uuidgen` output |
| `__ASSET_TYPE__` | `name` | Equipment type for the name | `Pump-12A`, `Compressor C-01` |
| `__ASSET_ID__` | `description`, `tags.asset` | Asset identifier | `PUMP-12A`, `COMP-C01` |
| `__MODEL_ID__` | `event_trigger.source`, `inputs[0].source_ref`, `lineage.model_refs[0].id` | Model registry ID | `mdl-pump-health-v2` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version at DU definition time | `2.1.0` |
| `__MODEL_OUTPUT_FIELD__` | `inputs[0].field` | Dot-path to score in model output | `predictions.anomaly_score` |
| `__TRIGGER_CONFIDENCE_THRESHOLD__` | `event_trigger.condition` | Min model confidence to activate | `0.70` |
| `__DEBOUNCE_DURATION__` | `event_trigger.debounce` | ISO 8601 duration | `PT2M` |
| `__SIGNAL_1_ID__` | `inputs[1].source_ref`, `lineage.data_sources[0]` | Signal/tag ID | `sig-pump-12a-bearing-temp` |
| `__SIGNAL_1_UNIT__` | `inputs[1].unit` | Engineering unit | `degC` |
| `__SIGNAL_1_NAME__` | `criteria[1].name`, `criteria[1].rationale` | Signal display name | `Bearing Temperature` |
| `__SIGNAL_1_DESCRIPTION__` | `inputs[1].description` | What it measures | `Drive-end bearing temperature` |
| `__SIGNAL_1_EXPRESSION__` | `criteria[1].expression` | Criterion expression | `value <= 95.0` |
| `__THRESHOLD_SIGNAL_1__` | `criteria[1].rationale` | Threshold value for rationale text | `95.0` |
| `__SIGNAL_2_ID__` | `inputs[2].source_ref`, `lineage.data_sources[1]` | Second signal ID | `sig-pump-12a-vibration` |
| `__SIGNAL_2_UNIT__` | `inputs[2].unit` | Engineering unit | `mm/s` |
| `__SIGNAL_2_NAME__` | `criteria[2].name`, `criteria[2].rationale` | Signal display name | `Vibration RMS` |
| `__SIGNAL_2_DESCRIPTION__` | `inputs[2].description` | What it measures | `Drive-end RMS vibration` |
| `__SIGNAL_2_EXPRESSION__` | `criteria[2].expression` | Criterion expression | `value >= 7.1` |
| `__THRESHOLD_SIGNAL_2__` | `criteria[2].rationale` | Threshold value | `7.1` |
| `__SIGNAL_3_ID__` | `inputs[3].source_ref`, `lineage.data_sources[2]` | Third signal ID | `sig-pump-12a-oil-pressure` |
| `__SIGNAL_3_UNIT__` | `inputs[3].unit` | Engineering unit | `bar` |
| `__SIGNAL_3_NAME__` | `criteria[3].name`, `criteria[3].rationale` | Signal display name | `Oil Pressure` |
| `__SIGNAL_3_DESCRIPTION__` | `inputs[3].description` | What it measures | `Lube oil supply pressure` |
| `__SIGNAL_3_EXPRESSION__` | `criteria[3].expression` | Criterion expression | `value >= 1.8` |
| `__THRESHOLD_SIGNAL_3__` | `criteria[3].rationale` | Threshold value | `1.8` |
| `__THRESHOLD_ANOMALY_SCORE__` | `criteria[0].expression`, `criteria[0].rationale` | Anomaly score threshold | `0.80` |
| `__PROCEED_THRESHOLD__` | `verdict_policy.proceed_threshold` | Min confidence for PROCEED | `0.80` |
| `__HOLD_THRESHOLD__` | `verdict_policy.hold_threshold` | Min confidence for HOLD | `0.55` |
| `__ESCALATION_CONFIDENCE_THRESHOLD__` | `escalation.threshold_escalation.below` | Confidence below which to escalate | `0.65` |
| `__ESCALATION_TIMEOUT__` | `escalation.timeout` | Max wait for human response | `PT10M` |
| `__RETENTION_PERIOD__` | `lineage.retention` | Lineage retention window | `P365D` |
| `__TTL__` | `ttl` | Verdict validity window | `PT5M` |
| `__SITE_NAME__` | `tags.site` | Facility name | `Downstream-Processing-Unit-4` |
| `__SYSTEM_NAME__` | `tags.system` | Subsystem | `Gas-Compression-Train-1` |
| `__OWNER_EMAIL__` | `tags.owner` | Responsible team | `rotating-equipment@ops` |
| `__CRITICALITY__` | `tags.criticality` | HIGH / MEDIUM / LOW | `HIGH` |
| `__REGULATORY_STANDARD__` | `tags.regulatory` | Applicable standard | `ISO 13849` |

---

## Adaptation guide

### Safe to change
- All threshold values — adjust to match your asset's operational envelope
- Debounce and TTL — adjust to match signal dynamics
- `escalation_target` — change to `DUAL_APPROVAL` for higher-consequence decisions
- `capture_mode` — change to `SUMMARY` if edge storage is constrained
- Adding a fourth physical signal — add `c5` with weight drawn from `c3`/`c4`
- `fallback_verdict` — change to `ABORT` if inaction during timeout is more dangerous than stopping

### Think carefully before changing
- `c2` `on_fail: HARD_BLOCK` — this is the physical safety stop. Changing to `REDUCE_CONFIDENCE` means the system could PROCEED even when the hard limit is breached
- `c4` `on_fail: ESCALATE` — this routes ambiguous failures to a human. Changing to `REDUCE_CONFIDENCE` means low oil pressure (or equivalent) could result in autonomous action

### Do not change without a new template
- The fundamental pattern: model score + physical corroboration + hard stop
- Using a non-MODEL_OUTPUT trigger — different trigger types are different patterns
- Removing the HARD_BLOCK criterion entirely — see `03-predictive-maintenance` for a pattern without hard stops

---

## Weight guidance

The default weights (0.45 / 0.30 / 0.15 / 0.10) assume the AI model is well-validated for this asset class and the physical signals are secondary corroboration.

Adjust when:
- **Model is less mature:** reduce c1 to 0.30–0.35, redistribute to c2/c3
- **Physical limit is the primary concern:** increase c2 to 0.40–0.45, reduce c1
- **Four signals of equal importance:** use 0.30 / 0.25 / 0.25 / 0.20
- **Only two signals available:** use 0.55 / 0.45 or 0.60 / 0.40

All weights must sum to 1.0 (±0.001). Run `dmf-validate` after any weight change.

---

## Known instantiations

- `library/examples/compressor-shutdown.dmf.yaml` — Gas Compressor C-01, rotating equipment context


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 01 — Anomaly → Action
# ============================================================
# Pattern: AI model scores equipment health → score crossing
# a threshold drives a shutdown, alert, or hold decision.
#
# Replace every __PLACEHOLDER__ before use.
# Run: grep '__' your-decision.dmf.yaml   (should return nothing)
# Validate: dmf-validate your-decision.dmf.yaml
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
  # Replace with: uuidgen  (e.g. "a1b2c3d4-e5f6-7890-abcd-ef1234567890")

version: "0.1.0"
  # Start here. Increment per docs/versioning.md as you adapt.

name: "__ASSET_TYPE__ Anomaly Shutdown Decision"
  # Replace __ASSET_TYPE__ with e.g. "Pump-12A" or "Compressor C-01"

description: >
  Evaluates AI-scored health for __ASSET_ID__ against anomaly severity,
  __SIGNAL_2_NAME__, and __SIGNAL_3_NAME__ criteria to determine
  whether to initiate shutdown, hold for monitoring, or escalate to operator.
  # Replace the __PLACEHOLDERS__ with your signal descriptions.

domain: INDUSTRIAL_OT
layer: DECISION

# ── Trigger ──────────────────────────────────────────────────────────────────
# Activates when the health model produces output with sufficient confidence.
# The debounce prevents re-triggering during transient spikes.

event_trigger:
  type: MODEL_OUTPUT
  source: "__MODEL_ID__"
    # Replace with: your model's registered ID e.g. "mdl-pump-health-v2"
  condition: "confidence >= __TRIGGER_CONFIDENCE_THRESHOLD__"
    # Replace with: minimum model confidence to activate (typical: 0.70–0.80)
    # Lower = more activations but with less certain model outputs.
    # Higher = fewer activations; model must be very confident before decision fires.
  debounce: "__DEBOUNCE_DURATION__"
    # Replace with: ISO 8601 duration e.g. "PT2M" (2 minutes)
    # Typical: PT1M–PT5M for rotating equipment. PT30S for fast-changing processes.

# ── Inputs ───────────────────────────────────────────────────────────────────
# Four inputs: the model's anomaly score plus three corroborating signals.
# Adjust count to match your available signals. Weights must always sum to 1.0.

inputs:
  - name: anomaly_score
    source_type: AI_MODEL_OUTPUT
    source_ref: "__MODEL_ID__"
    field: "__MODEL_OUTPUT_FIELD__"
      # Replace with: dot-path to the score field e.g. "predictions.anomaly_score"
    description: "Composite anomaly score from health model [0.0=healthy, 1.0=critical]"

  - name: primary_signal
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_1_ID__"
      # Replace with: signal/tag ID e.g. "sig-pump-12a-bearing-temp"
    unit: "__SIGNAL_1_UNIT__"
      # Replace with: engineering unit e.g. "degC", "bar", "mm/s", "rpm"
    description: "__SIGNAL_1_DESCRIPTION__"
      # Replace with: what this signal measures

  - name: secondary_signal
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_2_ID__"
    unit: "__SIGNAL_2_UNIT__"
    description: "__SIGNAL_2_DESCRIPTION__"

  - name: tertiary_signal
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_3_ID__"
    unit: "__SIGNAL_3_UNIT__"
    description: "__SIGNAL_3_DESCRIPTION__"

# ── Criteria ─────────────────────────────────────────────────────────────────
# Weight allocation rationale:
#   c1 (0.45): AI model is the primary diagnostic source. Highest weight.
#   c2 (0.30): Primary physical signal — the safety-critical hard limit.
#              HARD_BLOCK ensures no autonomous action above the critical limit.
#   c3 (0.15): Secondary physical corroboration.
#   c4 (0.10): Tertiary indicator. Escalates on failure rather than blocking
#              because the cause may be ambiguous (supply issue vs. leak).
#
# Rebalancing guidance:
#   - Reduce c1 weight if model confidence in this asset class is lower.
#   - Increase c2 weight if the physical limit is the primary safety concern.
#   - Add a c5 (weight 0.05–0.10) for a fourth signal by reducing c3/c4 proportionally.

criteria:
  - id: "c1_model_anomaly_score"
    name: "AI Anomaly Score Threshold"
    input_ref: anomaly_score
    expression: "value >= __THRESHOLD_ANOMALY_SCORE__"
      # Replace with: anomaly score threshold e.g. "value >= 0.80"
      # Typical: 0.75–0.90. Lower = more sensitive; higher = fewer false positives.
    weight: 0.45
    rationale: "AI model anomaly score is {value} (threshold: __THRESHOLD_ANOMALY_SCORE__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c2_primary_signal_limit"
    name: "__SIGNAL_1_NAME__ — Critical Limit"
    input_ref: primary_signal
    expression: "__SIGNAL_1_EXPRESSION__"
      # Replace with: safe-side expression e.g. "value <= 95.0" (temp must be at or below limit)
      # or "value >= 1.8" (pressure must be at or above minimum)
    weight: 0.30
    rationale: "__SIGNAL_1_NAME__ is {value} __SIGNAL_1_UNIT__ (critical limit: __THRESHOLD_SIGNAL_1__)"
    on_fail: HARD_BLOCK
      # HARD_BLOCK: forces HOLD verdict regardless of other criteria.
      # Combined with abort_conditions below: forces ABORT when this criterion fails.
      # Use for hard physical safety limits where autonomous action is unacceptable above the limit.

  - id: "c3_secondary_signal"
    name: "__SIGNAL_2_NAME__ — Alert Band"
    input_ref: secondary_signal
    expression: "__SIGNAL_2_EXPRESSION__"
    weight: 0.15
    rationale: "__SIGNAL_2_NAME__ is {value} __SIGNAL_2_UNIT__ (alert threshold: __THRESHOLD_SIGNAL_2__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c4_tertiary_signal"
    name: "__SIGNAL_3_NAME__ — Low Limit"
    input_ref: tertiary_signal
    expression: "__SIGNAL_3_EXPRESSION__"
    weight: 0.10
    rationale: "__SIGNAL_3_NAME__ is {value} __SIGNAL_3_UNIT__ (minimum: __THRESHOLD_SIGNAL_3__)"
    on_fail: ESCALATE
      # ESCALATE: routes to human when this criterion fails.
      # Appropriate for signals where failure has an ambiguous cause — human confirms before action.

# ── Verdict policy ───────────────────────────────────────────────────────────
# PROCEED = initiate the configured action (shutdown, alert, valve close, etc.)
# HOLD    = continue monitoring at elevated alert state; no action taken
# ESCALATE= confidence too low or escalation condition met; route to operator
# ABORT   = c2_primary_signal_limit failed; emergency stop

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: __PROCEED_THRESHOLD__
    # Replace with: minimum confidence for autonomous action (typical: 0.80–0.90)
    # Higher threshold = more conservative. Increases HOLD frequency.
  hold_threshold: __HOLD_THRESHOLD__
    # Replace with: minimum confidence for HOLD (typical: 0.50–0.65)
    # Must be less than proceed_threshold.
    # Below this value → ESCALATE.
  abort_conditions:
    - "c2_primary_signal_limit"
      # c2 HARD_BLOCK + abort_conditions = ABORT when the physical safety limit is breached.
      # Remove abort_conditions entry if you want HOLD rather than ABORT on c2 failure.

# ── Escalation ───────────────────────────────────────────────────────────────

escalation:
  threshold_escalation:
    enabled: true
    below: __ESCALATION_CONFIDENCE_THRESHOLD__
      # Replace with: confidence below which to escalate (typical: 0.60–0.70)
      # Must be <= proceed_threshold.

  criteria_escalation:
    enabled: true
    rules:
      - criterion_id: "c4_tertiary_signal"
        on_state: FAIL
        # c4 failure routes to human because the cause is ambiguous.
        # Remove this rule if c4 failure should only REDUCE_CONFIDENCE, not escalate.

  escalation_target: HUMAN_QUEUE
    # HUMAN_QUEUE: single operator review.
    # Change to DUAL_APPROVAL for high-consequence decisions requiring two confirmations.

  timeout: "__ESCALATION_TIMEOUT__"
    # Replace with: maximum wait for human response e.g. "PT10M" (10 minutes)
    # Consider: how fast does the physical situation evolve? Set timeout shorter
    # than the time it takes for the situation to become critical.

  fallback_verdict: HOLD
    # If no operator responds within timeout: HOLD (safe default — do nothing).
    # Change to ABORT only if inaction is more dangerous than stopping.

# ── Lineage ──────────────────────────────────────────────────────────────────

lineage:
  data_sources:
    - "__SIGNAL_1_ID__"
    - "__SIGNAL_2_ID__"
    - "__SIGNAL_3_ID__"
  model_refs:
    - id: "__MODEL_ID__"
      version: "__MODEL_VERSION__"
        # Replace with: model version at time of DU definition e.g. "2.1.0"
        # Update this when you retrain or update the model.
  capture_mode: FULL
    # FULL: complete input snapshot per verdict. Required for safety-critical decisions.
    # Change to SUMMARY if edge storage is constrained and full capture is not required.
  storage_target: both
    # both: local edge store + cloud sync.
    # Change to edge-local if no cloud connectivity.
  retention: "__RETENTION_PERIOD__"
    # Replace with: ISO 8601 duration e.g. "P365D" (1 year), "P730D" (2 years)
    # Consider regulatory requirements for your domain.

# ── Runtime ──────────────────────────────────────────────────────────────────

ttl: "__TTL__"
  # Replace with: how long the verdict remains valid e.g. "PT5M" (5 minutes)
  # Typical: 2–10× the debounce period.
  # After TTL expires, downstream DUs should not act on this verdict.

tags:
  asset: "__ASSET_ID__"
  site: "__SITE_NAME__"
  system: "__SYSTEM_NAME__"
  owner: "__OWNER_EMAIL__"
  criticality: "__CRITICALITY__"
    # Replace with: HIGH, MEDIUM, or LOW
  regulatory: "__REGULATORY_STANDARD__"
    # Replace with: applicable standard e.g. "ISO 13849", "IEC 61511", or omit if none

```

---

## Test contexts

These contexts demonstrate the pattern's verdict paths. Use them with `dmf-resolve` after instantiating the template:

```bash
dmf-resolve my-decision.dmf.yaml \
  --context library/templates/01-anomaly-action/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`abort.json`](https://github.com/your-org/dmf/blob/main/library/templates/01-anomaly-action/contexts/abort.json) | `ABORT` | ABORT scenario: primary signal breaches hard limit. HARD_BLOCK fires on c2 which is also abort_condition. |
| [`escalate.json`](https://github.com/your-org/dmf/blob/main/library/templates/01-anomaly-action/contexts/escalate.json) | `ESCALATE` | ESCALATE scenario: anomaly score and secondary signal fail. Confidence drops below threshold. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/01-anomaly-action/contexts/proceed.json) | `PROCEED` | PROCEED scenario: all four criteria pass. Anomaly score high, signals within limits. |

---

[02 · Safety Interlock](./02-safety-interlock.md) →
