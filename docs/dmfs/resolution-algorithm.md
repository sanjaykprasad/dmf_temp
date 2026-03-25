# Resolution Algorithm

The DMFS resolution algorithm is **normative and deterministic**. Given the same Decision Unit definition and the same resolved inputs, any conformant DMFR runtime MUST produce the same verdict.

---

## Steps

### Step 1 — Input resolution

Bind runtime values to declared inputs.

- All inputs declared in the DMFL file MUST be present in the runtime context.
- Missing required inputs MUST raise `ResolutionError`.
- Type coercion is applied: string numeric values are cast to float where the input `unit` is numeric.
- Inputs with `source_type: DECISION_VERDICT` MUST carry a `verdict` and `confidence` field from the upstream VerdictRecord.

### Step 2 — Criterion evaluation

Evaluate each criterion expression against its bound input value.

For each criterion:

1. Resolve `input_ref` to the bound input value.
2. Evaluate `expression` against `value` → boolean result.
3. If `true`: criterion passes. Weighted contribution = `weight × 1.0`.
4. If `false`: criterion fails. Apply `on_fail` behavior:

| `on_fail` | Behavior |
|---|---|
| `REDUCE_CONFIDENCE` | Weighted contribution = 0.0. Continue evaluation. |
| `HARD_BLOCK` | Set `hard_block_flag = true`. Short-circuit remaining evaluation. |
| `ESCALATE` | Set `criteria_escalation_flag = true`. Continue evaluation. |

### Step 3 — Confidence computation

```
confidence = Σ(criterion.weight × criterion.pass_result)
```

If `hard_block_flag` is `true`: `confidence = 0.0` regardless of other criteria.

### Step 4 — Verdict determination

Apply `verdict_policy`:

```
if any abort_conditions criterion failed AND hard_block_flag:
    verdict = ABORT
else if confidence >= proceed_threshold:
    verdict = PROCEED
else if confidence >= hold_threshold:
    verdict = HOLD
else:
    verdict = ESCALATE
```

### Step 5 — Escalation override

```
if threshold_escalation.enabled AND confidence < threshold_escalation.below:
    verdict = ESCALATE

if criteria_escalation.enabled AND criteria_escalation_flag:
    verdict = ESCALATE
```

!!! note
    `ESCALATE` overrides `HOLD` but does NOT override `ABORT`.

### Step 6 — Escalation routing

If `verdict == ESCALATE`:

1. Route to `escalation_target`.
2. Start `timeout` countdown if configured.
3. If timeout expires without human resolution: issue `fallback_verdict`.

### Step 7 — VerdictRecord construction

Assemble the `VerdictRecord`:

```yaml
decision_id: <du.id>
decision_version: <du.version>
verdict: PROCEED | HOLD | ESCALATE | ABORT
confidence: <float>
rationale: <populated template string>
criteria_results:
  - criterion_id: <string>
    name: <string>
    passed: <bool>
    input_value: <any>
    contribution: <float>
    rationale: <populated template>
escalation_triggered: <bool>
escalation_reason: THRESHOLD | CRITERIA | NONE
hard_blocked_by: <criterion_id | null>
timestamp: <ISO 8601 UTC>
ttl_expires_at: <timestamp + ttl>
lineage_ref: <uuid>
context_hash: <SHA-256 of resolved inputs>
```

### Step 8 — Event emission and lineage

1. Emit `VerdictEvent` to the configured event bus.
2. Persist `LineageRecord` per the `lineage.capture_mode` and `storage_target`.

---

## VerdictEvent

The `VerdictEvent` is the message emitted by DMFR after every verdict. Downstream Decision Units with `event_trigger.type: DECISION_VERDICT` subscribe to these events.

```yaml
decision_id: <string>
verdict: <enum>
confidence: <float>
rationale: <string>
lineage_ref: <uuid>
timestamp: <ISO 8601>
ttl_expires_at: <ISO 8601>
```
