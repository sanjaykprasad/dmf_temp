# Core Constructs

---

## Decision Unit

The atomic element of DMFL. A Decision Unit (DU) is a complete, self-contained decision definition. Multiple DUs compose into a **Decision Graph** through `event_trigger` references.

A DU is not an executable function. It is a contract. DMFR interprets and executes it.

**Top-level fields:**

| Field | Type | Required | Description |
|---|---|---|---|
| `dmf_version` | string | ✓ | Framework schema version. Must be `"0.1"`. |
| `id` | UUID v4 | ✓ | Globally unique identifier. |
| `version` | semver | ✓ | This DU's version. See [versioning](../versioning.md). |
| `name` | string | ✓ | Human-readable name. |
| `description` | string | | Purpose and operating assumptions. |
| `domain` | enum | ✓ | `INDUSTRIAL_OT` \| `AI_ML_PIPELINE` \| `ENTERPRISE_IT` \| `CROSS_DOMAIN` |
| `layer` | enum | ✓ | Must always be `DECISION`. |
| `event_trigger` | EventSpec | ✓ | What activates this DU. |
| `inputs` | list | ✓ | Named input references. |
| `criteria` | list | ✓ | Weighted evaluators. Weights must sum to 1.0. |
| `verdict_policy` | VerdictPolicy | ✓ | How criteria combine into a verdict. |
| `escalation` | EscalationPolicy | ✓ | When and how to route to human-in-the-loop. |
| `lineage` | LineageSpec | ✓ | Provenance chain requirements. |
| `ttl` | duration | ✓ | Validity window for the produced verdict. |
| `tags` | map | | Arbitrary metadata: asset, site, owner, criticality. |

---

## EventSpec

Every Decision Unit is reactive. An `event_trigger` defines the condition that activates the DU.

```yaml
event_trigger:
  type: SIGNAL_THRESHOLD   # or MODEL_OUTPUT, SCHEDULE, EXTERNAL, COMPOSITE
  source: "sig-comp-01-bearing-temp"
  condition: "value >= 85.0"
  debounce: "PT30S"
```

**Trigger types:**

| Type | Activates when |
|---|---|
| `SIGNAL_THRESHOLD` | A raw signal crosses a threshold |
| `MODEL_OUTPUT` | An AI model produces an output meeting the condition |
| `SCHEDULE` | A time-based interval or cron expression fires |
| `EXTERNAL` | A message arrives on an external event bus topic |
| `COMPOSITE` | A combination of sub-triggers with `AND` / `OR` logic |

**Composite trigger example:**

```yaml
event_trigger:
  type: COMPOSITE
  logic: OR
  sub_triggers:
    - type: SIGNAL_THRESHOLD
      source: "sig-line-loading-pct"
      condition: "value >= 85.0"
    - type: MODEL_OUTPUT
      source: "mdl-fault-probability"
      condition: "predictions.fault_probability >= 0.60"
```

---

## Inputs

Named references to data or model outputs consumed by this DU. Criteria reference inputs by name.

```yaml
inputs:
  - name: anomaly_score
    source_type: AI_MODEL_OUTPUT
    source_ref: "mdl-compressor-health-v3"
    field: "predictions.anomaly_score"
    unit: ""
    description: "Composite anomaly score [0.0 = healthy, 1.0 = critical]"

  - name: bearing_temp_c
    source_type: DATA_MODEL
    source_ref: "sig-comp-01-bearing-temp"
    unit: "degC"
```

**`source_type` values:**

| Value | Origin |
|---|---|
| `DATA_MODEL` | Raw signal, sensor reading, or dataset field |
| `AI_MODEL_OUTPUT` | Inference output from an AI model |
| `DECISION_VERDICT` | Verdict from an upstream Decision Unit — enables DU composition |

---

## Criteria

Weighted evaluators. Each criterion evaluates one input and contributes to the aggregate confidence score.

