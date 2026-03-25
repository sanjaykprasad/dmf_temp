# Template Authoring Guide

This guide covers everything about creating, categorising, and maintaining
DMF decision templates. It is written for contributors who want to add a new
template to the library or improve an existing one.

If you just want to *use* a template, see [`README.md`](./README.md).

---

## What makes a good template

A template is worth adding when the same structural decision pattern appears
across multiple assets, sites, or domains — and when capturing it as a template
saves meaningful authoring time and reduces the risk of structural mistakes.

A template is not worth adding when:

- It is so specific to one site or asset that nobody else would recognise it.
- It is just a copy of an existing template with different threshold values.
- It represents a new domain rather than a new *decision shape*.

The test: can you describe the pattern in one sentence that a process engineer
at a different company would recognise? If yes, it is a template candidate.
If the description requires site-specific context to make sense, it is a
production Decision Unit, not a template.

---

## Anatomy of a template

Every template consists of four files:

```
templates/{N}-{pattern-name}/
├── template.dmf.yaml    The Decision Unit definition with placeholders
├── README.md            Pattern description, placeholder reference, adaptation guide
└── contexts/
    ├── proceed.json     Context that should produce PROCEED
    ├── escalate.json    Context that should produce ESCALATE
    └── {edge-case}.json At least one additional scenario (abort, hold, etc.)
```

### template.dmf.yaml

The YAML file is a complete, DMFS-conformant Decision Unit with placeholder
values substituted for everything site-specific. The structure is real;
the values are generic.

**Placeholder syntax:** `__UPPER_SNAKE_CASE__`

```yaml
id: "__DU_UUID__"                     # Replace with: uuidgen
name: "__ASSET_TYPE__ Anomaly Shutdown Decision"
                                      # Replace with: e.g. "Pump-12A Anomaly Shutdown Decision"
```

Every placeholder must:
- Use double underscores on both sides.
- Be UPPER_SNAKE_CASE.
- Be accompanied by a comment explaining what to replace it with.

After instantiation, `grep '__' my-decision.dmf.yaml` must return nothing.

**What to parameterise:** IDs, names, descriptions, source references,
threshold values, tags, and retention periods. These are the things that
differ between sites.

**What not to parameterise:** structural choices — which criteria to include,
what `on_fail` values to use, the escalation mode. These are the pattern's
value. If someone needs to change the structure, they should start from a
different template or file a DEP to extend this one.

**Threshold values:** use realistic industrial defaults in comments even when
the actual value is a placeholder. A comment like
`# typical range 0.75–0.90 for rotating equipment` saves the author from
having to research what a reasonable value looks like.

**Weight rationale:** document why each criterion has its weight in a comment.
Weight allocation encodes domain knowledge. Making that knowledge explicit is
part of the template's value.

```yaml
criteria:
  - id: "c1_model_score"
    weight: 0.50
    # Highest weight: the AI model is the primary diagnostic source.
    # Reduce to 0.35–0.40 if model confidence in this asset class is lower.
```

### README.md (per template)

Each template has its own README covering:

1. **Pattern summary** — one paragraph describing the decision shape.
2. **When to use / when not to use** — explicit guidance on fit.
3. **Placeholder reference** — a table of every `__PLACEHOLDER__` with
   field, description, example value, and constraints.
4. **Adaptation guide** — what is safe to change and what should not change.
5. **Weight guidance** — how to think about rebalancing weights for different
   asset classes.
6. **Known instantiations** — (optional) links to production DUs derived
   from this template, so the pattern's usage is visible.

### contexts/

At minimum three contexts per template:

| File | Expected verdict | Purpose |
|---|---|---|
| `proceed.json` | PROCEED | Nominal healthy state — all criteria pass |
| `escalate.json` | ESCALATE | Below-threshold confidence or criteria escalation fires |
| `abort.json` or `hold.json` | ABORT / HOLD | Edge case that exercises the third verdict path |

Context values should use the template's default threshold values, not
site-specific values. They demonstrate the pattern, not a specific deployment.

---

## Naming conventions

### Directory names

```
{N}-{pattern-name}/
```

- `N` is a two-digit zero-padded integer reflecting the recommended learning order.
- `pattern-name` is lowercase hyphenated, descriptive of the decision shape.
- Do not use asset or domain names — templates are cross-domain.

Good: `03-predictive-maintenance`, `05-instrument-validity`
Bad: `03-pump-maintenance`, `compressor-anomaly`

### Placeholder names

| Category | Convention | Examples |
|---|---|---|
| Identity | `__DU_UUID__`, `__DU_NAME__` | — |
| Asset / site | `__ASSET_ID__`, `__ASSET_TYPE__`, `__SITE_NAME__` | — |
| Model references | `__MODEL_ID__`, `__MODEL_VERSION__` | — |
| Signal references | `__SIGNAL_{N}_ID__`, `__SIGNAL_{N}_UNIT__` | `__SIGNAL_1_ID__`, `__SIGNAL_2_UNIT__` |
| Thresholds | `__THRESHOLD_{CRITERION_ID}__` | `__THRESHOLD_ANOMALY_SCORE__` |
| Ownership | `__OWNER_EMAIL__`, `__SYSTEM_NAME__` | — |
| Criticality | `__CRITICALITY__` | HIGH / MEDIUM / LOW |
| Regulatory | `__REGULATORY_STANDARD__` | IEC 61511, ISO 13849, NERC CIP |

---

## Categorisation

Templates are categorised by **decision shape**, not by domain or asset type.
The same anomaly-action pattern applies to compressors, pumps, turbines,
and heat exchangers — it belongs in one template, not four.

