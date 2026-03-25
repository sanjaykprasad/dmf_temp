# Template 05 — Instrument Validity

**Pattern:** Verify an instrument is trustworthy before its readings are used downstream.

**Compatible with:** DMFL v0.1+

Almost always used as an upstream DU consumed via `DECISION_VERDICT` input in template 08 (cascade decision). PROCEED = trusted. HOLD = suspect (downstream escalates). ABORT = failed (downstream must not act autonomously).

## Key placeholders
| Placeholder | Example |
|---|---|
| `__INSTRUMENT_ID__` | `PT-404A` |
| `__PRIMARY_MEASUREMENT_SIGNAL_ID__` | `sig-rx04-pressure-pt404a` |
| `__ROC_SIGNAL_ID__` | `sig-rx04-pressure-pt404a-roc` |
| `__CALIBRATION_STATUS_SIGNAL_ID__` | `sig-pt404a-calibration-status` |
| `__REDUNDANT_MEASUREMENT_SIGNAL_ID__` | `sig-rx04-pressure-pt404b` |
| `__MEASUREMENT_UNIT__` | `bar` |
| `__MIN_ENGINEERING_RANGE__` | `0.0` |
| `__MAX_ENGINEERING_RANGE__` | `25.0` |
| `__MAX_PLAUSIBLE_ROC__` | `2.0` |
| `__REDUNDANT_LOWER_BOUND__` | `16.0` |
| `__REDUNDANT_UPPER_BOUND__` | `22.0` |
| `__TRIGGER_CONDITION__` | `value > 0.0` |
