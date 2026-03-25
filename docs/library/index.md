# DMF Library

The DMF Library is the accelerator layer of the framework. It provides three categories of content that serve different purposes — understanding the distinction matters for knowing where to look and where new content belongs.

---

## Three categories

=== "Templates"
    **Parameterised starting points for authoring new Decision Units.**

    Eight templates covering the recurring decision patterns in industrial AI. Each template is a structurally complete DMFL Decision Unit with `__PLACEHOLDERS__` clearly marked. Pick the pattern that matches your decision shape, fill in the placeholders, and you have a conformant DMFL file ready to validate and deploy.

    → [Pattern index and usage guide](./templates/index.md)

=== "Examples"
    **Fully worked Decision Unit definitions.**

    These illustrate the framework in realistic industrial contexts and serve as executable test fixtures for CI. They are maintained by the framework team and change when the framework changes — not when operational policy changes.

    | File | Domain | Pattern |
    |---|---|---|
    | [`compressor-shutdown.dmf.yaml`](https://github.com/your-org/dmf/blob/main/library/examples/compressor-shutdown.dmf.yaml) | Rotating equipment | Anomaly → Action (Template 01) |
    | [`grid-reconfiguration.dmf.yaml`](https://github.com/your-org/dmf/blob/main/library/examples/grid-reconfiguration.dmf.yaml) | Energy transmission | Multi-signal + DUAL_APPROVAL |
    | [`pressure-relief.dmf.yaml`](https://github.com/your-org/dmf/blob/main/library/examples/pressure-relief.dmf.yaml) | Process safety | Cascade Decision (Template 08) |

=== "Contexts"
    **JSON test input files for CI and `dmf-resolve`.**

    Each context file is a snapshot of resolved input values for a specific scenario. Named `{du-stem}-{scenario}.json`. Expected verdicts are documented in the [contexts README](https://github.com/your-org/dmf/blob/main/library/contexts/README.md).

---

## What does not belong here

**Production Decision Units** do not belong in this library. They live in a deployment repository owned by the operations team and loaded at runtime by DMFR. The library is framework IP; production definitions are operational IP.

---

## Using a template — 5 steps

```bash
# 1. Read the pattern index — find the one that matches your decision shape
#    (see Templates tab above or library/templates/README.md)

# 2. Copy the template
cp library/templates/01-anomaly-action/template.dmf.yaml \
   decisions/my-decision.dmf.yaml

# 3. Fill in every __PLACEHOLDER__
#    grep '__' decisions/my-decision.dmf.yaml   ← should return nothing when done

# 4. Validate
dmf-validate decisions/my-decision.dmf.yaml

# 5. Test-resolve against the template contexts
dmf-resolve decisions/my-decision.dmf.yaml \
  --context library/templates/01-anomaly-action/contexts/proceed.json \
  --explain
```

---

## Contributing a template

See the [Template Authoring Guide](./templates/guide.md). The short version: open a DEP issue before writing any YAML, get agreement that the pattern is distinct from the existing eight, then follow the naming and structural conventions.