When a new template is proposed, it should be evaluated against the existing
eight patterns first. Ask:

1. **Is this a structural variation of an existing pattern?**
   If the difference is only in threshold values, weight allocation, or
   the number of criteria — it is not a new pattern. Document it as an
   adaptation note in the existing template's README.

2. **Is the structural difference meaningful?**
   A pattern is structurally distinct if it requires a different trigger type,
   a different escalation mode, a different composition approach, or a
   fundamentally different verdict semantics.

3. **Is it cross-domain?**
   If the pattern is specific to one industry vertical (e.g. only makes sense
   in upstream oil and gas), consider whether it belongs in the main library
   or in a domain-specific extension library.

---

## Numbering and ordering

Numbers reflect the recommended learning order, not the order templates were
added. When a new template is added:

- If it fits naturally at the end of the current sequence: use the next number.
- If it belongs conceptually between two existing templates: renumber — the
  numbers are not stable identifiers, they are pedagogical signposts.
- The template's `id` field in the YAML (a UUID placeholder) is the stable
  identifier, not the directory number.

---

## Validation requirements

Before a template is merged, CI must demonstrate:

1. `dmf-validate --mode strict template.dmf.yaml` passes with no errors.
   Note: UUID placeholders will fail format validation — use a real UUID
   in the template and annotate it to be replaced.

2. All context files resolve against the template with the expected verdict:
   ```bash
   dmf-resolve template.dmf.yaml --context contexts/proceed.json \
     --output json | python3 -c "import sys,json; d=json.load(sys.stdin); \
     assert d['verdict']=='PROCEED', d['verdict']"
   ```

3. The template README placeholder table is complete — every `__PLACEHOLDER__`
   in the YAML appears in the table.

4. `grep '__' template.dmf.yaml` lists every placeholder exactly once
   (no duplicates, no unfilled accidental occurrences).

---

## Contributing a new template

1. **Open a DEP issue** before writing any YAML. The issue should describe
   the decision pattern, show a real industrial example where it applies,
   and explain why it is not a variation of an existing template.

2. **Get agreement** from the maintainer that the pattern warrants a new
   template. This step prevents template sprawl.

3. **Draft the template** following the conventions in this guide.

4. **Write at least three contexts** and verify the verdicts with `dmf-resolve`.

5. **Write the README** including the complete placeholder reference table.

6. **Open a PR** using the standard template. The PR description should include
   the link to the DEP issue and the output of `dmf-validate` on the template.

7. **Respond to review** — template PRs typically require one or two revision
   cycles on weight rationale and placeholder guidance.

---

## Deprecating a template

When a pattern is subsumed by a better template or is no longer relevant:

1. Add a deprecation notice to the top of the template README.
2. Add a pointer to the replacement template.
3. Do not delete the directory — existing instantiations may reference it.
4. Mark the directory with a `DEPRECATED` prefix in a future major version.

---

## Template versioning

Templates themselves are not versioned in the same way as Decision Units.
The template directory contains the latest recommended version of the pattern.
Changes to templates are tracked via Git history.

However, each template should document its **compatible DMFL version** in its
README:

```
Compatible with: DMFL v0.1+
```

When DMFL introduces breaking schema changes, templates must be updated to
match and the compatibility note updated.

---

## Extension libraries

As DMF is adopted across domains, domain-specific template libraries may emerge.
These are separate repositories that follow the same conventions:

```
dmf-templates-process-safety/   # IEC 61511 aligned patterns
dmf-templates-power-grid/       # NERC CIP aligned patterns
dmf-templates-predictive-ops/   # APM and condition-based maintenance patterns
```

Extension libraries import from the core library (templates may compose core
patterns) but are maintained by domain experts, not the framework team.
They reference specific regulatory standards and asset classes that would
make the core library too narrow if included directly.

---

## Common placeholders (all templates)

These placeholders appear in every template. Document them once here rather
than repeating in each template README.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__DU_UUID__` | `id` | UUID v4 — globally unique identifier | `uuidgen` output |
| `__ASSET_ID__` | `description`, `tags.asset` | Asset identifier used in tags and description | `COMP-C01`, `PUMP-12A`, `RX-04` |
| `__ASSET_TYPE__` | `name` | Equipment type for the DU name | `Compressor C-01`, `Pump-12A` |
| `__SITE_NAME__` | `tags.site` | Facility or deployment site | `Downstream-Processing-Unit-4` |
| `__SYSTEM_NAME__` | `tags.system` | Subsystem or functional area | `Gas-Compression-Train-1` |
| `__OWNER_EMAIL__` | `tags.owner` | Responsible team or individual | `rotating-equipment@ops` |
| `__CRITICALITY__` | `tags.criticality` | Operational criticality level | `HIGH`, `MEDIUM`, `LOW` |
| `__REGULATORY_STANDARD__` | `tags.regulatory` | Applicable standard (omit if none) | `IEC 61511`, `ISO 13849`, `NERC CIP` |
| `__DEBOUNCE_DURATION__` | `event_trigger.debounce` | Minimum interval between activations | `PT2M`, `PT30S`, `PT15M` |
| `__ESCALATION_TIMEOUT__` | `escalation.timeout` | Max wait for human response | `PT8M`, `PT10M`, `PT4H` |
| `__RETENTION_PERIOD__` | `lineage.retention` | Lineage record retention window | `P365D`, `P730D`, `P3650D` |
| `__TTL__` | `ttl` | Verdict validity window | `PT3M`, `PT5M`, `PT1H` |
