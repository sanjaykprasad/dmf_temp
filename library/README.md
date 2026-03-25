# DMF Library

The DMF Library contains three categories of content that serve different purposes.
Understanding the distinction between them matters — it determines where new content
belongs and how it should be maintained.

---

## Three categories

### `examples/`

Fully worked Decision Unit definitions. These illustrate the framework in
realistic industrial contexts and serve as executable test fixtures for CI.
They are maintained by the framework team and change when the framework changes —
not when operational policy changes.

| File | Domain | Key pattern |
|---|---|---|
| `compressor-shutdown.dmf.yaml` | Rotating equipment | MODEL_OUTPUT trigger, HARD_BLOCK safety stop |
| `grid-reconfiguration.dmf.yaml` | Energy transmission | COMPOSITE trigger, DUAL_APPROVAL escalation |
| `pressure-relief.dmf.yaml` | Process safety | DECISION_VERDICT input, DU-to-DU composition |

### `templates/`

Parameterised starting points for authoring new Decision Units. Each template
captures a recurring industrial decision pattern with placeholders clearly
marked. Templates are the primary accelerator — pick the one that matches your
decision shape, fill in the placeholders, and you have a conformant DMFL file.

Eight patterns are currently defined. See [`templates/README.md`](./templates/README.md)
for the pattern index and [`templates/GUIDE.md`](./templates/GUIDE.md) for the
full authoring guide.

### `contexts/`

JSON test input files used by CI and `dmf-resolve` to validate that Decision
Unit definitions produce the expected verdicts. Each file is a snapshot of
resolved input values for a specific scenario.

See [`contexts/README.md`](./contexts/README.md) for naming conventions and
the expected verdict for each context file.

---

## What belongs where

| Content | Category | Who maintains it |
|---|---|---|
| Illustrative DU definitions shipped with the framework | `examples/` | Framework team |
| Reusable decision patterns for new DU authoring | `templates/` | Framework team + contributors |
| Test input snapshots for CI resolution checks | `contexts/` | Framework team |
| Production Decision Units for a specific site or asset | Not here — separate repo | Operations / site teams |

Production Decision Units do not belong in this library. They live in a
deployment repository owned by the operations team and loaded at runtime
by the DMFR edge gateway. The library is framework IP; production definitions
are operational IP.

---

## Using a template

```bash
# 1. Choose a template that matches your decision pattern
ls library/templates/

# 2. Read the pattern README
cat library/templates/01-anomaly-action/README.md

# 3. Copy the template
cp library/templates/01-anomaly-action/template.dmf.yaml \
   decisions/my-compressor-shutdown.dmf.yaml

# 4. Fill in all __PLACEHOLDER__ values
# 5. Validate
dmf-validate decisions/my-compressor-shutdown.dmf.yaml

# 6. Test-resolve against a context
dmf-resolve decisions/my-compressor-shutdown.dmf.yaml \
  --context library/templates/01-anomaly-action/contexts/proceed.json \
  --explain
```

---

## Contributing a new template

See [`templates/GUIDE.md`](./templates/GUIDE.md) — specifically the
*Contributing a new template* section. The short version:

1. Identify a recurring decision pattern not covered by the existing eight.
2. Open a DEP issue describing the pattern before writing any YAML.
3. Follow the naming and structural conventions in the guide.
4. Include at least three test contexts (proceed, escalate, and one edge case).
5. All contexts must be validated by CI before the template is merged.
