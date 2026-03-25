# DMFL — Decision Modeling Framework Language

DMFL is the authoring language of DMF. It is a declarative, human-readable language for expressing Decision Unit definitions.

A DMFL document describes **what a decision is**. It does not describe how to execute it — that is the responsibility of [DMFR](../dmfr/index.md) guided by [DMFS](../dmfs/index.md).

---

## Design principles

**Declarative, not imperative.** DMFL describes what a decision should evaluate, not how to evaluate it. There are no loops, no side effects, no execution logic.

**Human-readable.** A domain engineer or safety engineer should be able to read and reason about a DMFL file without deep programming knowledge.

**Runtime-agnostic.** A DMFL file is a portable artifact. Any DMFS-conformant runtime can execute it.

**Versionable.** DMFL files are first-class versioned artifacts — diffable, auditable, and managed like source code.

**Layered.** DMFL enforces the Three Layers contract. Every Decision Unit must declare `layer: DECISION`.

---

## File format

DMFL uses YAML as its serialization format in v0.1. The canonical file extension is `.dmf.yaml`.

```yaml
dmf_version: "0.1"
id: "<uuid-v4>"
version: "0.1.0"
name: "<string>"
domain: INDUSTRIAL_OT
layer: DECISION          # always DECISION

event_trigger: { ... }
inputs: [ ... ]
criteria: [ ... ]        # weights must sum to 1.0
verdict_policy: { ... }
escalation: { ... }
lineage: { ... }
ttl: <duration>
tags: { ... }
```

---

## In this section

- [Core Constructs](./constructs.md) — Decision Unit, EventSpec, Criteria, VerdictPolicy, EscalationPolicy, LineageSpec
- [Schema Reference](./schema-reference.md) — complete field reference
- [Expression Language](./expression-language.md) — criterion expressions, v0.1 and planned v0.2

---

## Quick example

```yaml
dmf_version: "0.1"
id: "3f8a1c2d-4e5b-6789-abcd-ef0123456701"
version: "1.0.0"
name: "Compressor Anomaly Shutdown Decision"
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: MODEL_OUTPUT
  source: "mdl-compressor-health-v3"
  condition: "confidence >= 0.70"
  debounce: "PT2M"

inputs:
  - name: anomaly_score
    source_type: AI_MODEL_OUTPUT
    source_ref: "mdl-compressor-health-v3"
    field: "predictions.anomaly_score"

criteria:
  - id: "c1_anomaly_severity"
    name: "AI Anomaly Score Threshold"
    input_ref: anomaly_score
    expression: "value >= 0.80"
    weight: 0.45
    rationale: "Anomaly score {value} exceeds threshold 0.80"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.80
  hold_threshold: 0.55

escalation:
  threshold_escalation:
    enabled: true
    below: 0.65
  escalation_target: HUMAN_QUEUE
  timeout: "PT8M"
  fallback_verdict: HOLD

lineage:
  model_refs:
    - id: "mdl-compressor-health-v3"
      version: "3.1.2"
  capture_mode: FULL
  storage_target: both

ttl: "PT3M"
```

See [examples/](../../examples/) for fully worked Decision Unit definitions.
