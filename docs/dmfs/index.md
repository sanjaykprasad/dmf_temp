# DMFS — Decision Modeling Framework Specification

DMFS is the behavioral contract of DMF.

Where DMFL defines what a decision looks like, DMFS defines what MUST happen when a conformant runtime processes it. DMFS is normative — any runtime claiming DMF conformance MUST implement DMFS exactly.

---

## Scope

DMFS specifies:

- The mandatory and optional fields in a conformant DMFL document
- All semantic invariants that a validator MUST enforce
- The [resolution algorithm](./resolution-algorithm.md) — normative, step-by-step, deterministic
- The `VerdictRecord` schema — the exact structure a runtime MUST produce
- The `VerdictEvent` schema — what is emitted to downstream consumers
- Escalation behavior — what a runtime MUST do when escalation conditions are met
- Lineage capture obligations per `capture_mode`
- [Versioning rules](../versioning.md) — breaking vs. non-breaking changes
- [Conformance levels](./conformance.md)

---

## Key invariants

A DMFS-conformant validator MUST enforce these. DMFT's `dmf-validate` implements all of them.

| Code | Invariant |
|---|---|
| `INV_001` | `layer` MUST be `DECISION` |
| `INV_002` | `verdict_policy.proceed_threshold` MUST be greater than `hold_threshold` |
| `INV_003` | Sum of all criterion `weight` values MUST equal 1.0 (±0.001) |
| `INV_004` | All `criterion.input_ref` values MUST reference a declared `input.name` |
| `INV_005` | All `escalation.criteria_escalation.rules[].criterion_id` values MUST reference a declared criterion |
| `INV_006` | All `verdict_policy.abort_conditions` values MUST reference a declared criterion |
| `INV_007` | `ttl` MUST be positive and non-zero |
| `INV_008` | If `escalation_target` is `HUMAN_QUEUE` or `DUAL_APPROVAL`: `fallback_verdict` MUST be defined |
| `INV_009` | If `timeout` is set: `fallback_verdict` MUST be defined |
| `INV_010` | If `event_trigger.type` is `COMPOSITE`: `logic` and `sub_triggers` MUST be present |

---

## In this section

- [Conformance](./conformance.md) — conformance levels, certification
- [Resolution Algorithm](./resolution-algorithm.md) — normative execution specification
