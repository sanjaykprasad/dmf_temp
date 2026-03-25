# Template 01 — Anomaly → Action

**Pattern:** AI model scores equipment health → score crossing a threshold drives a shutdown, alert, or hold decision.

**Compatible with:** DMFL v0.1+

---

## When to use this template

Use this template when you have a trained health or anomaly model whose output score should drive an operational action, and you want to corroborate that score with direct sensor readings before acting.

The pattern is appropriate when:
- An ML model produces a continuous score in [0.0, 1.0] representing health or anomaly severity
- You have 2–4 physical sensor readings that should corroborate the model's conclusion
- At least one physical signal has a hard safety limit above which action is mandatory regardless of confidence
- Autonomous action is acceptable when confidence is high; human confirmation is needed when confidence is borderline

**Do not use this template when:**
- The model is not involved — use `02-safety-interlock` for pure physical limit decisions
- Every activation must involve a human — use `06-human-confirmation-gate`
- The decision depends on a verdict from another Decision Unit — use `08-cascade-decision`

---

## Placeholder reference

Every `__PLACEHOLDER__` in `template.dmf.yaml` must be replaced before use.

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__DU_UUID__` | `id` | UUID v4 — globally unique | `uuidgen` output |
| `__ASSET_TYPE__` | `name` | Equipment type for the name | `Pump-12A`, `Compressor C-01` |
| `__ASSET_ID__` | `description`, `tags.asset` | Asset identifier | `PUMP-12A`, `COMP-C01` |
| `__MODEL_ID__` | `event_trigger.source`, `inputs[0].source_ref`, `lineage.model_refs[0].id` | Model registry ID | `mdl-pump-health-v2` |
| `__MODEL_VERSION__` | `lineage.model_refs[0].version` | Model version at DU definition time | `2.1.0` |
| `__MODEL_OUTPUT_FIELD__` | `inputs[0].field` | Dot-path to score in model output | `predictions.anomaly_score` |
| `__TRIGGER_CONFIDENCE_THRESHOLD__` | `event_trigger.condition` | Min model confidence to activate | `0.70` |
| `__DEBOUNCE_DURATION__` | `event_trigger.debounce` | ISO 8601 duration | `PT2M` |
| `__SIGNAL_1_ID__` | `inputs[1].source_ref`, `lineage.data_sources[0]` | Signal/tag ID | `sig-pump-12a-bearing-temp` |
| `__SIGNAL_1_UNIT__` | `inputs[1].unit` | Engineering unit | `degC` |
| `__SIGNAL_1_NAME__` | `criteria[1].name`, `criteria[1].rationale` | Signal display name | `Bearing Temperature` |
| `__SIGNAL_1_DESCRIPTION__` | `inputs[1].description` | What it measures | `Drive-end bearing temperature` |
| `__SIGNAL_1_EXPRESSION__` | `criteria[1].expression` | Criterion expression | `value <= 95.0` |
| `__THRESHOLD_SIGNAL_1__` | `criteria[1].rationale` | Threshold value for rationale text | `95.0` |
| `__SIGNAL_2_ID__` | `inputs[2].source_ref`, `lineage.data_sources[1]` | Second signal ID | `sig-pump-12a-vibration` |
| `__SIGNAL_2_UNIT__` | `inputs[2].unit` | Engineering unit | `mm/s` |
| `__SIGNAL_2_NAME__` | `criteria[2].name`, `criteria[2].rationale` | Signal display name | `Vibration RMS` |
| `__SIGNAL_2_DESCRIPTION__` | `inputs[2].description` | What it measures | `Drive-end RMS vibration` |
| `__SIGNAL_2_EXPRESSION__` | `criteria[2].expression` | Criterion expression | `value >= 7.1` |
| `__THRESHOLD_SIGNAL_2__` | `criteria[2].rationale` | Threshold value | `7.1` |
| `__SIGNAL_3_ID__` | `inputs[3].source_ref`, `lineage.data_sources[2]` | Third signal ID | `sig-pump-12a-oil-pressure` |
| `__SIGNAL_3_UNIT__` | `inputs[3].unit` | Engineering unit | `bar` |
| `__SIGNAL_3_NAME__` | `criteria[3].name`, `criteria[3].rationale` | Signal display name | `Oil Pressure` |
| `__SIGNAL_3_DESCRIPTION__` | `inputs[3].description` | What it measures | `Lube oil supply pressure` |
| `__SIGNAL_3_EXPRESSION__` | `criteria[3].expression` | Criterion expression | `value >= 1.8` |
| `__THRESHOLD_SIGNAL_3__` | `criteria[3].rationale` | Threshold value | `1.8` |
| `__THRESHOLD_ANOMALY_SCORE__` | `criteria[0].expression`, `criteria[0].rationale` | Anomaly score threshold | `0.80` |
| `__PROCEED_THRESHOLD__` | `verdict_policy.proceed_threshold` | Min confidence for PROCEED | `0.80` |
| `__HOLD_THRESHOLD__` | `verdict_policy.hold_threshold` | Min confidence for HOLD | `0.55` |
| `__ESCALATION_CONFIDENCE_THRESHOLD__` | `escalation.threshold_escalation.below` | Confidence below which to escalate | `0.65` |
| `__ESCALATION_TIMEOUT__` | `escalation.timeout` | Max wait for human response | `PT10M` |
| `__RETENTION_PERIOD__` | `lineage.retention` | Lineage retention window | `P365D` |
| `__TTL__` | `ttl` | Verdict validity window | `PT5M` |
| `__SITE_NAME__` | `tags.site` | Facility name | `Downstream-Processing-Unit-4` |
| `__SYSTEM_NAME__` | `tags.system` | Subsystem | `Gas-Compression-Train-1` |
| `__OWNER_EMAIL__` | `tags.owner` | Responsible team | `rotating-equipment@ops` |
| `__CRITICALITY__` | `tags.criticality` | HIGH / MEDIUM / LOW | `HIGH` |
| `__REGULATORY_STANDARD__` | `tags.regulatory` | Applicable standard | `ISO 13849` |

---

## Adaptation guide

### Safe to change
- All threshold values — adjust to match your asset's operational envelope
- Debounce and TTL — adjust to match signal dynamics
- `escalation_target` — change to `DUAL_APPROVAL` for higher-consequence decisions
- `capture_mode` — change to `SUMMARY` if edge storage is constrained
- Adding a fourth physical signal — add `c5` with weight drawn from `c3`/`c4`
- `fallback_verdict` — change to `ABORT` if inaction during timeout is more dangerous than stopping

### Think carefully before changing
- `c2` `on_fail: HARD_BLOCK` — this is the physical safety stop. Changing to `REDUCE_CONFIDENCE` means the system could PROCEED even when the hard limit is breached
- `c4` `on_fail: ESCALATE` — this routes ambiguous failures to a human. Changing to `REDUCE_CONFIDENCE` means low oil pressure (or equivalent) could result in autonomous action

### Do not change without a new template
- The fundamental pattern: model score + physical corroboration + hard stop
- Using a non-MODEL_OUTPUT trigger — different trigger types are different patterns
- Removing the HARD_BLOCK criterion entirely — see `03-predictive-maintenance` for a pattern without hard stops

---

## Weight guidance

The default weights (0.45 / 0.30 / 0.15 / 0.10) assume the AI model is well-validated for this asset class and the physical signals are secondary corroboration.

Adjust when:
- **Model is less mature:** reduce c1 to 0.30–0.35, redistribute to c2/c3
- **Physical limit is the primary concern:** increase c2 to 0.40–0.45, reduce c1
- **Four signals of equal importance:** use 0.30 / 0.25 / 0.25 / 0.20
- **Only two signals available:** use 0.55 / 0.45 or 0.60 / 0.40

All weights must sum to 1.0 (±0.001). Run `dmf-validate` after any weight change.

---

## Known instantiations

- `library/examples/compressor-shutdown.dmf.yaml` — Gas Compressor C-01, rotating equipment context
