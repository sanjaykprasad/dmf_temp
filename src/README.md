# dmf-toolchain

Python implementation of the **Decision Modeling Framework** — DMFT toolchain and DMFR edge gateway runtime.

```
dmf/      Shared models and loader (Pydantic v2, YAML)
dmft/     Toolchain: validate, resolve, diff, audit
dmfr/     Edge gateway runtime: engine, MQTT, lineage, Query API
tests/    pytest suite
```

---

## Install

```bash
pip install -e ".[dev]"
```

---

## DMFT — Toolchain

### dmf-validate

Validate one or more DMFL Decision Unit files through five stages:
YAML syntax, JSON schema, DMFS semantic invariants, graph integrity, quality checks.

```bash
# Single file
dmf-validate decisions/compressor-shutdown.dmf.yaml

# Directory (enables cross-DU graph checks)
dmf-validate decisions/

# CI mode — strict, JSON output, exit 1 on any error
dmf-validate --mode strict --output json decisions/
```

### dmf-resolve

Run the DMFS resolution algorithm locally against a JSON context.
Primary use case: unit-testing Decision Units before deployment.

```bash
dmf-resolve decisions/compressor-shutdown.dmf.yaml \
  --context examples/contexts/compressor-nominal.json \
  --explain

# Dry-run: evaluate without emitting a VerdictEvent
dmf-resolve decisions/compressor-shutdown.dmf.yaml \
  --context examples/contexts/compressor-hard-block.json \
  --dry-run --output json
```

### dmf-diff

Compare two versions of a Decision Unit. Classify every change as
MAJOR (breaking), MINOR, or PATCH per DMFS versioning rules.

```bash
dmf-diff decisions/v1/compressor-shutdown.dmf.yaml \
         decisions/v2/compressor-shutdown.dmf.yaml

# CI gate — exit 1 if breaking changes
dmf-diff --gate v1.dmf.yaml v2.dmf.yaml
```

### dmf-audit

Query verdict history and compute health metrics from the local audit store.

```bash
# Query all ESCALATEs in March
dmf-audit query --verdict ESCALATE --since 2026-03-01T00:00:00Z

# Health metrics for a DU over the last 30 days
dmf-audit health --decision-id 3f8a1c2d-... --window P30D

# JSON output for downstream processing
dmf-audit query --escalated-only --output json
```

---

## DMFR — Edge Gateway Runtime

```bash
# Start the runtime (loads all .dmf.yaml from ./decisions, connects MQTT)
dmfr start --du-dir ./decisions --mqtt-host localhost --api-port 8765

# Development mode — no MQTT broker required
dmfr start --du-dir ./decisions --no-mqtt

# Check status of a running instance
dmfr status

# Validate Decision Units without starting the runtime
dmfr validate ./decisions
```

The Query API is available at `http://localhost:8765` once started:

```bash
curl http://localhost:8765/decisions
curl http://localhost:8765/decisions/{id}/verdicts/latest
curl http://localhost:8765/graph

# On-demand resolve
curl -X POST http://localhost:8765/decisions/{id}/resolve \
  -H "Content-Type: application/json" \
  -d '{"anomaly_score": 0.87, "bearing_temp_c": 88.3, ...}'
```

---

## Testing

```bash
pytest tests/ -v

# Specific suites
pytest tests/dmft/test_resolver.py -v
pytest tests/dmft/test_validator.py -v
pytest tests/dmft/test_diff.py -v
pytest tests/dmfr/test_engine.py -v
```

---

## Architecture

```
Event (MQTT)
    │
    ▼
EdgeDecisionEngine          ← dispatches events, checks debounce
    │
    ▼
EdgeDecisionObject.activate()
    │
    ├── Resolver.resolve()  ← DMFS algorithm (Steps 1-8)
    │       ├── Evaluate criteria expressions
    │       ├── Compute weighted confidence
    │       ├── Apply VerdictPolicy
    │       └── Check EscalationPolicy
    │
    ├── EdgeLineageStore.record()   ← NDJSON to ~/.dmf/lineage/
    └── MQTTAdapter.publish_verdict_event()  ← dmf/verdicts/{id}

Query API (FastAPI / uvicorn) reads from engine state and AuditStore.
```

---

## Dependencies

| Package | Use |
|---|---|
| `pydantic>=2.6` | Schema validation, model serialization |
| `pyyaml>=6.0` | DMFL YAML parsing |
| `click>=8.1` | CLI framework |
| `rich>=13.7` | Terminal output |
| `fastapi>=0.110` | Query API |
| `uvicorn>=0.27` | ASGI server |
| `asyncio-mqtt>=0.16` | MQTT event bus |

---

## Stub → Production notes

Two components have production stubs clearly marked in code:

**MQTTAdapter** (`dmfr/eventbus/mqtt.py`) — the `asyncio_mqtt.Client` calls are commented in with `# ── Production implementation ──` blocks. Uncomment and remove the stub when a broker is available.

**Cloud lineage forwarding** (`dmfr/lineage/store.py`) — `_forward_to_cloud()` logs and returns. Replace with an HTTP POST to your cloud lineage endpoint.

All other components (engine, resolver, validator, differ, audit store, Query API) are fully implemented.
