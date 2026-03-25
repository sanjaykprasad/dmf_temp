# dmf-audit

Audit log interface for compliance, post-incident review, and operational health monitoring.

---

## Commands

### `query`

Query verdict history.

```bash
# All ESCALATEs for an asset in March
dmf-audit query --asset COMP-C01 --verdict ESCALATE \
  --since 2026-03-01T00:00:00Z --until 2026-03-31T23:59:59Z

# All escalations that timed out without human resolution
dmf-audit query --escalated-only --output json

# SIEM export
dmf-audit query --since 2026-03-01T00:00:00Z --output siem-json > audit-march.json
```

| Flag | Description |
|---|---|
| `--decision-id` | Filter by Decision Unit ID |
| `--verdict` | `PROCEED` \| `HOLD` \| `ESCALATE` \| `ABORT` \| `any` |
| `--asset` | Filter by `tags.asset` |
| `--site` | Filter by `tags.site` |
| `--since` / `--until` | ISO 8601 time bounds |
| `--escalated-only` | Return only verdicts that triggered escalation |
| `--human-resolved-only` | Return only escalations with human resolution |
| `--output` | `human` \| `json` \| `csv` \| `siem-json` |

### `health`

Compute decision health metrics over a time window.

```bash
dmf-audit health --decision-id 3f8a1c2d-... --window P7D
dmf-audit health --asset COMP-C01 --window P30D
```

**Output:**

```
Decision Unit : Compressor Anomaly Shutdown Decision
Window        : P7D (2026-03-15 → 2026-03-22)

Total activations    :  47
Verdict distribution :  PROCEED 38 (81%)  HOLD 5 (11%)  ESCALATE 4 (9%)  ABORT 0
Escalation rate      :  8.5%
Human resolution     :  75% (3 of 4 escalations resolved by operator)
Escalation timeouts  :  25% (1 timed out → fallback HOLD)
Avg confidence       :  0.812
Confidence P10/P50/P90: 0.61 / 0.84 / 0.94
Most failing criterion: c3_vibration (6 failures)
Hard block events    :  0
```

### `incident`

Post-incident timeline reconstruction.

```bash
# All DU activations in the ±1 hour window around an incident timestamp
dmf-audit incident 2026-03-18T14:22:00Z --window PT1H --site Downstream-Processing-Unit-4
```

Returns all verdict events in the window, sorted by timestamp. Useful for post-incident review and root cause analysis.

---

## Health metrics reference

| Metric | Description |
|---|---|
| `total_activations` | Number of times this DU was triggered in the window |
| `escalation_rate` | `ESCALATE` verdicts / total activations |
| `human_resolution_rate` | Escalations resolved by human / total escalations |
| `escalation_timeout_rate` | Escalations that timed out / total escalations |
| `avg_confidence` | Mean aggregate confidence score |
| `confidence_p10/p50/p90` | Confidence percentiles |
| `most_frequent_failing_criterion` | Criterion ID with most failures in window |
| `hard_block_count` | Number of `HARD_BLOCK` events in window |
