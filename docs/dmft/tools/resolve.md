# dmf-resolve

Local decision resolver. Given a DMFL file and a JSON context of resolved input values, runs the full [DMFS resolution algorithm](../../dmfs/resolution-algorithm.md) and returns a `VerdictRecord`.

Primary use case: unit-testing Decision Units before deployment.

---

## Usage

```bash
dmf-resolve [OPTIONS] <du_file> --context <context_file>
```

```bash
# Basic resolve
dmf-resolve compressor-shutdown.dmf.yaml --context context.json

# With explanation — populates rationale strings in output
dmf-resolve compressor-shutdown.dmf.yaml --context context.json --explain

# Dry run — evaluate without emitting a VerdictEvent
dmf-resolve compressor-shutdown.dmf.yaml --context context.json --dry-run

# JSON output for test assertions
dmf-resolve compressor-shutdown.dmf.yaml --context context.json --output json
```

---

## Options

| Flag | Description |
|---|---|
| `--context <file>` | JSON file containing resolved input values keyed by `input.name`. Required. |
| `--explain` | Include per-criterion rationale strings in output. |
| `--dry-run` | Evaluate and return `VerdictRecord` without emitting a `VerdictEvent`. |
| `--output` | `human` \| `json` \| `yaml`. Default: `human`. |

---

## Context file format

```json
{
  "anomaly_score": 0.87,
  "bearing_temp_c": 88.3,
  "vibration_rms": 9.2,
  "oil_pressure_bar": 2.1
}
```

For `DECISION_VERDICT` inputs, include the upstream verdict:

```json
{
  "instrument_validity_verdict": {
    "verdict": "PROCEED",
    "confidence": 0.91
  }
}
```

---

## Output (human)

```
Decision Unit : Compressor Anomaly Shutdown Decision
Version       : 1.2.0
Timestamp     : 2026-03-22T10:14:33Z

VERDICT       : PROCEED
Confidence    : 0.84

Criteria results:
  c1_anomaly_severity   PASS   contribution: 0.45   value: 0.87
  c2_bearing_temp       PASS   contribution: 0.30   value: 88.3
  c3_vibration          PASS   contribution: 0.15   value: 9.2
  c4_oil_pressure       PASS   contribution: 0.10   value: 2.1

Escalation    : not triggered
TTL expires   : 2026-03-22T10:17:33Z
```

---

## Use in testing

```bash
# Assert verdict in a shell test
VERDICT=$(dmf-resolve my.dmf.yaml --context nominal.json --output json | jq -r '.verdict')
[ "$VERDICT" = "PROCEED" ] || exit 1

# Assert escalation triggers correctly
VERDICT=$(dmf-resolve my.dmf.yaml --context low-confidence.json --output json | jq -r '.verdict')
[ "$VERDICT" = "ESCALATE" ] || exit 1
```
