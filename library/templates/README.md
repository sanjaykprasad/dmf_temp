# DMF Template Library

Eight templates covering the recurring decision patterns in industrial AI systems.
Each template is a starting point — a structurally complete DMFL Decision Unit
with placeholders where site-specific values belong.

Read the pattern descriptions below to find the one that fits your decision.
Then follow the *Using a template* steps. For everything about authoring new
templates, see [`GUIDE.md`](./GUIDE.md).

---

## Pattern index

| # | Pattern | When to use | Key DMFL features |
|---|---|---|---|
| [01](#01--anomaly--action) | Anomaly → Action | An AI model scores equipment health; score crossing a threshold drives a shutdown or alert | MODEL_OUTPUT trigger, weighted criteria, HARD_BLOCK safety stop |
| [02](#02--safety-interlock) | Safety interlock | A physical measurement breaches a hard limit; action is mandatory regardless of model confidence | SIGNAL_THRESHOLD trigger, HARD_BLOCK on every critical criterion, high abort_conditions count |
| [03](#03--predictive-maintenance) | Predictive maintenance | Degradation trend + estimated remaining useful life drives a maintenance scheduling decision | MODEL_OUTPUT trigger, multi-horizon criteria (immediate / 7-day / 30-day), HOLD verdict used heavily |
| [04](#04--multi-signal-fusion) | Multi-signal fusion | Three to five independent signals must all agree before an action is taken | COMPOSITE trigger, balanced weights, UNANIMOUS or high WEIGHTED_SUM threshold |
| [05](#05--instrument-validity) | Instrument validity | Before trusting a sensor reading, verify the instrument itself is functioning | SIGNAL_THRESHOLD trigger, diagnostic criteria, used as upstream DU in cascade patterns |
| [06](#06--human-confirmation-gate) | Human confirmation gate | Every activation must go to a human; the decision routes it, not approves it | Any trigger, all criteria feed escalation, DUAL_APPROVAL target, short TTL |
| [07](#07--scheduled-assessment) | Scheduled assessment | A time-based review of asset condition drives a defer / act / escalate decision | SCHEDULE trigger, trend-based criteria, longer TTL |
| [08](#08--cascade-decision) | Cascade decision | This decision depends on the verdict of an upstream Decision Unit | DECISION_VERDICT input, instrument validity check as a gate criterion |

---

## Pattern descriptions

### 01 — Anomaly → Action

**Shape:** model scores health → score crosses threshold → shutdown / alert / hold.

The most common pattern in industrial AI. An ML model produces a continuous
anomaly score. This decision evaluates that score against an operational threshold,
combines it with direct sensor readings for corroboration, and decides whether
to initiate an action, hold for monitoring, or escalate.

The HARD_BLOCK on a physical safety limit (bearing temperature, pressure, voltage)
is the distinguishing feature — it ensures the decision never proceeds autonomously
when a hard constraint is violated, regardless of what the model says.

**Use when:** you have a trained anomaly or health model and want to wrap it in
an auditable, escalation-aware decision contract.

---

### 02 — Safety interlock

**Shape:** physical measurement breaches limit → mandatory action, no model involved.

The model is not in the loop. This is pure physics: temperature above X, pressure
above Y, speed above Z. Every criterion is a HARD_BLOCK. The proceed_threshold is
set very high (0.95+) because all criteria must pass for the system to remain
operational. A single failure triggers ABORT.

This pattern is used where the consequence of inaction is irreversible. It does
not replace a certified Safety Instrumented System (SIS) — it sits above it as
a decision-logging and escalation layer.

**Use when:** you need an auditable record that a safety condition was evaluated,
escalated, and acted upon — with full lineage back to the raw sensor reading.

---

### 03 — Predictive maintenance

**Shape:** degradation model + RUL estimate → schedule now / schedule soon / monitor.

Three time horizons: immediate action required, action required within 7 days,
action can be deferred 30 days. Criteria are weighted toward the nearer horizon.
The HOLD verdict is used heavily — most activations in healthy equipment result
in HOLD (continue monitoring), with PROCEED meaning "schedule maintenance" and
ESCALATE meaning "degradation is faster than expected, get a human."

**Use when:** you have a remaining useful life or degradation rate model and want
to convert its output into a maintenance scheduling decision with an audit trail.

---

### 04 — Multi-signal fusion

**Shape:** N independent signals → all must agree → verdict.

No single signal is authoritative. A vibration reading, an oil analysis result,
a temperature trend, and a power consumption anomaly each contribute independently.
The decision only PROCEEDs when all (or a supermajority) agree. This reduces
false positives in noisy industrial environments.

Weights are balanced (equal or near-equal). The proceed_threshold is high.
The COMPOSITE trigger fires when any signal crosses its individual threshold —
the criteria then determine whether the overall verdict warrants action.

**Use when:** you have multiple independent condition indicators that should
corroborate each other before driving an action.

---

### 05 — Instrument validity

**Shape:** diagnostic signals → is this instrument trustworthy? → yes / suspect / failed.

This pattern is almost always used as an upstream DU feeding into other decisions
via DECISION_VERDICT input. Before acting on a pressure reading, first verify the
pressure transmitter is healthy. Before trusting an anomaly score, verify the
model's input signals are within calibrated range.

Criteria check: signal within engineering range, rate of change plausible,
calibration status current, redundant measurement agreement (where available).
The verdict (PROCEED = instrument trusted, HOLD = suspect, ESCALATE = failed)
is consumed by downstream DUs as a gate condition.

**Use when:** you are building a cascade of decisions and need an explicit
instrument or data quality gate upstream of the action decision.

---

### 06 — Human confirmation gate

**Shape:** any trigger → always route to human → human decides.

The decision does not make an autonomous choice. It routes. Every activation
results in ESCALATE. The criteria determine *why* and *to whom* — a high-severity
condition routes to DUAL_APPROVAL; a lower-severity condition routes to HUMAN_QUEUE.
The TTL is short because the escalation window must close before the operational
context changes.

This pattern is used when regulatory requirements, site policy, or consequence
severity make autonomous action unacceptable for a specific decision type, but
you still want the full DMF audit trail, lineage, and rationale capture.

**Use when:** the decision must always involve a human but you want structured,
traceable routing rather than an ad-hoc notification.

---

### 07 — Scheduled assessment

**Shape:** time-based trigger → condition score → defer / act / escalate.

Not every decision is event-driven. Weekly valve inspections, monthly bearing
assessments, quarterly pressure vessel checks — these fire on a schedule. The
criteria evaluate the most recent condition data at the time of assessment.
The TTL is long (matches the assessment interval) because the verdict is valid
until the next scheduled assessment.

**Use when:** you have periodic inspection or assessment workflows that should
produce structured, auditable verdicts rather than free-text reports.

---

### 08 — Cascade decision

**Shape:** upstream DU verdict + local signals → decision that depends on both.

This decision cannot be made without knowing the result of another decision.
A pressure relief decision that depends on instrument validity. A shutdown
decision that depends on a load-shedding decision upstream. The DECISION_VERDICT
input is the gateway — if the upstream DU returns HOLD or ESCALATE, this DU
escalates rather than acting autonomously.

**Use when:** you are building a decision graph and one decision is logically
downstream of another.

---

## Using a template

```bash
# 1. Pick a pattern number from the index above
# 2. Read its README
cat library/templates/01-anomaly-action/README.md

# 3. Copy the template
cp library/templates/01-anomaly-action/template.dmf.yaml \
   decisions/my-decision.dmf.yaml

# 4. Open the file and replace every __PLACEHOLDER__ value
#    Placeholders are marked with double underscores: __ASSET_ID__, __MODEL_ID__ etc.
#    The template README lists every placeholder with guidance on what to put there.

# 5. Validate — should pass with no errors
dmf-validate decisions/my-decision.dmf.yaml

# 6. Test-resolve against the template contexts
dmf-resolve decisions/my-decision.dmf.yaml \
  --context library/templates/01-anomaly-action/contexts/proceed.json --explain

# 7. Create your own contexts with realistic values for your asset
#    and add them to your deployment repo's test fixtures
```

---

## Template conventions

All templates follow these conventions. Deviating from them makes templates
harder to maintain and compare.

**Placeholder syntax:** `__UPPER_SNAKE_CASE__`. Every value that must be
replaced is wrapped in double underscores. Running `grep __` on an instantiated
template should return nothing — if it does, you have unfilled placeholders.

**Criterion IDs:** `c{N}_{descriptive_name}` — e.g. `c1_anomaly_score`,
`c2_bearing_temp`. The number reflects evaluation order and weight rank.

**Weight allocation:** documented in comments within the template YAML.
The reasoning behind weight choices is part of the template's value.

**Tags:** every template includes `asset`, `site`, `owner`, and `criticality`
as placeholder tags. These are required by QUAL_003.

**TTL:** set to a sensible default for the pattern. Annotated with guidance
on when to increase or decrease it.

**Version:** always starts at `"0.1.0"`. Increment per the versioning rules
in `docs/versioning.md` as you modify the instantiated DU over time.
