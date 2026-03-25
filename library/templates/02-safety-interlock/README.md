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
