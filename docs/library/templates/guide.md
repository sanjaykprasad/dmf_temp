# Template Authoring Guide

This page covers everything about creating, categorising, and maintaining DMF decision templates. Written for contributors who want to add a new template or improve an existing one.

The canonical source for this guide is [`library/templates/GUIDE.md`](https://github.com/your-org/dmf/blob/main/library/templates/GUIDE.md) in the repository.

---

## What makes a good template

A template is worth adding when the same structural decision pattern appears across multiple assets, sites, or domains — and when capturing it saves meaningful authoring time and reduces structural mistakes.

**A template is not worth adding when:**

- It is specific to one site or asset — that is a production Decision Unit, not a template
- It is a copy of an existing template with different threshold values — document it as an adaptation note instead
- It represents a new domain rather than a new decision *shape*

**The test:** can you describe the pattern in one sentence that a process engineer at a different company would recognise? If yes — template candidate. If the description requires site-specific context — production Decision Unit.

---

## Template anatomy

Every template consists of exactly four components:

```
templates/{N}-{pattern-name}/
├── template.dmf.yaml    Complete DMFL DU with __PLACEHOLDERS__
├── README.md            Pattern description + placeholder reference + adaptation guide
└── contexts/
    ├── proceed.json     Scenario producing PROCEED
    ├── escalate.json    Scenario producing ESCALATE
    └── {edge}.json      At least one additional scenario (abort, hold, etc.)
```

### Placeholder syntax

Every site-specific value is wrapped in double underscores: `__UPPER_SNAKE_CASE__`

```yaml
id: "__DU_UUID__"          # Replace with: uuidgen
name: "__ASSET_TYPE__ Anomaly Shutdown Decision"
```

After instantiation, `grep '__' my-decision.dmf.yaml` must return nothing.

### What to parameterise

IDs, names, descriptions, source references, threshold values, tags, retention periods — everything that differs between sites.

### What not to parameterise

Structural choices: which criteria to include, `on_fail` values, escalation modes. These encode the pattern's value. If someone needs to change the structure, they should start from a different template or file a DEP.

---

## Common placeholders

These appear in every template. Documented once here.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__DU_UUID__` | `id` | UUID v4 — globally unique | `uuidgen` output |
| `__ASSET_ID__` | description, `tags.asset` | Asset identifier | `COMP-C01`, `PUMP-12A` |
| `__ASSET_TYPE__` | `name` | Equipment type for DU name | `Compressor C-01` |
| `__SITE_NAME__` | `tags.site` | Facility name | `Downstream-Processing-Unit-4` |
| `__SYSTEM_NAME__` | `tags.system` | Subsystem | `Gas-Compression-Train-1` |
| `__OWNER_EMAIL__` | `tags.owner` | Responsible team | `rotating-equipment@ops` |
| `__CRITICALITY__` | `tags.criticality` | `HIGH` / `MEDIUM` / `LOW` | `HIGH` |
| `__REGULATORY_STANDARD__` | `tags.regulatory` | Applicable standard | `IEC 61511`, `ISO 13849` |
| `__DEBOUNCE_DURATION__` | `event_trigger.debounce` | Min interval between activations | `PT2M` |
| `__ESCALATION_TIMEOUT__` | `escalation.timeout` | Max wait for human response | `PT8M` |
| `__RETENTION_PERIOD__` | `lineage.retention` | Lineage retention window | `P365D` |
| `__TTL__` | `ttl` | Verdict validity window | `PT5M` |

---

## Naming conventions

**Directory:** `{N}-{pattern-name}/` — two-digit zero-padded number + lowercase hyphenated pattern name. Use pattern names, not asset or domain names.

| Good | Bad |
|---|---|
| `03-predictive-maintenance` | `03-pump-maintenance` |
| `05-instrument-validity` | `pressure-transmitter-check` |

**Numbers** reflect recommended learning order, not insertion order. Renumber when a new template belongs conceptually between existing ones.

---

## Categorisation

Templates are categorised by decision **shape**, not domain or asset type. The same anomaly-action pattern applies to compressors, pumps, turbines, and heat exchangers — it belongs in one template.

Ask before proposing a new template:

1. Is this a structural variation of an existing pattern? → adaptation note, not new template
2. Is the structural difference meaningful? (different trigger type, escalation mode, composition) → new template candidate
3. Is it cross-domain? → core library candidate; domain-specific → extension library

---

## Validation requirements

Before a template is merged, CI must demonstrate:

```bash
# Schema validation
dmf-validate --mode lenient library/templates/01-my-pattern/template.dmf.yaml

# Context verdicts
dmf-resolve library/templates/01-my-pattern/template.dmf.yaml \
  --context library/templates/01-my-pattern/contexts/proceed.json \
  --output json | python3 -c "
import sys, json
d = json.load(sys.stdin)
assert d['verdict'] == 'PROCEED', f'Expected PROCEED, got {d[\"verdict\"]}'
print('OK')
"

# No unfilled placeholders in the template
grep '__' library/templates/01-my-pattern/template.dmf.yaml
# Should only return placeholder definitions, not unfilled values
```

---

## Contribution process

1. **Open a DEP issue** — describe the pattern, show a real industrial example, explain why it is not a variation of an existing template
2. **Get agreement** from the maintainer before writing any YAML
3. **Draft template** following conventions above
4. **Write three contexts** and verify verdicts with `dmf-resolve`
5. **Write README** with complete placeholder reference table
6. **Open PR** with link to the DEP issue and `dmf-validate` output

---

## Deprecating a template

Add a deprecation notice to the top of the template README, point to the replacement, and do not delete the directory. Existing instantiations may reference it. Mark with `DEPRECATED-` prefix in a future major version.

---

## Extension libraries

Domain-specific template libraries may extend the core library:

```
dmf-templates-process-safety/    IEC 61511-aligned patterns
dmf-templates-power-grid/         NERC CIP-aligned patterns
dmf-templates-predictive-ops/     APM and CBM patterns
```

Extension libraries import from the core, reference specific regulatory standards, and are maintained by domain experts rather than the framework team.
