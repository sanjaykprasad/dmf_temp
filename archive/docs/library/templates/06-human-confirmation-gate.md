# 06 · Human Confirmation Gate

> Any trigger, proceed_threshold=1.01, always ESCALATE by design

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/06-human-confirmation-gate/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/06-human-confirmation-gate){ .md-button }

---

# Template 06 — Human Confirmation Gate

**Pattern:** Every activation routes to a human. The decision provides structured context and routing, not an autonomous verdict.

**Compatible with:** DMFL v0.1+

---

## The unreachable threshold

`proceed_threshold: 1.01` is intentional and correct. The maximum possible weighted confidence is 1.0. Setting the threshold to 1.01 makes PROCEED structurally unreachable — the decision can never autonomously proceed regardless of how many criteria pass.

Combined with `threshold_escalation.below: 0.99`, every activation results in ESCALATE. The criteria inform *why* (rationale) and *to whom* (routing via criteria_escalation on the severity criterion), not *whether* to escalate.

---

## When to use

Use when regulatory requirements, site policy, or consequence severity make autonomous action unacceptable for this specific decision type, but you still want:
- Structured, traceable routing rather than an ad-hoc notification
- Full DMF audit trail with rationale captured per activation
- Lineage from the triggering signal or model to the escalation record
- Consistent escalation target enforcement

**Do not use** when autonomous action is acceptable at any confidence level — use template 01, 02, or 04 instead.

---

## Severity routing

In v0.1, both `HUMAN_QUEUE` and `DUAL_APPROVAL` cannot be dynamically selected per activation. Set `escalation_target` to the appropriate level for your decision:

- `HUMAN_QUEUE`: any single operator can confirm
- `DUAL_APPROVAL`: two independent operator confirmations required

If you need to route low-severity to HUMAN_QUEUE and high-severity to DUAL_APPROVAL, create two separate Decision Units — one for each severity band with different trigger conditions.

---

## Placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__DECISION_NAME__` | `name` | What decision this routes | `Valve Override`, `Emergency Isolation` |
| `__DECISION_TYPE__` | `description` | Type of decision being gated | `valve override`, `load shed` |
| `__TRIGGER_TYPE__` | `event_trigger.type` | What activates the gate | `SIGNAL_THRESHOLD`, `EXTERNAL` |
| `__TRIGGER_SOURCE__` | `event_trigger.source` | Signal or topic ID | `sig-manual-override-request` |
| `__TRIGGER_CONDITION__` | `event_trigger.condition` | Activation condition | `value == 1` |
| `__SOURCE_TYPE__` | `inputs[*].source_type` | Input source layer | `DATA_MODEL`, `AI_MODEL_OUTPUT` |
| `__PRIMARY_SOURCE_REF__` | `inputs[0].source_ref` | Primary input signal ID | `sig-isolation-valve-state` |
| `__PRIMARY_UNIT__` | `inputs[0].unit` | Engineering unit | `bool`, `bar`, `degC` |
| `__PRIMARY_INDICATOR_DESCRIPTION__` | `inputs[0].description` | What the primary input measures | `Current valve isolation state` |
| `__SEVERITY_SOURCE_REF__` | `inputs[1].source_ref` | Severity indicator signal ID | `sig-alarm-severity-level` |
| `__CONTEXT_SIGNAL_ID__` | `inputs[2].source_ref`, lineage | Contextual signal ID | `sig-process-pressure-bar` |
| `__PRIMARY_CONDITION_EXPRESSION__` | `criteria[0].expression` | Primary evaluation | `value == 1` |
| `__PRIMARY_CONDITION_DESCRIPTION__` | `criteria[0].rationale` | Description for rationale | `isolation request active` |
| `__HIGH_SEVERITY_EXPRESSION__` | `criteria[1].expression` | High severity threshold | `value >= 3` |
| `__HIGH_SEVERITY_DESCRIPTION__` | `criteria[1].rationale` | Severity description | `severity level 3 or above` |
| `__CONTEXT_EXPRESSION__` | `criteria[2].expression` | Context evaluation | `value >= 15.0` |
| `__CONTEXT_DESCRIPTION__` | `criteria[2].rationale` | Context description | `process pressure elevated` |


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 06 — Human Confirmation Gate
# ============================================================
# Pattern: Every activation must go to a human. The decision
# routes it with context and rationale — it does not approve it.
# All criteria feed escalation routing, not autonomous verdicts.
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__DECISION_NAME__ Human Confirmation Gate"
description: >
  Routes __ASSET_ID__ __DECISION_TYPE__ decisions to human operators for
  confirmation. Every activation results in ESCALATE. Criteria determine
  routing severity and provide structured rationale for the operator.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: "__TRIGGER_TYPE__"
    # SIGNAL_THRESHOLD, MODEL_OUTPUT, or EXTERNAL depending on what initiates review
  source: "__TRIGGER_SOURCE__"
  condition: "__TRIGGER_CONDITION__"
  debounce: "__DEBOUNCE_DURATION__"

