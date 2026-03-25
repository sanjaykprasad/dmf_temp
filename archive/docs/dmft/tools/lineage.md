# dmf-lineage

Lineage tracker and query utility. Records `VerdictRecord`s with provenance context, traverses lineage chains, and exports lineage graphs in multiple formats.

---

## Commands

### `record`

Persist a VerdictRecord to the lineage store.

```bash
dmf-lineage record verdict-record.json
dmf-lineage record verdict-record.json --store cloud
```

### `query`

Query lineage records.

```bash
# Filter by decision ID
dmf-lineage query --decision-id 3f8a1c2d-...

# All ESCALATEs in the last 24 hours
dmf-lineage query --verdict ESCALATE --since 2026-03-21T00:00:00Z

# By asset tag
dmf-lineage query --asset COMP-C01 --since 2026-03-01T00:00:00Z
```

| Flag | Description |
|---|---|
| `--decision-id` | Filter by Decision Unit ID |
| `--verdict` | `PROCEED` \| `HOLD` \| `ESCALATE` \| `ABORT` |
| `--since` | ISO 8601 lower bound |
| `--until` | ISO 8601 upper bound |
| `--asset` | Filter by `tags.asset` value |

### `trace`

Walk the full lineage chain from a verdict back to source signals.

```bash
dmf-lineage trace <verdict_record_id>
```

Follows `DECISION_VERDICT` input chains across DU boundaries. Terminates at `DATA_MODEL` inputs. Resolves model references if a registry is configured.

### `export`

Export a lineage chain in a portable format.

```bash
dmf-lineage export <verdict_record_id> --format mermaid
dmf-lineage export <verdict_record_id> --format json-ld
dmf-lineage export <verdict_record_id> --format csv
```

| Format | Description |
|---|---|
| `json-ld` | W3C PROV-compatible provenance graph |
| `mermaid` | Mermaid diagram — paste directly into Markdown |
| `csv` | Tabular lineage chain for spreadsheet analysis |
| `dot` | Graphviz DOT format for visual rendering |

### `prune`

Remove lineage records that have exceeded their retention window.

```bash
dmf-lineage prune --dry-run    # see what would be removed
dmf-lineage prune --force      # skip confirmation
```

---

## Capture modes

The `lineage.capture_mode` in a DMFL file determines what is stored per verdict:

| Mode | Stored | Notes |
|---|---|---|
| `FULL` | Complete input snapshot + all criterion results + verdict | Required for compliance and safety-critical contexts |
| `SUMMARY` | Criterion results + verdict; no raw input values | Use when cloud storage is constrained |
| `HASH_ONLY` | SHA-256 of inputs + verdict | Edge-friendly. Tamper-evident but not reconstructable. |

---

## Mermaid export example

```bash
dmf-lineage export abc123 --format mermaid
```

```
graph TD
    sig-comp-01-bearing-temp --> c2_bearing_temp
    sig-comp-01-vibration-rms --> c3_vibration
    mdl-compressor-health-v3 --> c1_anomaly_severity
    c1_anomaly_severity --> verdict[PROCEED 0.84]
    c2_bearing_temp --> verdict
    c3_vibration --> verdict
```
