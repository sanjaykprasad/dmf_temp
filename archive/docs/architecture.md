# Architecture

DMF is structured as four interdependent components. Each has a distinct responsibility and audience. Together they form a complete lifecycle system — from authoring a decision definition to executing it in production and querying its history.

---

## Components

=== "DMFL"
    **Decision Modeling Framework Language**

    The authoring grammar. DMFL is a declarative, human-readable language for expressing Decision Unit definitions. A DMFL document describes what a decision is — its identity, triggers, inputs, evaluation criteria, verdict policy, escalation rules, and lineage requirements.

    DMFL is to decisions what OpenAPI is to APIs: a portable, version-controlled contract that decouples definition from execution.

=== "DMFS"
    **Decision Modeling Framework Specification**

    The behavioral contract. DMFS defines what must happen when a conformant runtime processes a DMFL file. It is normative — any runtime claiming DMF conformance must implement DMFS exactly.

    DMFS is to DMFL what ANSI SQL is to a SQL dialect: the specification that makes DMFL definitions portable across any conformant runtime.

=== "DMFT"
    **Decision Modeling Framework Toolchain**

    The operational layer. DMFT is the collection of tools that decision engineers, DevOps practitioners, and operators use to validate, resolve, diff, and audit Decision Units throughout their lifecycle. CLI-first. No LLM dependency. Runs in CI/CD pipelines.

=== "DMFR"
    **Decision Modeling Framework Runtime**

    The execution engine — and the human interface to it. DMFR has two deployment profiles that serve different audiences:

    - **DMFR Engine** — the headless execution engine. Loads DMFL definitions, runs the DMFS resolution algorithm, manages Decision Objects, emits VerdictEvents, persists lineage.
    - **DMFR Studio** — the web-based authoring and comprehension surface. LLM-assisted. Translates DMFL definitions into plain language for domain experts. Guides SMEs through Decision Unit authoring without requiring YAML knowledge. Produces DMFL output that is validated against DMFS invariants and ready for DMFT pipeline entry.

    Studio is part of DMFR because it must deeply understand all three other components — DMFL to produce valid definitions, DMFS to enforce correct behavior during generation, DMFT to ensure output passes the toolchain checks. It is the human interface to the runtime system, deployed separately from the engine but belonging to the same component family.

---

## Separation of concerns

| Component | Deployment | Primary audience |
|---|---|---|
| DMFL | Document / version-controlled file | Decision authors, domain engineers, safety engineers |
| DMFS | Specification document | Runtime implementers, conformance testers |
| DMFT | CLI tools, CI/CD pipeline | DevOps, MLOps, pipeline engineers |
| DMFR Engine | Edge gateway or cloud server | Platform operators, embedded systems engineers |
| DMFR Studio | Web application, internal portal | SMEs, process engineers, reliability engineers |

The separation is deliberate. You can open-source DMFL and DMFS while keeping DMFR proprietary. Multiple DMFR Engine implementations — cloud, edge — can all conform to the same DMFS. Decision authors use DMFR Studio without knowing YAML. The engine executes without knowing about the Studio.

---

## Component interaction

```
Domain SME / Process Engineer
    │
    ▼
DMFR Studio          — guided form + LLM translation
    │  produces .dmf.yaml
    ▼
DMFT validate        — DMFS invariant checks, schema conformance
    │  passes
    ▼
DMFT publish         — versioned, registered
    │
    ▼
DMFR Engine deploy   — loads DMFL, instantiates Decision Object
    │
    ▼
DMFR Engine execute  — event → criteria → VerdictRecord → VerdictEvent
    │
    ▼
DMFT audit / DMFR Query API — history, health, lineage
    │
    ▼
DMFR Studio explain  — SME reviews verdict behavior in plain language
```

DMFL definitions are **portable artifacts** — they carry no runtime state. DMFR Engine instantiates them into **Decision Objects**. DMFT validates and operates on them throughout the lifecycle. DMFR Studio makes the whole system accessible to the domain experts whose knowledge the decisions encode.

---

## The DMFR Studio design principle

DMFR Studio understands all three other components but belongs to none of them:

- It knows **DMFL** — it produces structurally valid Decision Unit definitions
- It enforces **DMFS** — the JS validator runs the same invariant checks as `dmf-validate`
- It targets **DMFT** — its output is designed to pass the full toolchain pipeline

It is not DMFT because it has no place in CI/CD and carries an LLM dependency. It is not a separate fifth component because its purpose is inseparable from the runtime system it produces definitions for. It is the human face of DMFR — the surface through which domain expertise enters the framework.

!!! note "LLM configuration"
    DMFR Studio connects to any OpenAI-compatible LLM endpoint — Anthropic, Azure OpenAI, AWS Bedrock, Ollama, vLLM. The LLM is a translator and generator; DMFS invariant checking runs in JavaScript with no LLM involvement. See [Studio — LLM Configuration](./dmfr/studio-llm.md).

---

## Three layers foundation

Every Decision Unit in DMF spans the three layers of the industrial AI stack:

| Layer | Artifact | Role in DMF |
|---|---|---|
| Data Model | Signals, schemas | Raw inputs: sensor readings, events, time-series |
| AI Model | Inference outputs | Scored predictions: anomaly scores, probabilities |
| **Decision Model** | **DMF Decision Unit** | **Verdict + confidence + lineage + escalation** |

A Decision Unit consumes from the Data and AI layers and produces at the Decision Model layer. This is enforced in DMFL: every Decision Unit must declare `layer: DECISION`.
