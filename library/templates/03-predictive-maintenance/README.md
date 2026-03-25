# Template 03 — Predictive Maintenance

**Pattern:** Degradation model + RUL estimate → schedule now / soon / defer / monitor.

**Compatible with:** DMFL v0.1+

PROCEED = schedule maintenance now. HOLD = continue monitoring (most common verdict for healthy assets). ESCALATE = degradation accelerating faster than model predicted.

No HARD_BLOCK criteria. No abort_conditions. This is the only core template where HOLD is the expected steady-state verdict for a healthy, operational asset.

## Key placeholders

| Placeholder | Example |
|---|---|
| `__DEGRADATION_MODEL_ID__` | `mdl-pump-rul-v3` |
| `__DEGRADATION_SCORE_FIELD__` | `predictions.degradation_score` |
| `__RUL_FIELD__` | `predictions.rul_days` |
| `__TREND_FIELD__` | `predictions.degradation_rate_per_day` |
| `__MAINTENANCE_HISTORY_SIGNAL_ID__` | `sig-pump-12a-last-maintenance-days` |
| `__IMMEDIATE_ACTION_DAYS__` | `7` |
| `__DEGRADATION_ACTION_THRESHOLD__` | `0.70` |
| `__TREND_RATE_THRESHOLD__` | `0.02` |
| `__MAINTENANCE_INTERVAL_DAYS__` | `180` |
| `__MODEL_VERSION__` | `3.0.1` |
| `__DEBOUNCE_DURATION__` | `PT30M` |
| `__ESCALATION_TIMEOUT__` | `PT4H` |
| `__RETENTION_PERIOD__` | `P730D` |
| `__TTL__` | `PT1H` |

## Full placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__SHORT_HORIZON__` | `description` | Near-term action horizon in days | `7` |
| `__LONG_HORIZON__` | `description` | Long-term defer horizon in days | `30` |
| `__DEGRADATION_MODEL_ID__` | trigger source, input refs, lineage | Degradation/RUL model ID | `mdl-pump-rul-v3` |
| `__DEGRADATION_SCORE_FIELD__` | `inputs[0].field` | Dot-path to degradation score | `predictions.degradation_score` |
| `__RUL_FIELD__` | `inputs[1].field` | Dot-path to RUL estimate | `predictions.rul_days` |
| `__TREND_FIELD__` | `inputs[2].field` | Dot-path to trend rate | `predictions.degradation_rate_per_day` |
| `__MAINTENANCE_HISTORY_SIGNAL_ID__` | `inputs[3].source_ref`, lineage | Last-maintenance signal ID | `sig-pump-12a-last-maintenance-days` |
| `__IMMEDIATE_ACTION_DAYS__` | `criteria[0].expression`, rationale | RUL immediate-action window | `7` |
| `__DEGRADATION_ACTION_THRESHOLD__` | `criteria[1].expression`, rationale | Degradation severity threshold | `0.70` |
| `__TREND_RATE_THRESHOLD__` | `criteria[2].expression`, rationale | Trend acceleration threshold | `0.02` |
| `__MAINTENANCE_INTERVAL_DAYS__` | `criteria[3].expression`, rationale | Maximum maintenance interval | `180` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version | `3.0.1` |
