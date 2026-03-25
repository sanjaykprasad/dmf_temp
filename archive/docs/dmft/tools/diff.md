# dmf-diff

Version diff tool for DMFL Decision Unit definitions. Compares two versions, classifies every change as breaking or non-breaking per the [versioning policy](../../versioning.md), and produces a report.

Use in CI/CD to gate deployments of modified Decision Units.

---

## Usage

```bash
dmf-diff [OPTIONS] <du_v1_file> <du_v2_file>
```

```bash
# Human-readable diff
dmf-diff decisions/v1/compressor-shutdown.dmf.yaml \
         decisions/v2/compressor-shutdown.dmf.yaml

# CI gate mode — exit 1 if breaking changes
dmf-diff --gate v1.dmf.yaml v2.dmf.yaml

# Markdown report for PR comment
dmf-diff --output markdown v1.dmf.yaml v2.dmf.yaml
```

---

## Options

| Flag | Description |
|---|---|
| `--output` | `human` \| `json` \| `markdown`. Default: `human`. |
| `--gate` | CI mode. Exit `0` = no breaking changes. Exit `1` = breaking changes. Exit `2` = validation errors. |

---

## Change classification

### Breaking — requires major version bump (`x.0.0`)

- Criterion added or removed
- Criterion `weight` changed by more than 0.05
- `verdict_policy` thresholds changed
- `escalation_target` changed
- `abort_conditions` list changed
- `event_trigger` type or condition changed
- `domain` changed
- `on_fail` escalation level increased (e.g. `REDUCE_CONFIDENCE` → `HARD_BLOCK`)

### Non-breaking minor — requires minor bump (`0.x.0`)

- New optional field added
- `tags` changed
- `lineage.retention` changed
- `ttl` changed
- `description` changed
- Criterion `weight` changed by ≤ 0.05 (total still sums to 1.0)

### Non-breaking patch — requires patch bump (`0.0.x`)

- `rationale` template strings updated
- Criterion or input `name`/`description` changed
- Comment-only changes

---

## Output example (human)

```
dmf-diff v1.dmf.yaml v2.dmf.yaml

Decision Unit : Compressor Anomaly Shutdown Decision
v1            : 1.1.0
v2            : 1.2.0

Recommended version bump: MINOR

BREAKING CHANGES (0)
  none

NON-BREAKING CHANGES (2)
  [PATCH]  criteria[c1_anomaly_severity].rationale
           v1: "Anomaly score {value} exceeds threshold"
           v2: "AI model anomaly score is {value} (threshold: 0.80)"

  [MINOR]  ttl
           v1: "PT5M"
           v2: "PT3M"

Gate result: PASS
```

---

## CI/CD integration

```yaml
# .github/workflows/ci.yml
- name: Check for breaking Decision Unit changes
  run: |
    dmf-diff --gate \
      main/decisions/compressor-shutdown.dmf.yaml \
      pr/decisions/compressor-shutdown.dmf.yaml
```

!!! warning
    Breaking changes are not blocked by `dmf-diff` — they are flagged. It is the responsibility of the PR author and reviewer to justify any breaking change and increment the version accordingly.
