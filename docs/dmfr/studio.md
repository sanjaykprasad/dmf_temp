# DMFR Studio

DMFR Studio is the web-based authoring and comprehension surface of the runtime. It makes the DMF framework accessible to domain experts — process engineers, reliability engineers, safety engineers, and operations managers — who should not need to write YAML to participate in defining industrial AI decisions.

---

## Why Studio belongs to DMFR

Studio is not a standalone tool and is not part of DMFT. It belongs to DMFR because it must deeply understand all three other components to function:

| Component | How Studio uses it |
|---|---|
| **DMFL** | Produces structurally valid Decision Unit definitions from form inputs |
| **DMFS** | Enforces invariants (weight sums, threshold ordering, required fields) via JS validator during generation — same checks as `dmf-validate` |
| **DMFT** | Produces output designed to pass the full toolchain pipeline — `dmf-validate`, `dmf-resolve`, `dmf-diff` |

It is the human face of the runtime system. DMFR Engine runs headless on a gateway. DMFR Studio runs in a browser where domain experts work. Both belong to the same component because both are essential to the runtime system's complete function.

---

## Two modes

### Explain

Paste any DMFL Decision Unit YAML. Studio translates it into a plain-language breakdown structured as six sections:

- **What this decision does** — overall purpose in one paragraph
- **What wakes it up** — trigger described in operational terms
- **What it checks** — each criterion explained with thresholds and operational meaning
- **How it decides** — PROCEED/HOLD/ESCALATE/ABORT in plain language
- **What happens if it's unsure** — escalation path, timeout, fallback
- **What it records** — lineage in plain language

After the explanation, the SME can ask follow-up questions. The LLM answers in context, using the YAML as ground truth.

**The SME reviews.** The LLM translates. It does not judge whether the decision is correct — that judgment belongs to the domain expert.

### Author

A six-step guided wizard that produces a valid DMFL Decision Unit without requiring YAML knowledge:

```
Step 0  Pattern suggestion — 4 questions → recommended pattern (overridable)
Step 1  Pattern picker     — 8 patterns, visual selection
Step 2  Identity           — name, description, domain, asset, site, owner
Step 3  Trigger            — type, source, condition, debounce
Step 4  Criteria           — 2–6 criteria with name, unit, threshold, weight, on_fail
Step 5  Escalation         — confidence threshold, target, timeout, fallback
Step 6  Lineage            — data sources, model ref, capture mode, retention
```

After step 6, the LLM generates YAML. The JS validator runs DMFS invariant checks immediately — no LLM involvement in validation. The SME sees:

1. Plain-language summary (the same Explain mode output applied to the generated YAML)
2. Generated YAML with copy button
3. Validation report — errors and warnings
4. Download as `.dmf.yaml`

**The SME approves.** The LLM generates a draft. Final approval is the domain expert's, not the model's.

---

## What Studio does not do

- **Does not execute decisions.** No Decision Objects, no event processing, no VerdictRecords. That is the Engine's job.
- **Does not validate with the LLM.** DMFS invariant checking runs in JavaScript. The LLM cannot reliably verify its own YAML output — the JS validator catches this reliably.
- **Does not replace DMFT.** Output from Studio must still pass `dmf-validate` and the full DMFT pipeline before production deployment.
- **Does not make operational decisions.** The SME reviews and approves every generated definition. Studio is a translation and generation aid, not an autonomous author.

---

## Workflow position

```
SME / Domain Expert
      │
      ▼
DMFR Studio (Author mode)
      │  produces .dmf.yaml
      ▼
DMFT validate          ← same invariant checks Studio ran, now formally gated
      │
      ▼
DMFT resolve           ← test against context scenarios
      │
      ▼
DMFT diff              ← check for breaking changes vs. previous version
      │
      ▼
DMFR Engine deploy     ← Decision Object instantiated, event subscription registered
      │
      ▼
DMFR Studio (Explain mode) ← SME can review live decisions in plain language at any time
```

Studio sits at the entry point and remains available throughout the lifecycle. An SME who wants to understand what a deployed decision is doing can paste its YAML into Explain mode at any time.

---

## Implementation

DMFR Studio v0.1 is implemented as a single React component: `DMFStudio.jsx`.

```bash
# Place in a React project
src/DMFStudio.jsx

# Import and render
import DMFStudio from './DMFStudio'
<DMFStudio />
```

**Dependencies:** React 18+. No additional packages required beyond the React runtime. The component uses the Fetch API for LLM calls — no SDK dependency.

See [LLM Configuration](./studio-llm.md) for connecting to any LLM endpoint.

---

## Roadmap

| Version | Planned additions |
|---|---|
| v0.2 | Document upload — paste an SOP or procedure document, Studio extracts a Decision Unit draft |
| v0.2 | Review mode — structured approve/flag/comment workflow for definition sign-off |
| v0.2 | Live Engine connection — Studio queries running DMFR Engine for context during authoring |
| v0.3 | Decision graph visualisation — see how DUs compose and chain |
| v0.3 | Bulk explain — upload a directory of DUs, get a summary of the full decision graph |
