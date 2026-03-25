# Expression Language

Criterion expressions are evaluated against a resolved input value and return a boolean result.

---

## v0.1 — Free-form string

In DMFL v0.1, expressions are free-form strings. The DMFR runtime evaluates them. This is a pragmatic v0.1 choice that accepts some runtime variation in exchange for authoring simplicity.

**Recommended patterns:**

```yaml
# Numeric comparison
expression: "value >= 85.0"
expression: "value <= 95.0"
expression: "value > 0"

# Range
expression: "value >= 1.8 AND value <= 10.0"

# String equality
expression: "state == 'CRITICAL'"
expression: "status == 'ACTIVE'"

# Verdict from upstream DU
expression: "value == 'PROCEED'"

# Boolean
expression: "value == true"
```

**Avoid:**

- Side effects or assignments
- External function calls
- Non-deterministic expressions
- Expressions that depend on time (use `event_trigger` scheduling instead)

---

## v0.2 — DMFL-EL (planned)

DMFL v0.2 will introduce a formal expression language (DMFL-EL) — a deterministic, runtime-agnostic grammar. Any conformant runtime will evaluate identical expressions identically.

Candidate approaches under consideration:

| Candidate | Notes |
|---|---|
| **CEL** (Common Expression Language) | Google-origin, used in Kubernetes admission webhooks. Mature, well-specified. |
| **JSONata** | JSON-native, expressive. Good fit for structured model output inputs. |
| **DMF-native** | Maximum control. Higher specification burden. |

The decision will be tracked in the [roadmap](../roadmap.md) and discussed via the DEP process.

!!! note
    Until DMFL-EL is finalized, document your runtime's expression evaluation behavior in your DMFR implementation notes.
