# Examples

Worked Decision Unit definitions in DMFL. Each demonstrates different trigger types, escalation patterns, and composition techniques.

---

| File | Domain | Trigger | Notable features |
|---|---|---|---|
| [`compressor-shutdown.dmf.yaml`](./compressor-shutdown.dmf.yaml) | Rotating equipment | `MODEL_OUTPUT` | Oil pressure criteria escalation, bearing temp `HARD_BLOCK` |
| [`grid-reconfiguration.dmf.yaml`](./grid-reconfiguration.dmf.yaml) | Energy grid | `COMPOSITE` (OR) | Dual approval, two `ESCALATE` criteria, high proceed threshold |
| [`pressure-relief.dmf.yaml`](./pressure-relief.dmf.yaml) | Process safety | `SIGNAL_THRESHOLD` | `DECISION_VERDICT` input — chains from upstream instrument validity DU |

---

## Validate all examples

```bash
dmf-validate ./examples/
```

## Test resolve (example)

```bash
dmf-resolve examples/compressor-shutdown.dmf.yaml \
  --context examples/contexts/compressor-nominal.json \
  --explain
```
