# Decision Lifecycle

Every Decision Unit passes through a defined lifecycle from authoring to audit. Each phase is owned by a specific DMF component.

---

## Phases

| Phase | Owner | Description |
|---|---|---|
| **Capture** | DMFR Studio | SME defines the decision intent through guided form or document upload. LLM generates a DMFL draft. SME reviews plain-language summary and approves. |
| **Author** | DMFR Studio + DMFL | Structured Decision Unit definition produced as `.dmf.yaml`. |
| **Validate** | DMFT | Run `dmf-validate` against the DMFL file. Schema, invariants, graph integrity, quality checks. CI/CD gate. |
| **Publish** | DMFT | Version, optionally sign, and publish the definition to the Decision Registry. |
| **Deploy** | DMFR Engine | Engine loads the DMFL file, validates against DMFS, instantiates a Decision Object, registers event subscriptions. |
| **Execute** | DMFR Engine | Event arrives → DU activates → criteria evaluated → `VerdictRecord` produced → `VerdictEvent` emitted. |
| **Query** | DMFT + DMFR Engine | Retrieve live Decision Object state, verdict history, and active escalations via the Query API or DMFT tools. |
| **Explain** | DMFR Studio | SME pastes the deployed DU YAML into Studio Explain mode to verify what it is doing in plain language. |
| **Audit** | DMFT | Lineage chains, audit logs, health metrics, incident timelines. Compliance and post-incident review. |
| **Evolve** | DMFT + DMFL | `dmf-diff` detects breaking changes. Version bumped. Re-validate. Re-deploy. |

---

## Studio touchpoints

DMFR Studio participates at both ends of the lifecycle — not just authoring:

```
DMFR Studio (Author)   ← entry: domain expertise → DMFL definition
        ↓
DMFT + DMFR Engine     ← middle: validate → deploy → execute → audit
        ↓
DMFR Studio (Explain)  ← exit: verify deployed behavior in plain language
```

This closing loop is important. An SME who approved a Decision Unit six months ago should be able to verify it still matches operational intent — without reading YAML. Studio Explain mode provides that.

---

## Decision Graph lifecycle

When multiple Decision Units compose into a graph, the graph has its own lifecycle consideration.

A breaking change to an upstream DU may invalidate downstream DUs that consume its `DECISION_VERDICT` outputs. `dmf-diff` identifies these cross-DU breaking changes when run against a directory of definitions.

Before deploying a changed upstream DU:

```bash
# Validate all definitions together to catch cross-DU graph issues
dmf-validate ./decisions/

# Diff the changed DU
dmf-diff --gate decisions/v1/upstream.dmf.yaml decisions/v2/upstream.dmf.yaml
```

---

## Escalation lifecycle

When a verdict is `ESCALATE`, a sub-lifecycle begins within DMFR Engine:

```
ESCALATE verdict produced
    ↓
Route to escalation_target (HUMAN_QUEUE | SUPERVISOR_AGENT | DUAL_APPROVAL)
    ↓
    ├── Human resolves within timeout  →  resolution recorded in lineage
    └── Timeout expires                →  fallback_verdict issued
                                           (HOLD or ABORT per EscalationPolicy)
```

All escalation events — including timeouts and resolutions — are recorded in the lineage store and queryable via `dmf-audit`.
