# DMFR — Decision Modeling Framework Runtime

DMFR is the execution engine of DMF — and the human interface to it.

It has two distinct deployment profiles that serve different audiences and run in different environments. They share the same component identity because both must deeply understand DMFL, DMFS, and DMFT to do their jobs.

---

## Two deployment profiles

### DMFR Engine

The headless execution engine. Runs on an industrial edge gateway or cloud server. No UI. No LLM. Loads DMFL definitions, instantiates Decision Objects, processes events, produces verdicts, persists lineage, and exposes the Query API.

**Audience:** Platform operators, embedded systems engineers, MLOps.

**Deployment:** Edge gateway (Tier 1), cloud server, or on-premises server.

### DMFR Studio

The web-based authoring and comprehension surface. LLM-assisted. Runs where engineers and SMEs work — a developer laptop, an internal web portal, or a cloud-hosted application.

**What it does:**

- **Explain** — translates any DMFL Decision Unit YAML into plain language. An SME can read and verify what a decision will do without knowing YAML. Supports live Q&A: ask questions about the decision in plain language.
- **Author** — guides an SME through Decision Unit creation via a structured form. LLM generates valid DMFL YAML from the SME's inputs. JS validator enforces DMFS invariants. SME reviews a plain-language summary and the YAML before download.

**Why it belongs to DMFR:** Studio must understand all three other components to function. It knows DMFL to produce structurally valid definitions. It enforces DMFS invariants during generation — the same checks `dmf-validate` runs. It produces output designed to pass the full DMFT pipeline. It is the human face of the runtime system, not a standalone tool.

**Audience:** Process engineers, reliability engineers, safety engineers, operations managers — domain experts whose knowledge the decisions encode, but who should not need to write YAML.

---

## Responsibilities

### Engine
- Load and validate DMFL Decision Unit definitions on startup
- Instantiate Decision Objects — stateful, queryable runtime entities
- Register event subscriptions per each DU's `event_trigger`
- Execute the [DMFS resolution algorithm](../dmfs/resolution-algorithm.md) when a DU activates
- Emit `VerdictEvent`s on the configured event bus
- Route escalations to `HUMAN_QUEUE`, `SUPERVISOR_AGENT`, or `DUAL_APPROVAL`
- Persist lineage records per `LineageSpec`
- Expose the [Query API](./query-api.md) for verdict history, health metrics, and live state

### Studio
- Translate DMFL YAML into plain-language explanations for domain experts
- Answer questions about a Decision Unit in plain language
- Guide SMEs through Decision Unit authoring via structured form (pattern selection → identity → trigger → criteria → escalation → lineage)
- Generate valid DMFL YAML via LLM from structured form inputs
- Validate generated YAML against DMFS invariants in JavaScript (no LLM involvement)
- Present plain-language summary + YAML + validation report for SME review and approval
- Produce `.dmf.yaml` files ready for DMFT pipeline entry

---

## In this section

- [Decision Objects](./decision-objects.md) — runtime instantiation of DMFL definitions
- [Runtime Profiles](./runtime-profiles.md) — edge vs. cloud Engine capability profiles
- [Query API](./query-api.md) — REST API for querying Decision Object state and history
- [Studio — Overview](./studio.md) — DMFR Studio architecture and workflows
- [Studio — LLM Configuration](./studio-llm.md) — connecting Studio to any LLM endpoint

---

!!! note "Implementation status"
    DMFR Engine: specified in v0.1. Reference implementation (cloud profile) planned for v0.2. Edge profile planned for v0.3.

    DMFR Studio: v0.1 implementation available as a React component (`DMFStudio.jsx`). Explain and Author modes implemented. Document-upload authoring planned for v0.2.
