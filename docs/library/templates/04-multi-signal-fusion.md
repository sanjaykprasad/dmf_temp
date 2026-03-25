# 04 · Multi-Signal Fusion

> COMPOSITE OR trigger, equal weights, N-of-M consensus threshold

[:material-download: Download template](https://github.com/your-org/dmf/blob/main/library/templates/04-multi-signal-fusion/template.dmf.yaml){ .md-button } [:material-github: Browse on GitHub](https://github.com/your-org/dmf/tree/main/library/templates/04-multi-signal-fusion){ .md-button }

---

# Template 04 — Multi-Signal Fusion

**Pattern:** N independent signals must agree before action. No single source is authoritative.

**Compatible with:** DMFL v0.1+

Key feature: COMPOSITE trigger with OR logic fires when any signal crosses its individual threshold. The criteria then determine whether the overall fusion warrants action. Equal weights (0.25 each for 4 signals) make the hierarchy flat — no single source overrides the others.

---

## When to use

Use when you have multiple independent condition indicators and a false positive from any single signal would cause unnecessary action. The fusion pattern reduces false positives by requiring consensus.

**Do not use when:** one signal has a hard physical safety limit — use template 01 (anomaly-action) or 02 (safety-interlock) instead, which handle HARD_BLOCK criteria correctly.

---

## Threshold guidance

The `proceed_threshold` determines how many signals must agree:

| Signals | Required agreement | proceed_threshold |
|---|---|---|
| 3 signals | 2 of 3 | 0.67 |
| 3 signals | 3 of 3 | 1.00 (use UNANIMOUS strategy) |
| 4 signals | 2 of 4 | 0.50 |
| 4 signals | 3 of 4 | 0.75 (default) |
| 4 signals | 4 of 4 | 1.00 (use UNANIMOUS strategy) |
| 5 signals | 3 of 5 | 0.60 |
| 5 signals | 4 of 5 | 0.80 |

---

## Placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders (`__DU_UUID__`, `__SITE_NAME__`, etc.).

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__SIGNAL_1_ID__` | trigger source, input ref, lineage | First signal/tag ID | `sig-pump-vibration-rms` |
| `__SIGNAL_1_UNIT__` | `inputs[0].unit` | Engineering unit | `mm/s` |
| `__SIGNAL_1_NAME__` | criterion name | Signal display name | `Vibration RMS` |
| `__SIGNAL_1_DESCRIPTION__` | input description | What it measures | `Drive-end RMS vibration` |
| `__SIGNAL_1_TRIGGER_CONDITION__` | sub_trigger condition | Individual trigger expression | `value >= 6.5` |
| `__SIGNAL_1_ACTION_EXPRESSION__` | criterion expression | Action threshold expression | `value >= 7.1` |
| `__SIGNAL_1_THRESHOLD__` | criterion rationale | Threshold value for rationale | `7.1` |
| `__SIGNAL_2_*__` | (same pattern for signal 2) | — | — |
| `__SIGNAL_3_*__` | (same pattern for signal 3) | — | — |
| `__SIGNAL_4_*__` | (same pattern for signal 4) | — | — |

Note: trigger condition thresholds (sub_triggers) should be lower than action thresholds (criteria). The trigger fires when any signal is entering the concern zone; the criteria determine whether the fusion confirms action.

---

## Adding a fifth signal

1. Add a fifth `inputs` entry.
2. Add criterion `c5_signal_5` with `weight: 0.20`.
3. Rebalance other weights: `0.20 / 0.20 / 0.20 / 0.20 / 0.20` (equal), or weight by signal reliability.
4. Add a fifth sub_trigger to the COMPOSITE event_trigger.
5. Add `__SIGNAL_5_ID__` to `lineage.data_sources`.
6. Run `dmf-validate` to confirm weights still sum to 1.0.

### Signal 2, 3, 4 placeholders

`__SIGNAL_2_*__`, `__SIGNAL_3_*__`, and `__SIGNAL_4_*__` follow exactly the same pattern as `__SIGNAL_1_*__`. Replace each with the corresponding values for each signal:

| Suffix | Description | Example (for each signal N) |
|---|---|---|
| `__SIGNAL_N_ID__` | Signal/tag ID | `sig-pump-oil-temperature` |
| `__SIGNAL_N_UNIT__` | Engineering unit | `degC` |
| `__SIGNAL_N_NAME__` | Display name | `Oil Temperature` |
| `__SIGNAL_N_DESCRIPTION__` | What it measures | `Lube oil temperature at pump inlet` |
| `__SIGNAL_N_TRIGGER_CONDITION__` | Individual trigger expression | `value >= 75.0` |
| `__SIGNAL_N_ACTION_EXPRESSION__` | Fusion criterion expression | `value >= 80.0` |
| `__SIGNAL_N_THRESHOLD__` | Threshold value for rationale text | `80.0` |

`__N__` in `description` is simply the number of signals (replace with `4`).


---

## Template YAML

Copy this file, replace every `__PLACEHOLDER__`, then run `dmf-validate`.

```yaml
# ============================================================
# DMF Template: 04 — Multi-Signal Fusion
# ============================================================
# Pattern: N independent signals must agree before an action
# is taken. No single signal is authoritative. High proceed
# threshold ensures consensus before autonomous action.
# ============================================================

dmf_version: "0.1"
id: "__DU_UUID__"
version: "0.1.0"
name: "__ASSET_TYPE__ Multi-Signal Fusion Decision"
description: >
  Fuses __N__ independent condition indicators for __ASSET_ID__.
  All (or a supermajority) must indicate an anomalous condition
  before action is taken, reducing false positives from individual
  noisy signals.
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: COMPOSITE
  logic: OR
    # OR: fires when ANY single signal crosses its individual threshold.
    # The criteria then determine whether the fusion warrants action.
  sub_triggers:
    - type: SIGNAL_THRESHOLD
      source: "__SIGNAL_1_ID__"
      condition: "__SIGNAL_1_TRIGGER_CONDITION__"
      debounce: "__DEBOUNCE_DURATION__"
    - type: SIGNAL_THRESHOLD
      source: "__SIGNAL_2_ID__"
      condition: "__SIGNAL_2_TRIGGER_CONDITION__"
      debounce: "__DEBOUNCE_DURATION__"
    - type: SIGNAL_THRESHOLD
      source: "__SIGNAL_3_ID__"
      condition: "__SIGNAL_3_TRIGGER_CONDITION__"
      debounce: "__DEBOUNCE_DURATION__"
    - type: SIGNAL_THRESHOLD
      source: "__SIGNAL_4_ID__"
      condition: "__SIGNAL_4_TRIGGER_CONDITION__"
      debounce: "__DEBOUNCE_DURATION__"

inputs:
  - name: signal_1
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_1_ID__"
    unit: "__SIGNAL_1_UNIT__"
    description: "__SIGNAL_1_DESCRIPTION__"

  - name: signal_2
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_2_ID__"
    unit: "__SIGNAL_2_UNIT__"
    description: "__SIGNAL_2_DESCRIPTION__"

  - name: signal_3
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_3_ID__"
    unit: "__SIGNAL_3_UNIT__"
    description: "__SIGNAL_3_DESCRIPTION__"

  - name: signal_4
    source_type: DATA_MODEL
    source_ref: "__SIGNAL_4_ID__"
    unit: "__SIGNAL_4_UNIT__"
    description: "__SIGNAL_4_DESCRIPTION__"

# Weight rationale:
#   Equal weights (0.25 each) signal that no single source is more authoritative.
#   Adjust only when domain knowledge strongly favours one signal over others.
#   For 3 signals: use 0.34 / 0.33 / 0.33.
#   For 5 signals: use 0.22 / 0.20 / 0.20 / 0.20 / 0.18 or similar.

criteria:
  - id: "c1_signal_1"
    name: "__SIGNAL_1_NAME__ — Fusion Criterion"
    input_ref: signal_1
    expression: "__SIGNAL_1_ACTION_EXPRESSION__"
    weight: 0.25
    rationale: "__SIGNAL_1_NAME__ is {value} __SIGNAL_1_UNIT__ (fusion threshold: __SIGNAL_1_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c2_signal_2"
    name: "__SIGNAL_2_NAME__ — Fusion Criterion"
    input_ref: signal_2
    expression: "__SIGNAL_2_ACTION_EXPRESSION__"
    weight: 0.25
    rationale: "__SIGNAL_2_NAME__ is {value} __SIGNAL_2_UNIT__ (fusion threshold: __SIGNAL_2_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c3_signal_3"
    name: "__SIGNAL_3_NAME__ — Fusion Criterion"
    input_ref: signal_3
    expression: "__SIGNAL_3_ACTION_EXPRESSION__"
    weight: 0.25
    rationale: "__SIGNAL_3_NAME__ is {value} __SIGNAL_3_UNIT__ (fusion threshold: __SIGNAL_3_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

  - id: "c4_signal_4"
    name: "__SIGNAL_4_NAME__ — Fusion Criterion"
    input_ref: signal_4
    expression: "__SIGNAL_4_ACTION_EXPRESSION__"
    weight: 0.25
    rationale: "__SIGNAL_4_NAME__ is {value} __SIGNAL_4_UNIT__ (fusion threshold: __SIGNAL_4_THRESHOLD__)"
    on_fail: REDUCE_CONFIDENCE

verdict_policy:
  strategy: WEIGHTED_SUM
  proceed_threshold: 0.75
    # 0.75 = three of four signals must agree (3 × 0.25 = 0.75).
    # Change to 0.50 for majority (2 of 4), 1.00 for unanimous (4 of 4).
  hold_threshold: 0.50
    # 0.50 = two signals agree — noteworthy but not enough to act.
  abort_conditions: []
    # No hard abort for fusion decisions. If a hard limit exists, use
    # template 01 (anomaly-action) or 02 (safety-interlock) instead.

escalation:
  threshold_escalation:
    enabled: true
    below: 0.50
      # Below 0.50 means fewer than 2 signals agree — ambiguous. Route to human.
  criteria_escalation:
    enabled: false
    rules: []
  escalation_target: HUMAN_QUEUE
  timeout: "__ESCALATION_TIMEOUT__"
  fallback_verdict: HOLD

lineage:
  data_sources:
    - "__SIGNAL_1_ID__"
    - "__SIGNAL_2_ID__"
    - "__SIGNAL_3_ID__"
    - "__SIGNAL_4_ID__"
  model_refs: []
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
  --context library/templates/04-multi-signal-fusion/contexts/proceed.json \
  --explain
```

| Context file | Expected verdict | Scenario |
|---|---|---|
| [`escalate.json`](https://github.com/your-org/dmf/blob/main/library/templates/04-multi-signal-fusion/contexts/escalate.json) | `ESCALATE` | ESCALATE: only 1 signal crosses threshold — ambiguous. |
| [`hold.json`](https://github.com/your-org/dmf/blob/main/library/templates/04-multi-signal-fusion/contexts/hold.json) | `HOLD` | HOLD: 2 of 4 agree — noteworthy, not actionable. |
| [`proceed.json`](https://github.com/your-org/dmf/blob/main/library/templates/04-multi-signal-fusion/contexts/proceed.json) | `PROCEED` | PROCEED: 3 of 4 signals agree. |

---

← [03 · Predictive Maintenance](./03-predictive-maintenance.md) · [05 · Instrument Validity](./05-instrument-validity.md) →
