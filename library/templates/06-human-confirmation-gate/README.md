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
