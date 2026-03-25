# Template Library — Pattern Index

Eight templates covering the recurring decision patterns in industrial AI. Choose by decision shape, not by domain or asset type.

---

## Quick picker

**What drives your decision?**

```
An AI model score           →  01 · Anomaly → Action
A physical hard limit       →  02 · Safety Interlock
Degradation / RUL model     →  03 · Predictive Maintenance
Multiple independent signals →  04 · Multi-Signal Fusion
Is this instrument valid?   →  05 · Instrument Validity
Always needs a human        →  06 · Human Confirmation Gate
Time-based review           →  07 · Scheduled Assessment
Depends on another decision →  08 · Cascade Decision
```

---

## Pattern index

| # | Pattern | Trigger | Key feature | Steady-state verdict |
|---|---|---|---|---|
| [01](./01-anomaly-action.md) | Anomaly → Action | MODEL_OUTPUT | HARD_BLOCK safety stop | PROCEED / HOLD |
| [02](./02-safety-interlock.md) | Safety Interlock | SIGNAL_THRESHOLD | All criteria HARD_BLOCK | PROCEED (all safe) |
| [03](./03-predictive-maintenance.md) | Predictive Maintenance | MODEL_OUTPUT | HOLD is normal | HOLD (healthy asset) |
| [04](./04-multi-signal-fusion.md) | Multi-Signal Fusion | COMPOSITE OR | N-of-M consensus | HOLD / PROCEED |
| [05](./05-instrument-validity.md) | Instrument Validity | SIGNAL_THRESHOLD | Upstream gate DU | PROCEED (trusted) |
| [06](./06-human-confirmation-gate.md) | Human Confirmation Gate | Any | proceed_threshold = 1.01 | ESCALATE (always) |
| [07](./07-scheduled-assessment.md) | Scheduled Assessment | SCHEDULE | PROCEED = defer | PROCEED (on schedule) |
| [08](./08-cascade-decision.md) | Cascade Decision | Any | DECISION_VERDICT gate | PROCEED / HOLD |

---

## How templates compose

Some patterns are designed to work together:

```
05 · Instrument Validity
        │  (verdict feeds into)
        ▼
08 · Cascade Decision  ←── also consumes ──  01 · Anomaly → Action
        │
        ▼
    Final action verdict
```

Template 05 validates the instrument. Template 08 gates the action decision on that validity verdict. Template 01 provides the AI-scored anomaly assessment that Template 08 also consumes. This three-DU composition is the pattern behind `library/examples/pressure-relief.dmf.yaml`.

---

## Authoring guide

See the [Template Authoring Guide](./guide.md) for everything about creating new templates, naming conventions, placeholder syntax, validation requirements, and the contribution process.

---

## Download all templates

```bash
# Clone the repo and use the library directly
git clone https://github.com/your-org/dmf.git
ls dmf/library/templates/
```
