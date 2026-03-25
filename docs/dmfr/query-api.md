# Query API

DMFR exposes a REST Query API for retrieving Decision Object state, verdict history, lineage, health metrics, and the live Decision Graph topology.

Available in full on the cloud profile. Limited local interface on the edge profile.

---

## Base URL

```
http://<dmfr-host>:<port>/api/v1
```

---

## Endpoints

### List Decision Objects

```
GET /decisions
```

Returns all loaded Decision Objects and their current state.

```json
[
  {
    "id": "3f8a1c2d-4e5b-6789-abcd-ef0123456701",
    "name": "Compressor Anomaly Shutdown Decision",
    "version": "1.2.0",
    "state": "ACTIVE",
    "domain": "INDUSTRIAL_OT",
    "tags": { "asset": "COMP-C01", "site": "Downstream-Processing-Unit-4" },
    "activation_count": 47,
    "last_activated": "2026-03-22T09:44:11Z"
  }
]
```

---

### Get Decision Object

```
GET /decisions/{id}
```

Returns the current state of a specific Decision Object, including its compiled definition summary and recent verdict distribution.

---

### Get verdict history

```
GET /decisions/{id}/verdicts?since=<ISO8601>&until=<ISO8601>&limit=50
```

Returns paginated verdict history for a Decision Unit.

---

### Get latest verdict

```
GET /decisions/{id}/verdicts/latest
```

Returns the most recent `VerdictRecord`. Returns `404` if the DU has never been activated.

---

### Get escalations

```
GET /decisions/{id}/escalations?status=active|resolved|timed_out
```

Returns active and historical escalations for a Decision Unit.

---

### Get lineage for a verdict

```
GET /decisions/{id}/lineage/{verdict_record_id}
```

Returns the full lineage chain for a specific verdict, including upstream DU chains and data source references.

---

### Get health metrics

```
GET /decisions/{id}/health?window=P7D
```

Returns decision health metrics over a configurable lookback window. See [dmf-audit health](../dmft/tools/audit.md) for the metrics schema.

---

### On-demand resolve

```
POST /decisions/{id}/resolve
Content-Type: application/json

{
  "anomaly_score": 0.87,
  "bearing_temp_c": 88.3,
  "vibration_rms": 9.2,
  "oil_pressure_bar": 2.1
}
```

Submit a context and get an immediate `VerdictRecord` without waiting for an event trigger. Useful for testing and what-if analysis. Does not emit a `VerdictEvent` by default (pass `?emit=true` to override).

---

### Decision Graph topology

```
GET /graph
```

Returns the current Decision Graph as a JSON adjacency list. Includes all loaded Decision Objects as nodes and `event_trigger` linkages as edges.

```json
{
  "nodes": [
    { "id": "du-instrument-validity-pt404a", "name": "PT-404A Instrument Validity" },
    { "id": "9e1d3f5a-...", "name": "Reactor Vessel Pressure Relief Decision" }
  ],
  "edges": [
    {
      "from": "du-instrument-validity-pt404a",
      "to": "9e1d3f5a-...",
      "via": "DECISION_VERDICT"
    }
  ]
}
```
