# Runtime Profiles

DMFR defines three deployment profiles. The same DMFL definition runs on both engine profiles — profiles govern which capabilities are available, not the definition format. Studio is a separate deployment that produces definitions for the engine profiles.

---

## Engine profiles

### Edge profile

Designed for resource-constrained deployments: industrial edge gateways running Linux with 4–16GB RAM. ARM Cortex-A or x86 processors. No GPU assumed.

| Capability | Edge behavior |
|---|---|
| Lineage capture | `HASH_ONLY` or `SUMMARY` only. `FULL` is not required. |
| Human escalation | Local buffer or deferred routing. Real-time queue not required. |
| Model inference | Embedded models or ONNX runtime. External model servers not assumed. |
| Verdict persistence | Local ring buffer. Configurable size. Oldest records dropped when full. |
| Query API | Limited. Local-only. Streaming not required. |
| Decision Registry sync | Periodic pull. Not real-time. |
| LLM dependency | None. Engine is headless. |

### Cloud profile

Designed for cloud or on-premises server deployments with full compute and storage resources.

| Capability | Cloud behavior |
|---|---|
| Lineage capture | `FULL` supported. All modes required. |
| Human escalation | Real-time queue with timeout enforcement. |
| Model inference | Full model serving infrastructure. |
| Verdict persistence | Durable store with indexing and retention enforcement. |
| Query API | Full REST + streaming. All endpoints required. |
| Decision Registry sync | Real-time push/pull. |
| LLM dependency | None. Engine is headless. |

---

## Studio profile

Designed for the authoring and comprehension surface. Runs where engineers and SMEs work — not on the edge gateway.

| Capability | Studio behavior |
|---|---|
| Deployment | Web application. Developer laptop, internal portal, or cloud-hosted. |
| LLM dependency | Required. Any OpenAI-compatible endpoint. See [LLM Configuration](./studio-llm.md). |
| DMFL output | Produces `.dmf.yaml` files for DMFT pipeline entry. |
| DMFS enforcement | JS validator runs DMFS invariants client-side. No LLM involvement in validation. |
| Lineage / execution | None. Studio does not execute decisions or record verdicts. |
| Connection to Engine | Optional. Can query live Engine state via Query API for context (v0.2). |

---

## Declaring an engine profile

A DMFR Engine instance declares its profile in its runtime configuration:

```yaml
# dmfr-config.yaml
profile: edge          # edge | cloud
dmf_schema_version: "0.1"
event_bus:
  type: mqtt
  broker: "mqtt://localhost:1883"
lineage:
  default_storage: edge-local
  local_path: /var/dmf/lineage
  max_size_mb: 512
```

---

## Profile and capture mode compatibility

| `capture_mode` in DMFL | Edge profile | Cloud profile |
|---|---|---|
| `HASH_ONLY` | ✓ | ✓ |
| `SUMMARY` | ✓ | ✓ |
| `FULL` | Not required | ✓ |

!!! warning
    If a DMFL file specifies `capture_mode: FULL` and is deployed to an edge-profile runtime, the runtime MUST downgrade to `SUMMARY` and log a warning. It MUST NOT silently drop lineage.