inputs:
  - name: primary_indicator
    source_type: "__SOURCE_TYPE__"
    source_ref: "__PRIMARY_SOURCE_REF__"
    unit: "__PRIMARY_UNIT__"
    description: "__PRIMARY_INDICATOR_DESCRIPTION__"

  - name: severity_indicator
    source_type: "__SOURCE_TYPE__"
    source_ref: "__SEVERITY_SOURCE_REF__"
    description: "Severity level indicator for escalation routing"

  - name: context_signal
    source_type: DATA_MODEL
    source_ref: "__CONTEXT_SIGNAL_ID__"
    description: "Contextual information for operator decision support"

# Criteria here inform routing and rationale, not autonomous verdicts.
# All use REDUCE_CONFIDENCE — the VerdictPolicy ensures ESCALATE is always reached.
# High severity condition routes to DUAL_APPROVAL via criteria_escalation.

criteria:
  - id: "c1_primary_condition"
    name: "Primary Condition Assessment"
    input_ref: primary_indicator
    expression: "__PRIMARY_CONDITION_EXPRESSION__"
    weight: 0.50
    rationale: "Primary indicator is {value} __PRIMARY_UNIT__ (__PRIMARY_CONDITION_DESCRIPTION__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c2_severity_high"
    name: "High Severity Flag"
    input_ref: severity_indicator
    expression: "__HIGH_SEVERITY_EXPRESSION__"
      # e.g. "value >= 3" for severity level 3+ on a 1-5 scale
    weight: 0.30
    rationale: "Severity indicator is {value} (__HIGH_SEVERITY_DESCRIPTION__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c3_context"
    name: "Contextual Condition"
    input_ref: context_signal
    expression: "__CONTEXT_EXPRESSION__"
    weight: 0.20
    rationale: "Context signal is {value} (__CONTEXT_DESCRIPTION__)"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 1.01
    # Unreachable: ensures the decision NEVER reaches PROCEED autonomously.
    # Maximum possible confidence is 1.0, so 1.01 forces HOLD or ESCALATE always.
  hold_threshold: 0.80
    # Only reached if all criteria pass (rare — means low severity, low urgency).
    # Even then, threshold_escalation.below=0.99 catches it and escalates.
  abort_conditions: []

escalation:
  threshold_escalation:
    enabled: true
    below: 0.99
      # Catches everything below the unreachable proceed_threshold.
      # Effectively: always escalate.
  criteria_escalation:
    enabled: true
    rules:
      - criterion_id: "c2_severity_high"
        on_state: PASS
          # PASS escalation: high severity PASSING means it IS high severity.
          # Routes to DUAL_APPROVAL instead of HUMAN_QUEUE.
  escalation_target: HUMAN_QUEUE
    # Default routing. Overridden to DUAL_APPROVAL for high-severity activations
    # via criteria_escalation on c2_severity_high.
    # Note: DMFR v0.1 does not support per-rule targets — both routes go to HUMAN_QUEUE.
    # Change to DUAL_APPROVAL here if all activations require dual approval.
  timeout: "__ESCALATION_TIMEOUT__"
    # Keep short: the operator needs to respond before the operational window closes.
  fallback_verdict: HOLD
    # If no operator responds: HOLD. Never ABORT for a confirmation gate —
    # the operator's non-response should not trigger an autonomous action.

lineage:
  data_sources:
    - "__PRIMARY_SOURCE_REF__"
    - "__CONTEXT_SIGNAL_ID__"
  model_refs: []
  capture_mode: FULL
  storage_target: both
  retention: "__RETENTION_PERIOD__"

ttl: "__TTL__"
  # Short: the context of a human confirmation request expires quickly.
  # e.g. "PT15M" — if the operator doesn't confirm within 15 min, situation may have changed.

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
  --context library/templates/06-human-confirmation-gate/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`escalate.json`](https://github.com/your-org/dmf/blob/main/library/templates/06-human-confirmation-gate/contexts/escalate.json) | `ESCALATE` | ESCALATE: all activations produce ESCALATE (high severity routes to DUAL_APPROVAL via criteria_escalation). |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/06-human-confirmation-gate/contexts/proceed.json) | `ESCALATE` | ESCALATE: all activations of this template produce ESCALATE by design (low severity). |

---

← [05 · Instrument Validity](./05-instrument-validity.md) · [07 · Scheduled Assessment](./07-scheduled-assessment.md) →
