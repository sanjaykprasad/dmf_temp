# Conformance

DMF conformance is layered. Each level builds on the previous.

---

## Conformance levels

| Level | Name | Requirements |
|---|---|---|
| **0** | Schema Conformant | DMFL file validates against the published JSON Schema. All required fields present. All enum values valid. |
| **1** | Semantically Conformant | All DMFS invariants hold. Weight sums, threshold ordering, no circular dependencies. |
| **2** | Runtime Conformant | DMFR implements the full DMFS resolution algorithm. `VerdictRecord` and `VerdictEvent` schemas match exactly. |
| **3** | Lineage Conformant | Lineage capture and storage implemented per DMFS obligations. Retention policy enforced. |
| **4** | Escalation Conformant | Both threshold and criteria escalation modes implemented. Timeout and fallback behavior correct. |

---

## What DMFT validates

`dmf-validate` checks Levels 0 and 1 statically against a DMFL file.

Level 2–4 conformance requires a running DMFR instance and is verified through the DMFS conformance test suite (planned for v0.2).

---

## Claiming conformance

A runtime claiming DMF conformance MUST specify which levels it implements and which runtime profile it targets (edge or cloud). See [Runtime Profiles](../dmfr/runtime-profiles.md).
