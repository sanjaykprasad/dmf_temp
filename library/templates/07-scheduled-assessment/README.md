# Template 07 — Scheduled Assessment

**Pattern:** Time-based trigger → condition evaluation → defer / schedule intervention / escalate.

**Compatible with:** DMFL v0.1+

---

## Verdict semantics (reversed from other patterns)

In this template, PROCEED means **defer** — the condition is acceptable and the next assessment can proceed on schedule. This is the opposite intuition from anomaly-action patterns where PROCEED means "take the action."

| Verdict | Meaning |
|---|---|
| PROCEED | Condition acceptable — defer to next scheduled assessment |
| HOLD | Condition degraded — schedule intervention before next interval |
| ESCALATE | Deterioration faster than schedule anticipated — urgent human review |

The `ttl` is set to equal the assessment interval. The verdict is valid until the next assessment fires.

---

## Schedule configuration

```yaml
# Interval-based (every N days/hours)
event_trigger:
  type: SCHEDULE
  schedule:
    interval: "P7D"      # Every 7 days

# Cron-based (specific time)
event_trigger:
  type: SCHEDULE
  schedule:
    cron: "0 6 * * 1"   # Every Monday at 06:00 UTC
```

---

## Placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__ASSESSMENT_INTERVAL__` | `event_trigger.schedule.interval`, `ttl` | How often to assess | `P7D`, `P30D`, `P1D` |
| `__CONDITION_MODEL_ID__` | `inputs[0].source_ref`, `inputs[2].source_ref`, lineage | Condition/degradation model ID | `mdl-valve-condition-v2` |
| `__CONDITION_SCORE_FIELD__` | `inputs[0].field` | Dot-path to score in model output | `predictions.condition_score` |
| `__TREND_FIELD__` | `inputs[2].field` | Dot-path to trend in model output | `predictions.trend_per_period` |
| `__INTERVENTION_HISTORY_SIGNAL_ID__` | `inputs[1].source_ref`, lineage | Days-since-maintenance signal ID | `sig-valve-days-since-service` |
| `__CONDITION_ACCEPTANCE_THRESHOLD__` | `criteria[0].expression` | Max acceptable condition score | `0.60` |
| `__MAX_INTERVENTION_INTERVAL_DAYS__` | `criteria[1].expression` | Maximum days between interventions | `180` |
| `__TREND_CONCERN_THRESHOLD__` | `criteria[2].expression` | Max acceptable trend rate | `0.01` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version | `2.0.1` |
