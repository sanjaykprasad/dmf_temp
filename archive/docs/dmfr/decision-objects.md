# Decision Objects

A **Decision Object** is the runtime instantiation of a DMFL Decision Unit definition. It is what DMFR creates when it loads a `.dmf.yaml` file.

---

## What a Decision Object holds

- The compiled, validated form of the Decision Unit definition
- An active subscription to its configured `event_trigger`
- Activation count, verdict history, and current escalation state
- A reference to its lineage store

Decision Objects are addressable by their Decision Unit `id`. Multiple versions of the same Decision Unit can co-exist as separate Decision Objects — enabling canary deployments and A/B testing of decision policy changes.

---

## Lifecycle

```
Load     →  DMFR reads .dmf.yaml, validates against DMFS
Compile  →  DMFR resolves references, pre-compiles expressions
Register →  DMFR subscribes to event_trigger on the event bus
Active   →  Waiting for trigger events
Execute  →  Event arrives → resolution algorithm runs → VerdictRecord produced
Retire   →  Decision Object is unloaded (new version deployed or DU removed)
```

---

## State model

| State | Description |
|---|---|
| `LOADING` | Definition being loaded and validated |
| `ACTIVE` | Subscribed to trigger. Waiting for events. |
| `EXECUTING` | Resolution algorithm running for a triggered event |
| `ESCALATING` | Verdict is `ESCALATE`. Waiting for human resolution or timeout. |
| `ERROR` | Definition failed validation or runtime error occurred |
| `RETIRED` | Replaced by a newer version or explicitly removed |

---

## Versioned co-existence

When a new version of a Decision Unit is deployed while the previous version is active:

1. Both versions co-exist as separate Decision Objects briefly
2. New events route to the new version immediately
3. In-flight executions on the old version are allowed to complete
4. The old version transitions to `RETIRED` after its in-flight TTLs expire

This allows zero-downtime upgrades of decision policy in production.

---

## Decision Graph

A Decision Graph is the implicitly defined DAG formed by `event_trigger` references between Decision Units. There is no explicit graph definition file — the graph emerges from trigger linkages.

Rules enforced by DMFR at load time:

- No circular dependencies
- Fan-out permitted: one DU's verdict can trigger multiple downstream DUs
- Fan-in supported via `COMPOSITE` event triggers with `AND`/`OR` logic

The current graph topology is available via `GET /graph` on the Query API.
