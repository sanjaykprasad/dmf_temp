# Decision Modeling Framework

**DMF** is a structured system for defining, executing, and auditing decisions made by industrial AI systems.

It provides a portable, auditable contract between the AI layer and the action layer — spanning raw sensor data through AI model inference to the final decision, carrying confidence, rationale, lineage, and human escalation policy in a single declarative definition.

---

## The problem DMF solves

Industrial AI systems produce predictions. Most stop there.

What is missing is a formalized answer to the questions that follow every prediction:

- What action does this prediction justify?
- How confident are we — and is that confidence sufficient to act autonomously?
- Which data and which model produced this outcome?
- Under what conditions does a human need to be involved?

DMF makes these questions first-class. A **Decision Unit** is the answer — a declarative, versionable, auditable artifact that captures all of the above.

---

## Four components

| Component | Role |
|---|---|
| [DMFL](./dmfl/index.md) | The language. How you write a Decision Unit. |
| [DMFS](./dmfs/index.md) | The specification. What a conformant runtime must do. |
| [DMFT](./dmft/index.md) | The toolchain. Validate, resolve, audit, diff. |
| [DMFR](./dmfr/index.md) | The runtime. Where Decision Objects execute. |

---

## Start here

```
Architecture overview  →  docs/architecture.md
Write your first DU    →  docs/dmfl/constructs.md
Understand the spec    →  docs/dmfs/resolution-algorithm.md
Try an example         →  examples/compressor-shutdown.dmf.yaml
```

---

!!! note "Status"
    DMF is **v0.1 DRAFT** — proprietary IP, not for distribution.
    Open-source release of DMFL and DMFS is planned. See [Roadmap](./roadmap.md).
