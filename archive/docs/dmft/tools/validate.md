# dmf-validate

Schema and semantic validator for DMFL files. Runs in five stages. Designed to operate as a CI/CD deployment gate.

---

## Usage

```bash
dmf-validate [OPTIONS] <file_or_dir>
```

```bash
# Validate a single file
dmf-validate my-decision.dmf.yaml

# Validate a directory of definitions (enables graph integrity checks)
dmf-validate ./decisions/

# CI mode — strict, JSON output
dmf-validate --mode strict --output json ./decisions/

# Auto-fix safe issues
dmf-validate --fix my-decision.dmf.yaml
```

---

## Options

| Flag | Values | Default | Description |
|---|---|---|---|
| `--mode` | `strict` \| `lenient` \| `summary` | `strict` | `strict`: fail on warnings. `lenient`: warnings only. `summary`: counts only. |
| `--output` | `human` \| `json` \| `sarif` | `human` | `sarif` enables IDE and GitHub Actions integration. |
| `--schema-version` | semver | latest | Override schema version to validate against. |
| `--fix` | flag | off | Auto-fix safe issues: weight rounding, missing optional defaults. |

---

## Validation stages

### Stage 1 — YAML syntax and JSON Schema
- Valid YAML syntax
- All required fields present
- All enum values within allowed set
- Type conformance for all fields
- Duration strings parse as valid ISO 8601
- UUID format valid

### Stage 2 — Semantic invariants
- `layer == DECISION`
- `sum(criterion.weight) == 1.0` (±0.001)
- `proceed_threshold > hold_threshold`
- All `input_ref` values reference a declared input name
- All `criterion_id` in escalation rules reference a declared criterion
- All `abort_conditions` reference a declared criterion
- `ttl` is positive and non-zero
- `fallback_verdict` defined when required

### Stage 3 — Composition graph integrity
*Runs when validating a directory.*

- No circular `event_trigger` chains across DUs
- All `DECISION_VERDICT` inputs reference a known DU `id`

### Stage 4 — Quality warnings
*Non-blocking in `lenient` mode.*

- `description` is present and non-empty
- All criteria have non-empty `rationale` templates
- `tags.asset` and `tags.owner` are present
- No criterion has `weight < 0.05`

---

## Error codes

| Code | Description |
|---|---|
| `STR_001` | Missing required field |
| `STR_002` | Invalid enum value |
| `STR_003` | Type mismatch |
| `STR_004` | Invalid ISO 8601 duration |
| `STR_005` | Invalid UUID format |
| `INV_001` | `layer` must be `DECISION` |
| `INV_002` | `proceed_threshold` must be greater than `hold_threshold` |
| `INV_003` | Criterion weights do not sum to 1.0 |
| `INV_004` | `input_ref` references undefined input |
| `INV_005` | Escalation `criterion_id` references undefined criterion |
| `INV_006` | `abort_conditions` references undefined criterion |
| `INV_007` | `ttl` must be positive and non-zero |
| `INV_008` | `fallback_verdict` required for this escalation target |
| `INV_009` | `fallback_verdict` required when `timeout` is set |
| `INV_010` | `COMPOSITE` trigger requires `logic` and `sub_triggers` |
| `GRP_001` | Circular `event_trigger` chain detected |
| `GRP_002` | `DECISION_VERDICT` input references unknown Decision Unit |
| `QUAL_001` | `description` is empty or missing |
| `QUAL_002` | `rationale` template is empty |
| `QUAL_003` | `tags.asset` or `tags.owner` missing |
| `QUAL_004` | Criterion weight below recommended minimum (0.05) |

---

## Output format (JSON)

```json
{
  "valid": true,
  "dmf_version": "0.1",
  "du_id": "3f8a1c2d-...",
  "du_name": "Compressor Anomaly Shutdown Decision",
  "issues": [
    {
      "severity": "WARNING",
      "stage": "quality",
      "code": "QUAL_003",
      "message": "tags.owner is missing",
      "field_path": "tags.owner",
      "line": 42
    }
  ],
  "summary": {
    "error_count": 0,
    "warning_count": 1,
    "info_count": 0
  }
}
```

---

## CI/CD integration

```yaml
# .github/workflows/ci.yml
- name: Validate Decision Units
  run: dmf-validate --mode strict --output sarif ./decisions/
```

```bash
# Exit codes
0  →  valid (no errors)
1  →  invalid (one or more errors)
2  →  input or configuration error
```
