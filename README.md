# DMF — Decision Modeling Framework

> A structured system for defining, executing, and auditing decisions made by industrial AI systems across the edge-cloud continuum.

[![Status](https://img.shields.io/badge/status-draft-orange)](https://github.com/your-org/dmf)
[![Version](https://img.shields.io/badge/version-0.1.0-blue)](https://github.com/your-org/dmf/releases)
[![License](https://img.shields.io/badge/license-proprietary-red)](./LICENSE)
[![CI](https://github.com/your-org/dmf/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/dmf/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-mkdocs-teal)](https://your-org.github.io/dmf/)

---

## What is DMF?

Most industrial AI systems produce predictions. Very few define — explicitly and traceably — what happens next, why, and under what conditions a human must be involved.

DMF fills that gap. A **Decision Unit** is a declarative, versionable, auditable definition that carries the complete contract between an AI inference and an industrial action:

```yaml
dmf_version: "0.1"
id: "3f8a1c2d-4e5b-6789-abcd-ef0123456701"
name: "Compressor Anomaly Shutdown Decision"
domain: INDUSTRIAL_OT
layer: DECISION

event_trigger:
  type: MODEL_OUTPUT
  source: "mdl-compressor-health-v3"
  condition: "confidence >= 0.70"

criteria:
  - id: "c1_anomaly_severity"
    input_ref: anomaly_score
    expression: "value >= 0.80"
    weight: 0.45
    rationale: "Anomaly score {value} exceeds threshold 0.80"
    on_fail: REDUCE_CONFIDENCE

escalation:
  threshold_escalation:
    enabled: true
    below: 0.65
  escalation_target: HUMAN_QUEUE
  fallback_verdict: HOLD
```

---

## Four components

| Component | Role |
|---|---|
| **DMFL** | The language — how you write a Decision Unit |
| **DMFS** | The specification — what a conformant runtime must do |
| **DMFT** | The toolchain — validate, resolve, diff, audit (CLI, CI/CD, no LLM) |
| **DMFR Engine** | The execution engine — where Decision Objects run |
| **DMFR Studio** | The authoring surface — how SMEs participate without writing YAML |

DMFR has two deployment profiles: the **Engine** runs headless on an edge gateway or cloud server; **Studio** runs as a web application where engineers and domain experts work. Both belong to DMFR because both must deeply understand DMFL, DMFS, and DMFT to function.

---

## Repository structure

```
dmf/
├── docs/                    # Specification (MkDocs — mkdocs serve)
│   ├── dmfl/                # Language reference
│   ├── dmfs/                # Spec, conformance, resolution algorithm
│   ├── dmft/                # Toolchain docs (one page per tool)
│   └── dmfr/                # Runtime docs, Query API, profiles, Studio
│
├── schema/
│   └── v0.1/
│       ├── dmf-schema.yaml  # Canonical annotated DMFL schema (human-authored)
│       └── dmf-schema.json  # Generated from Pydantic models — do not edit by hand
│
├── library/                 # Decision Unit library
│   ├── examples/            # Worked .dmf.yaml definitions
│   ├── contexts/            # JSON resolve contexts for testing
│   └── templates/           # Eight reusable decision pattern templates
│
├── src/                     # Python implementation
│   ├── dmf/                 # Shared models (Pydantic v2) and YAML loader
│   ├── dmft/                # Toolchain: validate, resolve, diff, audit
│   └── dmfr/                # Engine: event bus, lineage, Query API, runtime
│
├── studio/                  # DMFR Studio — React web application
│   └── DMFStudio.jsx        # Single-component implementation (v0.1)
│
├── tests/                   # pytest suite
│
├── .github/
│   ├── CODEOWNERS
│   ├── pull_request_template.md
│   ├── ISSUE_TEMPLATE/
│   └── workflows/
│       ├── ci.yml           # lint + pytest + schema sync + docs build + integration
│       └── deploy-docs.yml
│
├── mkdocs.yml
├── pyproject.toml
└── Makefile
```

---

## Getting started

### Read the specification

```bash
pip install mkdocs-material
mkdocs serve
# → http://127.0.0.1:8000
```

Start at `docs/index.md` → `docs/architecture.md` → `docs/dmfl/constructs.md`.

### Install the toolchain

```bash
pip install -e ".[dev]"
```

### Validate a Decision Unit

```bash
dmf-validate examples/compressor-shutdown.dmf.yaml
```

### Resolve against a test context

```bash
# Nominal — should produce PROCEED
dmf-resolve examples/compressor-shutdown.dmf.yaml \
  --context examples/contexts/compressor-nominal.json --explain

# Bearing temp critical — should produce ABORT
dmf-resolve examples/compressor-shutdown.dmf.yaml \
  --context examples/contexts/compressor-hard-block.json --explain
```

### Run the tests

```bash
pytest tests/ -v
```

### Start the edge gateway runtime (dev mode — no broker needed)

```bash
dmfr start --du-dir library/examples/ --no-mqtt
# Query API → http://localhost:8765
curl http://localhost:8765/decisions
curl http://localhost:8765/graph
```

### Run DMFR Studio

```bash
# In a React project — place studio/DMFStudio.jsx in src/
# then import and render:
import DMFStudio from './DMFStudio'
<DMFStudio />

# Configure in Settings: endpoint, API key, model
# Works with Anthropic, OpenAI, Ollama, vLLM, or any OpenAI-compatible API
```

---

## Toolchain reference

| Command | Purpose |
|---|---|
| `dmf-validate <path>` | Validate one file or directory. Stages: YAML, schema, invariants, graph, quality. |
| `dmf-resolve <du> --context <json>` | Run the DMFS resolution algorithm locally against a JSON context. |
| `dmf-diff <v1> <v2>` | Classify changes as MAJOR/MINOR/PATCH. `--gate` exits 1 on breaking changes. |
| `dmf-audit query` | Query local verdict history by DU, verdict type, time range, escalation status. |
| `dmf-audit health` | Compute escalation rate, confidence distribution, hard-block count over a window. |
| `dmfr start` | Start the edge gateway runtime. Loads DUs, connects MQTT, starts Query API. |
| `dmfr status` | Query a running DMFR instance via the Query API. |

---

## Key design decisions

**Schema sync** — `schema/v0.1/dmf-schema.json` is generated from the Pydantic models in `src/dmf/models.py`. CI enforces they stay in sync. Never edit the JSON schema by hand — edit `models.py` or `dmf-schema.yaml` and run `make schema`.

**src/ layout** — all Python source lives under `src/`. This prevents the common mistake of importing uninstalled package source during testing. Run `pip install -e ".[dev]"` once after cloning.

**DMFT uses DMFR's resolver** — `dmf-resolve` and the DMFR runtime both call the same `Resolver` class in `src/dmft/resolve/resolver.py`. There is exactly one implementation of the DMFS resolution algorithm.

**Stub → production boundary** — two components have clearly marked production stubs:
- `MQTTAdapter` in `src/dmfr/eventbus/mqtt.py` — uncomment `asyncio_mqtt.Client` calls when a broker is available.
- `_forward_to_cloud()` in `src/dmfr/lineage/store.py` — replace with HTTP POST to your cloud lineage endpoint.

---

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md). All changes require a pull request. No direct commits to `main`.

Branch protection requires CI to pass before merge. The schema sync check will fail if `dmf-schema.json` is out of date.

---

## Status

**v0.1 DRAFT** — proprietary IP, not for distribution.
Open-source release of DMFL and DMFS is planned. See [roadmap](./docs/roadmap.md).

---

## License

Proprietary. See [LICENSE](./LICENSE).

