# Versioning

DMF maintains two independent versioning dimensions.

---

## Framework version vs. Decision Unit version

| Version | Tracks | Declared in |
|---|---|---|
| **Framework version** | DMF schema, DMFS specification, DMFL grammar | `dmf_version` field in every DMFL file |
| **Decision Unit version** | The specific DU definition — its criteria, weights, and policy | `version` field in every DMFL file |

These are independent. A DU can be at version `3.1.2` while the framework is at `0.1`. Do not conflate them.

---

## Decision Unit version bump rules

`dmf-diff` classifies changes and recommends a bump level automatically.

### Major bump (`x.0.0`) — breaking changes

Changes that affect how existing Decision Unit definitions evaluate or how conformant runtimes behave:

- Criterion added or removed
- Criterion `weight` changed by more than 0.05
- `verdict_policy` thresholds changed (`proceed_threshold`, `hold_threshold`)
- `escalation_target` changed
- `abort_conditions` list changed
- `event_trigger` type or condition changed
- `domain` changed
- `on_fail` escalation level increased (e.g. `REDUCE_CONFIDENCE` → `HARD_BLOCK`)
- `layer` changed (always an error)

### Minor bump (`0.x.0`) — non-breaking additions

- New optional field added
- `tags` fields changed
- `lineage.retention` changed
- `ttl` changed
- `description` changed
- Criterion `weight` changed by ≤ 0.05 (weights still sum to 1.0)

### Patch bump (`0.0.x`) — non-breaking fixes

- `rationale` template strings updated
- Criterion or input `name` / `description` changed
- Comment-only changes

---

## Framework version compatibility

DMFR instances declare the range of framework versions they support. A DMFL file's `dmf_version` must fall within the runtime's supported range.

`dmf-validate` checks this and reports `STR_006: unsupported dmf_version` if there is a mismatch.

---

## Versioning in CI/CD

```bash
# Gate: reject if breaking changes are present but version was not bumped
OLD_VERSION=$(yq '.version' decisions/compressor-shutdown.dmf.yaml)
dmf-diff --gate \
  git-show:main:decisions/compressor-shutdown.dmf.yaml \
  decisions/compressor-shutdown.dmf.yaml
```

The recommended pattern is to run `dmf-diff --gate` on every PR that modifies a DMFL file. Breaking changes require an explicit version bump before the PR can merge.