!!! warning "Weight constraint"
    The sum of all `weight` values in a Decision Unit MUST equal `1.0` (±0.001 tolerance).

```yaml
criteria:
  - id: "c1_anomaly_severity"
    name: "AI Anomaly Score Threshold"
    input_ref: anomaly_score          # references an input by name
    expression: "value >= 0.80"
    weight: 0.45
    rationale: "Anomaly score {value} exceeds threshold 0.80"
    on_fail: REDUCE_CONFIDENCE

  - id: "c2_bearing_temp"
    name: "Bearing Temperature — Critical Limit"
    input_ref: bearing_temp_c
    expression: "value <= 95.0"
    weight: 0.30
    rationale: "Bearing temperature {value}°C at or below critical limit 95°C"
    on_fail: HARD_BLOCK
```

**`on_fail` behavior:**

| Value | Effect when expression evaluates to false |
|---|---|
| `REDUCE_CONFIDENCE` | Weighted contribution is 0. Aggregate confidence decreases. |
| `HARD_BLOCK` | Forces verdict to `HOLD`. Short-circuits remaining evaluation. |
| `ESCALATE` | Sets escalation flag. Verdict becomes `ESCALATE` regardless of confidence. |

---

## VerdictPolicy

Defines how criteria results combine into a final verdict.

```yaml
verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.80    # confidence >= 0.80 → PROCEED
  hold_threshold: 0.55       # confidence >= 0.55 → HOLD; below → ESCALATE
  abort_conditions:
    - "c2_bearing_temp"      # failure of this criterion → ABORT
```

**Verdict outcomes:**

| Verdict | Meaning |
|---|---|
| `PROCEED` | Confidence meets `proceed_threshold`. Take the configured action. |
| `HOLD` | Confidence between thresholds. Continue monitoring; do not act. |
| `ESCALATE` | Confidence below `hold_threshold`, or escalation conditions met. Route to human. |
| `ABORT` | An `abort_condition` criterion failed. Emergency stop. |

!!! note
    `proceed_threshold` MUST be greater than `hold_threshold`.

---

## EscalationPolicy

Declares when and how to route to human-in-the-loop. Both modes may be active simultaneously.

```yaml
escalation:
  threshold_escalation:         # escalate when confidence is too low
    enabled: true
    below: 0.65

  criteria_escalation:          # escalate when specific criteria trigger
    enabled: true
    rules:
      - criterion_id: "c4_oil_pressure"
        on_state: FAIL

  escalation_target: HUMAN_QUEUE
  timeout: "PT8M"
  fallback_verdict: HOLD        # if no human response in 8 min → HOLD
```

**Escalation targets:**

| Target | Behavior |
|---|---|
| `HUMAN_QUEUE` | Routes to a human review queue |
| `SUPERVISOR_AGENT` | Routes to a higher-level automated agent |
| `DUAL_APPROVAL` | Requires two independent human approvals |

!!! warning
    If `escalation_target` is `HUMAN_QUEUE` or `DUAL_APPROVAL`, `fallback_verdict` MUST be defined.

---

## LineageSpec

Every DU declares its provenance chain. Lineage is first-class in DMF — not an afterthought.

```yaml
lineage:
  data_sources:
    - "sig-comp-01-bearing-temp"
    - "sig-comp-01-vibration-rms"
  model_refs:
    - id: "mdl-compressor-health-v3"
      version: "3.1.2"
  capture_mode: FULL        # FULL | SUMMARY | HASH_ONLY
  storage_target: both      # edge-local | cloud | both
  retention: "P365D"
```

**Capture modes:**

| Mode | What is stored | Use case |
|---|---|---|
| `FULL` | Complete input snapshot + all criterion results + verdict | Cloud, compliance, safety-critical |
| `SUMMARY` | Criterion results + verdict (no raw values) | Cloud with storage constraints |
| `HASH_ONLY` | SHA-256 of inputs + verdict | Edge-constrained; tamper-evident |
