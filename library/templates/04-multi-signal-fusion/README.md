# Template 04 — Multi-Signal Fusion

**Pattern:** N independent signals must agree before action. No single source is authoritative.

**Compatible with:** DMFL v0.1+

Key feature: COMPOSITE trigger with OR logic fires when any signal crosses its individual threshold. The criteria then determine whether the overall fusion warrants action. Equal weights (0.25 each for 4 signals) make the hierarchy flat — no single source overrides the others.

---

## When to use

Use when you have multiple independent condition indicators and a false positive from any single signal would cause unnecessary action. The fusion pattern reduces false positives by requiring consensus.

**Do not use when:** one signal has a hard physical safety limit — use template 01 (anomaly-action) or 02 (safety-interlock) instead, which handle HARD_BLOCK criteria correctly.

---

## Threshold guidance

The `proceed_threshold` determines how many signals must agree:

| Signals | Required agreement | proceed_threshold |
|---|---|---|
| 3 signals | 2 of 3 | 0.67 |
| 3 signals | 3 of 3 | 1.00 (use UNANIMOUS strategy) |
| 4 signals | 2 of 4 | 0.50 |
| 4 signals | 3 of 4 | 0.75 (default) |
| 4 signals | 4 of 4 | 1.00 (use UNANIMOUS strategy) |
| 5 signals | 3 of 5 | 0.60 |
| 5 signals | 4 of 5 | 0.80 |

---

## Placeholder reference

See [GUIDE.md](../GUIDE.md) for common placeholders (`__DU_UUID__`, `__SITE_NAME__`, etc.).

| Placeholder | Field | Description | Example |
|---|---|---|---|
| `__SIGNAL_1_ID__` | trigger source, input ref, lineage | First signal/tag ID | `sig-pump-vibration-rms` |
| `__SIGNAL_1_UNIT__` | `inputs[0].unit` | Engineering unit | `mm/s` |
| `__SIGNAL_1_NAME__` | criterion name | Signal display name | `Vibration RMS` |
| `__SIGNAL_1_DESCRIPTION__` | input description | What it measures | `Drive-end RMS vibration` |
| `__SIGNAL_1_TRIGGER_CONDITION__` | sub_trigger condition | Individual trigger expression | `value >= 6.5` |
| `__SIGNAL_1_ACTION_EXPRESSION__` | criterion expression | Action threshold expression | `value >= 7.1` |
| `__SIGNAL_1_THRESHOLD__` | criterion rationale | Threshold value for rationale | `7.1` |
| `__SIGNAL_2_*__` | (same pattern for signal 2) | — | — |
| `__SIGNAL_3_*__` | (same pattern for signal 3) | — | — |
| `__SIGNAL_4_*__` | (same pattern for signal 4) | — | — |

Note: trigger condition thresholds (sub_triggers) should be lower than action thresholds (criteria). The trigger fires when any signal is entering the concern zone; the criteria determine whether the fusion confirms action.

---

## Adding a fifth signal

1. Add a fifth `inputs` entry.
2. Add criterion `c5_signal_5` with `weight: 0.20`.
3. Rebalance other weights: `0.20 / 0.20 / 0.20 / 0.20 / 0.20` (equal), or weight by signal reliability.
4. Add a fifth sub_trigger to the COMPOSITE event_trigger.
5. Add `__SIGNAL_5_ID__` to `lineage.data_sources`.
6. Run `dmf-validate` to confirm weights still sum to 1.0.

### Signal 2, 3, 4 placeholders

`__SIGNAL_2_*__`, `__SIGNAL_3_*__`, and `__SIGNAL_4_*__` follow exactly the same pattern as `__SIGNAL_1_*__`. Replace each with the corresponding values for each signal:

| Suffix | Description | Example (for each signal N) |
|---|---|---|
| `__SIGNAL_N_ID__` | Signal/tag ID | `sig-pump-oil-temperature` |
| `__SIGNAL_N_UNIT__` | Engineering unit | `degC` |
| `__SIGNAL_N_NAME__` | Display name | `Oil Temperature` |
| `__SIGNAL_N_DESCRIPTION__` | What it measures | `Lube oil temperature at pump inlet` |
| `__SIGNAL_N_TRIGGER_CONDITION__` | Individual trigger expression | `value >= 75.0` |
| `__SIGNAL_N_ACTION_EXPRESSION__` | Fusion criterion expression | `value >= 80.0` |
| `__SIGNAL_N_THRESHOLD__` | Threshold value for rationale text | `80.0` |

`__N__` in `description` is simply the number of signals (replace with `4`).
