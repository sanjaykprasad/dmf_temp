# Library — Contexts

Context files are JSON snapshots of resolved input values used to test-resolve
Decision Unit definitions. They are consumed by `dmf-resolve` and by the CI
integration job.

---

## What a context file is

A context file maps every declared input name in a Decision Unit to a concrete
value. It represents a specific operational scenario — what the sensor readings,
model outputs, or upstream verdict values look like at the moment a decision fires.

```json
{
  "anomaly_score":    0.87,
  "bearing_temp_c":   88.3,
  "vibration_rms":    9.2,
  "oil_pressure_bar": 2.1
}
```

The keys must exactly match the `name` fields declared in the Decision Unit's
`inputs` block. Extra keys are ignored. Missing keys cause a `ResolutionError`.

---

## Naming convention

```
{du-stem}-{scenario}.json
```

| Part | Rule |
|---|---|
| `du-stem` | The Decision Unit filename without `.dmf.yaml`. Use the same stem. |
| `scenario` | One of: `nominal`, `proceed`, `hold`, `escalate`, `abort`, `hard-block`, `low-confidence`, or a descriptive label for edge cases. |

**Examples:**

```
compressor-shutdown-nominal.json          → all criteria pass → PROCEED
compressor-shutdown-low-confidence.json   → anomaly + vibration fail → ESCALATE
compressor-shutdown-hard-block.json       → bearing temp > 95°C → ABORT
grid-reconfiguration-dual-approval.json   → fault probability high → ESCALATE (DUAL_APPROVAL)
pressure-relief-instrument-suspect.json   → upstream DU = HOLD → ESCALATE
```

---

## Shared contexts (this folder)

These contexts are used by CI to validate the framework's own example
Decision Units. They are the source of truth for expected verdict behavior.

| Context file | Decision Unit | Expected verdict | Scenario |
|---|---|---|---|
| `compressor-shutdown-nominal.json` | `compressor-shutdown.dmf.yaml` | `PROCEED` | All four criteria pass. Anomaly score 0.87, bearing temp 88.3°C, vibration 9.2 mm/s, oil pressure 2.1 bar. |
| `compressor-shutdown-low-confidence.json` | `compressor-shutdown.dmf.yaml` | `ESCALATE` | Anomaly score (0.55) and vibration (5.0) fail. Confidence = 0.40, below threshold_escalation.below (0.65). |
| `compressor-shutdown-hard-block.json` | `compressor-shutdown.dmf.yaml` | `ABORT` | Bearing temperature 98.5°C exceeds 95°C critical limit. HARD_BLOCK fires on c2, which is also an abort_condition. |

---

## Template contexts

Each template in `templates/{N}-{name}/contexts/` has its own context files
named after the template, not the DU you'll create from it.

```
templates/01-anomaly-action/contexts/
├── proceed.json        → scenario where all criteria pass
├── escalate.json       → scenario where confidence falls below threshold
└── abort.json          → scenario where a HARD_BLOCK abort condition fires
```

Template contexts use generic placeholder values that demonstrate the
scenario shape. When you instantiate a template into a real Decision Unit,
replace the template contexts with contexts that reflect your actual
signal ranges and operational thresholds.

---

## Adding a context file

1. Name it per the convention above.
2. Ensure every `input.name` from the Decision Unit is present.
3. Verify the expected verdict:
   ```bash
   dmf-resolve library/examples/my-du.dmf.yaml \
     --context library/contexts/my-du-nominal.json \
     --output json | python3 -c "import sys,json; print(json.load(sys.stdin)['verdict'])"
   ```
4. Add a row to the table above documenting the expected verdict and scenario.
5. Update `.github/workflows/ci.yml` to assert the verdict in the integration job.

The expected verdict must be documented in this file and enforced in CI.
An undocumented context is a context nobody can trust.
