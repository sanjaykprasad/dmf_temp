import { useState, useCallback, useRef } from "react";

// ── Design tokens ──────────────────────────────────────────────────────────
const T = {
  bg:      "#0D1117",
  surface: "#161B22",
  border:  "#30363D",
  accent:  "#0D7377",
  accentHover: "#0F8F94",
  gold:    "#C9820A",
  text:    "#E6EDF3",
  muted:   "#8B949E",
  danger:  "#F85149",
  warn:    "#D29922",
  success: "#3FB950",
  font:    "'IBM Plex Mono', 'Courier New', monospace",
  sans:    "'IBM Plex Sans', system-ui, sans-serif",
};

// ── LLM abstraction ────────────────────────────────────────────────────────
async function callLLM(cfg, systemPrompt, userMessage, json = false) {
  const body = {
    model: cfg.model,
    messages: [
      { role: "system", content: systemPrompt },
      { role: "user",   content: userMessage  },
    ],
    temperature: json ? 0.0 : 0.2,
    max_tokens:  json ? 2500 : 1800,
    ...(json ? { response_format: { type: "json_object" } } : {}),
  };

  const headers = { "Content-Type": "application/json" };
  if (cfg.apiKey && cfg.apiKey !== "none") headers["Authorization"] = `Bearer ${cfg.apiKey}`;

  const res = await fetch(`${cfg.baseUrl}/v1/chat/completions`, {
    method: "POST", headers, body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`LLM error ${res.status}: ${await res.text()}`);
  const data = await res.json();
  return data.choices?.[0]?.message?.content ?? "";
}

// ── DMFL schema context injected into every prompt ─────────────────────────
const DMFL_SCHEMA = `
DMF Decision Unit (DMFL v0.1) YAML structure:
- dmf_version: "0.1"
- id: UUID v4
- version: semver e.g. "0.1.0"
- name: string
- description: string
- domain: INDUSTRIAL_OT | AI_ML_PIPELINE | ENTERPRISE_IT | CROSS_DOMAIN
- layer: DECISION (always)
- event_trigger: { type: SIGNAL_THRESHOLD|MODEL_OUTPUT|SCHEDULE|EXTERNAL|COMPOSITE, source, condition, debounce }
- inputs: list of { name, source_type: DATA_MODEL|AI_MODEL_OUTPUT|DECISION_VERDICT, source_ref, field?, unit?, description }
- criteria: list of { id, name, input_ref, expression, weight (all weights sum to 1.0), rationale (use {value} token), on_fail: REDUCE_CONFIDENCE|HARD_BLOCK|ESCALATE }
- verdict_policy: { strategy: WEIGHTED_SUM|MAJORITY|UNANIMOUS, proceed_threshold, hold_threshold (must be < proceed_threshold), abort_conditions: [] }
- escalation: { threshold_escalation: {enabled, below}, criteria_escalation: {enabled, rules: [{criterion_id, on_state: FAIL|PASS}]}, escalation_target: HUMAN_QUEUE|SUPERVISOR_AGENT|DUAL_APPROVAL, timeout?, fallback_verdict: HOLD|ABORT }
- lineage: { data_sources: [], model_refs: [{id, version}], capture_mode: FULL|SUMMARY|HASH_ONLY, storage_target: edge-local|cloud|both, retention? }
- ttl: ISO 8601 duration e.g. PT5M
- tags: { asset, site, system, owner, criticality: HIGH|MEDIUM|LOW, regulatory? }

Verdicts: PROCEED (action taken), HOLD (monitor), ESCALATE (human), ABORT (emergency stop)
HARD_BLOCK: forces confidence=0, verdict becomes HOLD or ABORT if in abort_conditions
Weights: all criteria weights must sum exactly to 1.0
`;

// ── JS Validator (no LLM) ──────────────────────────────────────────────────
function validateDMFL(yamlText) {
  const issues = [];
  const warnings = [];
  try {
    // Basic structural checks via regex on the text
    if (!yamlText.includes("dmf_version:")) issues.push("Missing dmf_version");
    if (!yamlText.includes("layer: DECISION")) issues.push("layer must be DECISION");
    if (!yamlText.includes("event_trigger:")) issues.push("Missing event_trigger");
    if (!yamlText.includes("criteria:")) issues.push("Missing criteria block");
    if (!yamlText.includes("verdict_policy:")) issues.push("Missing verdict_policy");
    if (!yamlText.includes("escalation:")) issues.push("Missing escalation block");
    if (!yamlText.includes("lineage:")) issues.push("Missing lineage block");
    if (!yamlText.includes("ttl:")) issues.push("Missing ttl");

    // Weight sum check — extract all weight: values
    const weights = [...yamlText.matchAll(/^\s+weight:\s*([\d.]+)/gm)]
      .map(m => parseFloat(m[1]));
    if (weights.length > 0) {
      const sum = weights.reduce((a, b) => a + b, 0);
      if (Math.abs(sum - 1.0) > 0.005) {
        issues.push(`Criterion weights sum to ${sum.toFixed(3)}, must be 1.000`);
      }
    }

    // Threshold order
    const proceedM = yamlText.match(/proceed_threshold:\s*([\d.]+)/);
    const holdM    = yamlText.match(/hold_threshold:\s*([\d.]+)/);
    if (proceedM && holdM) {
      const p = parseFloat(proceedM[1]), h = parseFloat(holdM[1]);
      if (p <= h) issues.push(`proceed_threshold (${p}) must be > hold_threshold (${h})`);
    }

    // Placeholder check
    const remaining = [...yamlText.matchAll(/__[A-Z0-9_]+__/g)].map(m => m[0]);
    const unique = [...new Set(remaining)];
    if (unique.length > 0) warnings.push(`Unfilled placeholders: ${unique.slice(0,4).join(", ")}${unique.length > 4 ? "…" : ""}`);

    // Tags quality check
    if (!yamlText.includes("owner:")) warnings.push("tags.owner not set");
    if (!yamlText.includes("asset:")) warnings.push("tags.asset not set");

  } catch(e) {
    issues.push(`Parse error: ${e.message}`);
  }
  return { valid: issues.length === 0, issues, warnings };
}

// ── System prompts ─────────────────────────────────────────────────────────
const EXPLAIN_SYSTEM = `You are a technical translator for industrial AI systems.
You receive a DMFL Decision Unit YAML definition and explain it clearly to a domain expert (process engineer, reliability engineer, or operations manager) who may not know YAML or programming.

${DMFL_SCHEMA}

Format your response as structured sections using this exact format:
## WHAT THIS DECISION DOES
One clear paragraph describing the overall purpose.

## WHAT WAKES IT UP
Plain language description of the trigger.

## WHAT IT CHECKS
For each criterion, one bullet: what it checks, what the threshold means in operational terms, what happens if it fails. Use plain language, include units.

## HOW IT DECIDES
Plain language explanation of how the criteria combine into a verdict. Explain PROCEED/HOLD/ESCALATE/ABORT in operational terms.

## WHAT HAPPENS IF IT'S UNSURE
Explain escalation in plain operational language: who gets notified, what happens if no one responds.

## WHAT IT RECORDS
Brief explanation of lineage — what data trail this decision leaves.

## KEY NUMBERS
Bullet list of the important thresholds and limits, in plain language with units.

Be concrete. Use the actual values from the YAML. Avoid jargon where possible. If you must use a technical term, explain it briefly.`;

const GENERATE_SYSTEM = `You are an expert DMFL Decision Unit author.
You help industrial engineers define decision rules for AI systems by converting their requirements into valid DMFL YAML.

${DMFL_SCHEMA}

You will receive structured form data describing a decision. Generate a complete, valid DMFL Decision Unit YAML.

CRITICAL RULES:
1. All criterion weights MUST sum to exactly 1.000. Calculate carefully.
2. proceed_threshold MUST be strictly greater than hold_threshold.
3. layer MUST be "DECISION".
4. Every criterion needs a rationale string using {value} token.
5. Generate realistic expressions based on the signal units and thresholds provided.
6. For HARD_BLOCK criteria with physical safety limits, add them to abort_conditions.
7. Generate a realistic UUID v4 for the id field.
8. Return ONLY valid YAML — no markdown fences, no explanation text, just the YAML.`;

// ── Shared components ──────────────────────────────────────────────────────
const Input = ({ label, value, onChange, placeholder, type="text", hint }) => (
  <div style={{ marginBottom: 16 }}>
    <label style={{ display:"block", color: T.muted, fontSize: 11, fontFamily: T.font,
      textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 4 }}>{label}</label>
    <input type={type} value={value} onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      style={{ width:"100%", background: T.bg, border:`1px solid ${T.border}`,
        borderRadius: 6, padding:"8px 12px", color: T.text, fontFamily: T.font,
        fontSize: 13, outline:"none", boxSizing:"border-box" }} />
    {hint && <div style={{ color: T.muted, fontSize: 11, marginTop: 4 }}>{hint}</div>}
  </div>
);

const Select = ({ label, value, onChange, options, hint }) => (
  <div style={{ marginBottom: 16 }}>
    <label style={{ display:"block", color: T.muted, fontSize: 11, fontFamily: T.font,
      textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 4 }}>{label}</label>
    <select value={value} onChange={e => onChange(e.target.value)}
      style={{ width:"100%", background: T.surface, border:`1px solid ${T.border}`,
        borderRadius: 6, padding:"8px 12px", color: T.text, fontFamily: T.font,
        fontSize: 13, outline:"none", cursor:"pointer" }}>
      {options.map(([v,l]) => <option key={v} value={v}>{l}</option>)}
    </select>
    {hint && <div style={{ color: T.muted, fontSize: 11, marginTop: 4 }}>{hint}</div>}
  </div>
);

const Textarea = ({ label, value, onChange, placeholder, rows=4, mono=false }) => (
  <div style={{ marginBottom: 16 }}>
    {label && <label style={{ display:"block", color: T.muted, fontSize: 11, fontFamily: T.font,
      textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 4 }}>{label}</label>}
    <textarea value={value} onChange={e => onChange(e.target.value)}
      placeholder={placeholder} rows={rows}
      style={{ width:"100%", background: T.bg, border:`1px solid ${T.border}`,
        borderRadius: 6, padding:"8px 12px", color: T.text,
        fontFamily: mono ? T.font : T.sans, fontSize: 13, outline:"none",
        resize:"vertical", boxSizing:"border-box", lineHeight: 1.6 }} />
  </div>
);

const Btn = ({ children, onClick, variant="primary", disabled=false, small=false }) => {
  const bg = variant === "primary" ? T.accent : variant === "ghost" ? "transparent" : T.surface;
  const border = variant === "ghost" ? `1px solid ${T.border}` : "none";
  return (
    <button onClick={onClick} disabled={disabled}
      style={{ background: disabled ? T.surface : bg, border, color: disabled ? T.muted : T.text,
        borderRadius: 6, padding: small ? "6px 14px" : "9px 20px",
        fontFamily: T.font, fontSize: small ? 12 : 13, cursor: disabled ? "default" : "pointer",
        transition:"background 0.15s" }}>
      {children}
    </button>
  );
};

const Badge = ({ color, children }) => (
  <span style={{ background: color + "22", border:`1px solid ${color}44`,
    color, borderRadius: 4, padding:"2px 8px", fontSize: 11, fontFamily: T.font }}>
    {children}
  </span>
);

// ── Settings panel ─────────────────────────────────────────────────────────
const PRESETS = [
  ["custom",          "Custom endpoint"],
  ["https://api.anthropic.com", "Anthropic (Claude)"],
  ["https://api.openai.com",    "OpenAI"],
  ["http://localhost:11434",    "Ollama (local)"],
  ["http://localhost:8000",     "vLLM (local)"],
];

function SettingsPanel({ cfg, setCfg }) {
  const [preset, setPreset] = useState("custom");
  const apply = (p) => {
    setPreset(p);
    if (p !== "custom") setCfg(c => ({ ...c, baseUrl: p }));
  };
  return (
    <div style={{ maxWidth: 540 }}>
      <div style={{ color: T.muted, fontSize: 12, fontFamily: T.font, marginBottom: 20,
        lineHeight: 1.7, padding:"10px 14px", background: T.bg,
        border:`1px solid ${T.border}`, borderRadius: 6 }}>
        Any OpenAI-compatible endpoint works: Anthropic, Azure OpenAI, AWS Bedrock, GCP Vertex,
        Ollama (local), vLLM, llama.cpp server, or any other provider.
      </div>
      <Select label="Deployment preset" value={preset} onChange={apply}
        options={PRESETS} />
      <Input label="Base URL" value={cfg.baseUrl}
        onChange={v => setCfg(c => ({...c, baseUrl: v}))}
        placeholder="https://api.anthropic.com" />
      <Input label="API Key" value={cfg.apiKey} type="password"
        onChange={v => setCfg(c => ({...c, apiKey: v}))}
        placeholder="sk-... (or 'none' for unauthenticated local)" />
      <Input label="Model name" value={cfg.model}
        onChange={v => setCfg(c => ({...c, model: v}))}
        placeholder="claude-sonnet-4-20250514"
        hint="Examples: claude-sonnet-4-20250514 · gpt-4o · llama3.1:70b · mistral-large" />
      <div style={{ marginTop: 24, padding:"12px 14px", background: T.bg,
        border:`1px solid ${T.border}44`, borderRadius: 6 }}>
        <div style={{ color: T.muted, fontSize: 11, fontFamily: T.font,
          textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 8 }}>
          Minimum LLM requirements
        </div>
        {[
          ["Context window", "8K tokens minimum. 32K+ recommended for Review mode."],
          ["Instruction following", "Must reliably produce structured YAML output."],
          ["On-premises", "Llama 3.1 70B or Mistral Large. Minimum 13B for Author mode."],
          ["Edge / CPU-only", "Phi-3 Mini (3.8B) for Explain only. Author unreliable below 13B."],
        ].map(([k,v]) => (
          <div key={k} style={{ display:"flex", gap:10, marginBottom: 6 }}>
            <span style={{ color: T.accent, fontFamily: T.font, fontSize: 11,
              minWidth: 140 }}>{k}</span>
            <span style={{ color: T.muted, fontSize: 11 }}>{v}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Explain mode ───────────────────────────────────────────────────────────
function ExplainMode({ cfg }) {
  const [yaml, setYaml] = useState("");
  const [loading, setLoading] = useState(false);
  const [explanation, setExplanation] = useState("");
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [qLoading, setQLoading] = useState(false);

  const explain = async () => {
    if (!yaml.trim()) return;
    setLoading(true); setError(""); setExplanation("");
    try {
      const result = await callLLM(cfg, EXPLAIN_SYSTEM,
        `Explain this DMFL Decision Unit to a domain engineer:\n\n${yaml}`);
      setExplanation(result);
    } catch(e) { setError(e.message); }
    finally { setLoading(false); }
  };

  const askQuestion = async () => {
    if (!question.trim() || !yaml.trim()) return;
    setQLoading(true); setAnswer("");
    try {
      const result = await callLLM(cfg,
        `You are a DMF expert helping a domain engineer understand a Decision Unit.
${DMFL_SCHEMA}
Answer questions about the provided Decision Unit clearly and concisely.
Use plain language. The engineer may not know YAML or programming.`,
        `Decision Unit:\n${yaml}\n\nQuestion: ${question}`);
      setAnswer(result);
    } catch(e) { setAnswer(`Error: ${e.message}`); }
    finally { setQLoading(false); }
  };

  const sections = explanation.split(/^## /m).filter(Boolean);

  return (
    <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap: 20, height:"calc(100vh - 140px)" }}>
      {/* Left: input */}
      <div style={{ display:"flex", flexDirection:"column", gap: 12 }}>
        <div style={{ color: T.muted, fontSize: 11, fontFamily: T.font,
          textTransform:"uppercase", letterSpacing:"0.08em" }}>
          Paste Decision Unit YAML
        </div>
        <textarea value={yaml} onChange={e => setYaml(e.target.value)}
          placeholder={"dmf_version: \"0.1\"\nid: \"...\"\nname: \"...\"\n..."}
          style={{ flex:1, background: T.bg, border:`1px solid ${T.border}`,
            borderRadius: 6, padding:"10px 12px", color: T.text,
            fontFamily: T.font, fontSize: 12, outline:"none",
            resize:"none", lineHeight: 1.6 }} />
        <div style={{ display:"flex", gap: 8 }}>
          <Btn onClick={explain} disabled={loading || !yaml.trim()}>
            {loading ? "Translating…" : "Explain in plain language"}
          </Btn>
          {yaml && <Btn variant="ghost" small onClick={() => { setYaml(""); setExplanation(""); setAnswer(""); }}>
            Clear
          </Btn>}
        </div>
        {error && <div style={{ color: T.danger, fontSize: 12, fontFamily: T.font }}>{error}</div>}
      </div>

      {/* Right: output */}
      <div style={{ display:"flex", flexDirection:"column", gap: 12,
        overflowY:"auto", paddingRight: 4 }}>
        {!explanation && !loading && (
          <div style={{ color: T.muted, fontSize: 13, fontFamily: T.sans,
            padding:"40px 0", textAlign:"center", lineHeight: 1.8 }}>
            Paste a DMFL Decision Unit YAML on the left<br />
            and click Explain to get a plain-language breakdown.
          </div>
        )}
        {loading && (
          <div style={{ color: T.accent, fontSize: 13, fontFamily: T.font,
            padding:"40px 0", textAlign:"center" }}>
            Translating…
          </div>
        )}
        {sections.map((section, i) => {
          const [heading, ...body] = section.split("\n");
          return (
            <div key={i} style={{ background: T.surface,
              border:`1px solid ${T.border}`, borderRadius: 8, padding:"14px 16px" }}>
              <div style={{ color: T.accent, fontFamily: T.font, fontSize: 11,
                textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 8 }}>
                {heading.trim()}
              </div>
              <div style={{ color: T.text, fontSize: 13, fontFamily: T.sans,
                lineHeight: 1.75, whiteSpace:"pre-wrap" }}>
                {body.join("\n").trim()}
              </div>
            </div>
          );
        })}

        {explanation && (
          <div style={{ background: T.bg, border:`1px solid ${T.accent}44`,
            borderRadius: 8, padding:"14px 16px", marginTop: 4 }}>
            <div style={{ color: T.accent, fontFamily: T.font, fontSize: 11,
              textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 10 }}>
              Ask a question
            </div>
            <div style={{ display:"flex", gap: 8, marginBottom: 10 }}>
              <input value={question} onChange={e => setQuestion(e.target.value)}
                onKeyDown={e => e.key === "Enter" && askQuestion()}
                placeholder="e.g. Why is the bearing temperature limit 95°C?"
                style={{ flex:1, background: T.surface, border:`1px solid ${T.border}`,
                  borderRadius: 6, padding:"7px 10px", color: T.text,
                  fontFamily: T.sans, fontSize: 13, outline:"none" }} />
              <Btn small onClick={askQuestion} disabled={qLoading || !question.trim()}>
                {qLoading ? "…" : "Ask"}
              </Btn>
            </div>
            {answer && (
              <div style={{ color: T.text, fontSize: 13, fontFamily: T.sans,
                lineHeight: 1.75, borderTop:`1px solid ${T.border}`,
                paddingTop: 10, whiteSpace:"pre-wrap" }}>
                {answer}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// ── Author mode ────────────────────────────────────────────────────────────
const PATTERNS = [
  ["01-anomaly-action",         "Anomaly → Action",          "AI model score + physical signals drive a shutdown/alert"],
  ["02-safety-interlock",       "Safety Interlock",          "Physical limits only — all HARD_BLOCK, no AI model"],
  ["03-predictive-maintenance", "Predictive Maintenance",    "Degradation + RUL model → schedule intervention"],
  ["04-multi-signal-fusion",    "Multi-Signal Fusion",       "N independent signals must agree — no single authority"],
  ["05-instrument-validity",    "Instrument Validity",       "Upstream gate — is this instrument trustworthy?"],
  ["06-human-confirmation-gate","Human Confirmation Gate",   "Always escalate — LLM routes, human decides"],
  ["07-scheduled-assessment",   "Scheduled Assessment",      "Time-based review of asset condition"],
  ["08-cascade-decision",       "Cascade Decision",          "Depends on verdict from an upstream Decision Unit"],
];

const SUGGEST_QUESTIONS = [
  { id:"trigger",  q:"What wakes up this decision?",           opts:[["model","An AI/ML model produces a score"],["signal","A sensor reading crosses a threshold"],["schedule","A time schedule (daily/weekly check)"],["upstream","Another decision produces a verdict"]] },
  { id:"safety",   q:"Is there a hard physical safety limit?", opts:[["yes","Yes — breaching it must always stop/alert regardless"],["no","No — this is purely model/score driven"]] },
  { id:"humans",   q:"Must a human always confirm before action?", opts:[["always","Yes — always escalate, never act autonomously"],["sometimes","Sometimes — escalate when uncertain"],["rarely","Rarely — autonomous action is preferred"]] },
  { id:"signals",  q:"How many independent signals contribute?", opts:[["one","One primary signal"],["few","2–3 corroborating signals"],["many","4+ independent signals must agree"]] },
];

function patternSuggest(answers) {
  const { trigger, safety, humans, signals } = answers;
  if (humans === "always") return "06-human-confirmation-gate";
  if (trigger === "schedule") return "07-scheduled-assessment";
  if (trigger === "upstream") return "08-cascade-decision";
  if (trigger === "signal" && safety === "yes" && (signals === "one" || signals === "few")) return "02-safety-interlock";
  if (trigger === "model" && signals === "many") return "04-multi-signal-fusion";
  if (trigger === "model") return "01-anomaly-action";
  if (signals === "many") return "04-multi-signal-fusion";
  return "01-anomaly-action";
}

const ON_FAIL_OPTS = [["REDUCE_CONFIDENCE","Reduce confidence — continue evaluation"],["HARD_BLOCK","Hard block — force HOLD/ABORT"],["ESCALATE","Escalate — always route to human"]];
const DOMAIN_OPTS  = [["INDUSTRIAL_OT","Industrial / OT"],["AI_ML_PIPELINE","AI/ML Pipeline"],["ENTERPRISE_IT","Enterprise IT"],["CROSS_DOMAIN","Cross-domain"]];
const ESC_OPTS     = [["HUMAN_QUEUE","Single operator queue"],["SUPERVISOR_AGENT","Supervisor agent"],["DUAL_APPROVAL","Dual approval (two operators)"]];
const CRIT_OPTS    = [["HIGH","HIGH"],["MEDIUM","MEDIUM"],["LOW","LOW"]];

function emptyCriterion(i) {
  return { id:`c${i+1}_signal`, name:"", signalName:"", unit:"", threshold:"", direction:">=", onFail:"REDUCE_CONFIDENCE", weight:"" };
}

function AuthorMode({ cfg }) {
  const [step, setStep] = useState(0); // 0=suggest 1=pattern 2=identity 3=trigger 4=signals 5=criteria 6=escalation 7=lineage 8=result
  const [answers, setAnswers] = useState({});
  const [suggestedPattern, setSuggestedPattern] = useState("");
  const [pattern, setPattern] = useState("");
  const [form, setForm] = useState({
    name:"", description:"", domain:"INDUSTRIAL_OT",
    triggerType:"MODEL_OUTPUT", triggerSource:"", triggerCondition:"", debounce:"PT2M",
    criteriaCount: 3,
    criteria: [0,1,2].map(emptyCriterion),
    proceedThreshold:"0.80", holdThreshold:"0.55",
    escalationBelow:"0.65", escalationTarget:"HUMAN_QUEUE",
    escalationTimeout:"PT10M", fallbackVerdict:"HOLD",
    assetId:"", siteId:"", owner:"", criticality:"HIGH", regulatory:"",
    lineageSources:"", modelId:"", modelVersion:"", captureMode:"FULL",
    storageTarget:"both", retention:"P365D", ttl:"PT5M",
  });
  const [loading, setLoading] = useState(false);
  const [generatedYaml, setGeneratedYaml] = useState("");
  const [validation, setValidation] = useState(null);
  const [plainSummary, setPlainSummary] = useState("");
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [error, setError] = useState("");

  const setF = (k, v) => setForm(f => ({...f, [k]: v}));
  const setCriterion = (i, k, v) => setForm(f => {
    const c = [...f.criteria]; c[i] = {...c[i], [k]: v}; return {...f, criteria: c};
  });

  const answerQ = (id, val) => {
    const next = {...answers, [id]: val};
    setAnswers(next);
    if (Object.keys(next).length === SUGGEST_QUESTIONS.length) {
      const suggested = patternSuggest(next);
      setSuggestedPattern(suggested);
      setPattern(suggested);
      setStep(1);
    }
  };

  const adjustCriteriaCount = (n) => {
    const cur = form.criteria;
    const next = n > cur.length
      ? [...cur, ...Array(n - cur.length).fill(0).map((_, i) => emptyCriterion(cur.length + i))]
      : cur.slice(0, n);
    setForm(f => ({...f, criteriaCount: n, criteria: next}));
  };

  // Auto-balance weights evenly
  const autoBalance = () => {
    const n = form.criteriaCount;
    const w = (1 / n).toFixed(3);
    const criteria = form.criteria.map((c, i) => ({
      ...c,
      weight: i < n - 1 ? w : (1 - parseFloat(w) * (n-1)).toFixed(3)
    }));
    setForm(f => ({...f, criteria}));
  };

  const buildPrompt = () => {
    const crit = form.criteria.slice(0, form.criteriaCount).map((c, i) => `
Criterion ${i+1}:
  Signal name: ${c.name || c.signalName}
  Unit: ${c.unit}
  Expression: value ${c.direction} ${c.threshold}
  Weight: ${c.weight}
  On fail: ${c.onFail}
`).join("");

    return `Generate a complete DMFL Decision Unit YAML for:

IDENTITY
Name: ${form.name}
Description: ${form.description}
Domain: ${form.domain}
Pattern: ${pattern}

TRIGGER
Type: ${form.triggerType}
Source: ${form.triggerSource}
Condition: ${form.triggerCondition}
Debounce: ${form.debounce}

CRITERIA (${form.criteriaCount} total)
${crit}

VERDICT POLICY
Proceed threshold: ${form.proceedThreshold}
Hold threshold: ${form.holdThreshold}

ESCALATION
Escalate below confidence: ${form.escalationBelow}
Target: ${form.escalationTarget}
Timeout: ${form.escalationTimeout}
Fallback: ${form.fallbackVerdict}

LINEAGE
Data sources: ${form.lineageSources}
Model ID: ${form.modelId}
Model version: ${form.modelVersion}
Capture mode: ${form.captureMode}
Storage: ${form.storageTarget}
Retention: ${form.retention}

TTL: ${form.ttl}

TAGS
Asset: ${form.assetId}
Site: ${form.siteId}
Owner: ${form.owner}
Criticality: ${form.criticality}
Regulatory: ${form.regulatory}

Generate valid DMFL YAML only. No markdown fences. Weights must sum to 1.000. Generate a real UUID for the id field.`;
  };

  const generate = async () => {
    setLoading(true); setError(""); setGeneratedYaml(""); setPlainSummary(""); setValidation(null);
    try {
      let yaml = await callLLM(cfg, GENERATE_SYSTEM, buildPrompt(), false);
      yaml = yaml.replace(/```ya?ml?\n?/gi, "").replace(/```\n?/g, "").trim();
      setGeneratedYaml(yaml);
      const v = validateDMFL(yaml);
      setValidation(v);
      setStep(8);
      // Generate plain summary
      setSummaryLoading(true);
      try {
        const summary = await callLLM(cfg, EXPLAIN_SYSTEM, `Explain this DMFL Decision Unit:\n\n${yaml}`);
        setPlainSummary(summary);
      } catch(e) { setPlainSummary("Could not generate summary: " + e.message); }
      finally { setSummaryLoading(false); }
    } catch(e) { setError(e.message); }
    finally { setLoading(false); }
  };

  const download = () => {
    const blob = new Blob([generatedYaml], { type:"text/yaml" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${form.name.toLowerCase().replace(/\s+/g,"-") || "decision-unit"}.dmf.yaml`;
    a.click();
  };

  const STEPS = ["Pattern","Identity","Trigger","Criteria","Escalation","Lineage"];
  const stepIdx = step - 1;

  // Step 0: suggestion wizard
  if (step === 0) {
    const currentQ = SUGGEST_QUESTIONS[Object.keys(answers).length];
    return (
      <div style={{ maxWidth: 560, margin:"0 auto", paddingTop: 32 }}>
        <div style={{ color: T.muted, fontSize: 12, fontFamily: T.font, marginBottom: 24,
          padding:"10px 14px", background: T.bg, border:`1px solid ${T.border}`, borderRadius: 6 }}>
          Answer {SUGGEST_QUESTIONS.length} questions and the tool will recommend the right decision pattern.
          You can override the suggestion.
        </div>
        <div style={{ color: T.text, fontSize: 15, fontFamily: T.sans,
          fontWeight: 500, marginBottom: 20 }}>{currentQ.q}</div>
        <div style={{ display:"flex", flexDirection:"column", gap: 8 }}>
          {currentQ.opts.map(([v, label]) => (
            <button key={v} onClick={() => answerQ(currentQ.id, v)}
              style={{ background: T.surface, border:`1px solid ${T.border}`, borderRadius: 8,
                padding:"12px 16px", color: T.text, fontFamily: T.sans, fontSize: 13,
                textAlign:"left", cursor:"pointer", transition:"border-color 0.15s" }}
              onMouseEnter={e => e.target.style.borderColor = T.accent}
              onMouseLeave={e => e.target.style.borderColor = T.border}>
              {label}
            </button>
          ))}
        </div>
        <div style={{ marginTop: 20 }}>
          <Btn variant="ghost" small onClick={() => { setStep(1); setPattern("01-anomaly-action"); }}>
            Skip — choose pattern manually
          </Btn>
        </div>
        {Object.keys(answers).length > 0 && (
          <div style={{ marginTop: 16, display:"flex", gap: 6, flexWrap:"wrap" }}>
            {Object.entries(answers).map(([k, v]) => (
              <Badge key={k} color={T.muted}>{k}: {v}</Badge>
            ))}
          </div>
        )}
      </div>
    );
  }

  // Step 8: result
  if (step === 8) {
    const summarySections = plainSummary.split(/^## /m).filter(Boolean);
    return (
      <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap: 20, height:"calc(100vh - 140px)" }}>
        {/* Left: plain summary */}
        <div style={{ overflowY:"auto", display:"flex", flexDirection:"column", gap: 12 }}>
          <div style={{ display:"flex", alignItems:"center", gap: 12, marginBottom: 4 }}>
            <span style={{ color: T.text, fontFamily: T.font, fontSize: 13 }}>Plain-language summary</span>
            {validation && (
              <Badge color={validation.valid ? T.success : T.danger}>
                {validation.valid ? "Validation passed" : `${validation.issues.length} issue(s)`}
              </Badge>
            )}
          </div>

          {validation && (validation.issues.length > 0 || validation.warnings.length > 0) && (
            <div style={{ background: T.bg, border:`1px solid ${validation.issues.length > 0 ? T.danger : T.warn}44`,
              borderRadius: 6, padding:"10px 14px" }}>
              {validation.issues.map((i, idx) => (
                <div key={idx} style={{ color: T.danger, fontSize: 12, fontFamily: T.font, marginBottom: 3 }}>
                  ✗ {i}
                </div>
              ))}
              {validation.warnings.map((w, idx) => (
                <div key={idx} style={{ color: T.warn, fontSize: 12, fontFamily: T.font, marginBottom: 3 }}>
                  ⚠ {w}
                </div>
              ))}
            </div>
          )}

          {summaryLoading && <div style={{ color: T.accent, fontSize: 13, fontFamily: T.font }}>Generating summary…</div>}

          {summarySections.map((section, i) => {
            const [heading, ...body] = section.split("\n");
            return (
              <div key={i} style={{ background: T.surface, border:`1px solid ${T.border}`,
                borderRadius: 8, padding:"12px 14px" }}>
                <div style={{ color: T.accent, fontFamily: T.font, fontSize: 11,
                  textTransform:"uppercase", letterSpacing:"0.08em", marginBottom: 6 }}>
                  {heading.trim()}
                </div>
                <div style={{ color: T.text, fontSize: 13, fontFamily: T.sans,
                  lineHeight: 1.75, whiteSpace:"pre-wrap" }}>
                  {body.join("\n").trim()}
                </div>
              </div>
            );
          })}

          <div style={{ display:"flex", gap: 8, paddingBottom: 20 }}>
            <Btn onClick={download}>Download .dmf.yaml</Btn>
            <Btn variant="ghost" onClick={() => setStep(1)}>← Edit</Btn>
            <Btn variant="ghost" onClick={() => { setStep(0); setAnswers({}); setGeneratedYaml(""); setPlainSummary(""); setValidation(null); }}>
              Start over
            </Btn>
          </div>
        </div>

        {/* Right: YAML */}
        <div style={{ display:"flex", flexDirection:"column", gap: 8, overflowY:"auto" }}>
          <div style={{ display:"flex", justifyContent:"space-between", alignItems:"center" }}>
            <span style={{ color: T.muted, fontSize: 11, fontFamily: T.font,
              textTransform:"uppercase", letterSpacing:"0.08em" }}>Generated YAML</span>
            <Btn small variant="ghost" onClick={() => navigator.clipboard.writeText(generatedYaml)}>
              Copy
            </Btn>
          </div>
          <pre style={{ flex:1, background: T.bg, border:`1px solid ${T.border}`,
            borderRadius: 6, padding:"12px", margin: 0, color: T.text,
            fontFamily: T.font, fontSize: 11.5, lineHeight: 1.65,
            overflowX:"auto", whiteSpace:"pre-wrap", wordBreak:"break-word" }}>
            {generatedYaml}
          </pre>
        </div>
      </div>
    );
  }

  // Steps 1–7: wizard form
  const patternInfo = PATTERNS.find(p => p[0] === pattern);

  return (
    <div style={{ maxWidth: 640, margin:"0 auto" }}>
      {/* Step indicator */}
      <div style={{ display:"flex", gap: 0, marginBottom: 28, borderBottom:`1px solid ${T.border}`,
        paddingBottom: 14 }}>
        {STEPS.map((s, i) => {
          const idx = i + 1;
          const active = step === idx;
          const done = step > idx;
          return (
            <button key={s} onClick={() => step > idx && setStep(idx)}
              style={{ flex:1, background:"none", border:"none", cursor: done ? "pointer" : "default",
                padding:"4px 0", fontFamily: T.font, fontSize: 11,
                color: active ? T.accent : done ? T.success : T.muted,
                borderBottom: active ? `2px solid ${T.accent}` : "2px solid transparent",
                marginBottom: -15 }}>
              {done ? "✓ " : ""}{s}
            </button>
          );
        })}
      </div>

      {/* Step 1: pattern */}
      {step === 1 && (
        <div>
          {suggestedPattern && (
            <div style={{ background: T.accent + "18", border:`1px solid ${T.accent}44`,
              borderRadius: 8, padding:"10px 14px", marginBottom: 20 }}>
              <span style={{ color: T.accent, fontSize: 12, fontFamily: T.font }}>
                Suggested pattern: </span>
              <span style={{ color: T.text, fontSize: 12, fontFamily: T.sans }}>
                {PATTERNS.find(p => p[0] === suggestedPattern)?.[1]}
              </span>
            </div>
          )}
          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap: 8, marginBottom: 20 }}>
            {PATTERNS.map(([id, name, desc]) => (
              <div key={id} onClick={() => setPattern(id)}
                style={{ background: pattern === id ? T.accent + "22" : T.surface,
                  border:`1px solid ${pattern === id ? T.accent : T.border}`,
                  borderRadius: 8, padding:"12px 14px", cursor:"pointer",
                  transition:"all 0.15s" }}>
                <div style={{ color: T.text, fontSize: 13, fontFamily: T.font,
                  fontWeight: 500, marginBottom: 4 }}>{name}</div>
                <div style={{ color: T.muted, fontSize: 11, lineHeight: 1.5 }}>{desc}</div>
              </div>
            ))}
          </div>
          <div style={{ display:"flex", gap: 8 }}>
            <Btn onClick={() => setStep(2)} disabled={!pattern}>Next →</Btn>
            <Btn variant="ghost" onClick={() => setStep(0)}>← Back</Btn>
          </div>
        </div>
      )}

      {/* Step 2: identity */}
      {step === 2 && (
        <div>
          <div style={{ color: T.muted, fontSize: 11, fontFamily: T.font, marginBottom: 16 }}>
            Pattern: <span style={{ color: T.accent }}>{patternInfo?.[1]}</span>
          </div>
          <Input label="Decision name" value={form.name} onChange={v => setF("name",v)}
            placeholder="Pump-12A Anomaly Shutdown Decision" />
          <Textarea label="Description — what does this decision do?" value={form.description}
            onChange={v => setF("description",v)}
            placeholder="Evaluates AI-scored health for Pump-12A against vibration and temperature criteria to determine whether to initiate shutdown…"
            rows={3} />
          <Select label="Domain" value={form.domain} onChange={v => setF("domain",v)} options={DOMAIN_OPTS} />
          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap: 12 }}>
            <Input label="Asset ID" value={form.assetId} onChange={v => setF("assetId",v)} placeholder="PUMP-12A" />
            <Input label="Site / location" value={form.siteId} onChange={v => setF("siteId",v)} placeholder="Unit-4-East" />
            <Input label="Owner (team or email)" value={form.owner} onChange={v => setF("owner",v)} placeholder="rotating-equipment@ops" />
            <Select label="Criticality" value={form.criticality} onChange={v => setF("criticality",v)} options={CRIT_OPTS} />
          </div>
          <Input label="Regulatory standard (optional)" value={form.regulatory}
            onChange={v => setF("regulatory",v)} placeholder="ISO 13849, IEC 61511, NERC CIP…" />
          <div style={{ display:"flex", gap: 8, marginTop: 8 }}>
            <Btn onClick={() => setStep(3)} disabled={!form.name}>Next →</Btn>
            <Btn variant="ghost" onClick={() => setStep(1)}>← Back</Btn>
          </div>
        </div>
      )}

      {/* Step 3: trigger */}
      {step === 3 && (
        <div>
          <Select label="Trigger type" value={form.triggerType} onChange={v => setF("triggerType",v)}
            options={[["MODEL_OUTPUT","Model output — AI model produces a score"],["SIGNAL_THRESHOLD","Signal threshold — sensor reading crosses a limit"],["SCHEDULE","Schedule — time-based (daily/weekly)"],["EXTERNAL","External — event bus message"]]}
            hint="What wakes this decision up?" />
          {form.triggerType !== "SCHEDULE" && (
            <Input label="Source ID" value={form.triggerSource} onChange={v => setF("triggerSource",v)}
              placeholder={form.triggerType === "MODEL_OUTPUT" ? "mdl-pump-health-v2" : "sig-pump-12a-bearing-temp"}
              hint="Model ID or signal/tag ID" />
          )}
          {form.triggerType !== "SCHEDULE" && (
            <Input label="Activation condition" value={form.triggerCondition} onChange={v => setF("triggerCondition",v)}
              placeholder={form.triggerType === "MODEL_OUTPUT" ? "confidence >= 0.70" : "value >= 85.0"}
              hint="Expression that must be true for the decision to fire" />
          )}
          {form.triggerType === "SCHEDULE" && (
            <Input label="Interval" value={form.triggerSource} onChange={v => setF("triggerSource",v)}
              placeholder="P7D (weekly), P1D (daily), PT1H (hourly)" hint="ISO 8601 duration" />
          )}
          <Input label="Debounce (minimum interval between activations)" value={form.debounce}
            onChange={v => setF("debounce",v)} placeholder="PT2M"
            hint="PT30S–PT5M for most decisions. Prevents rapid re-triggering." />
          <div style={{ display:"flex", gap: 8, marginTop: 8 }}>
            <Btn onClick={() => setStep(4)}>Next →</Btn>
            <Btn variant="ghost" onClick={() => setStep(2)}>← Back</Btn>
          </div>
        </div>
      )}

      {/* Step 4: criteria */}
      {step === 4 && (
        <div>
          <div style={{ display:"flex", alignItems:"center", gap: 12, marginBottom: 16 }}>
            <span style={{ color: T.muted, fontSize: 12, fontFamily: T.font }}>
              Number of criteria:
            </span>
            {[2,3,4,5,6].map(n => (
              <button key={n} onClick={() => adjustCriteriaCount(n)}
                style={{ background: form.criteriaCount === n ? T.accent : T.surface,
                  border:`1px solid ${form.criteriaCount === n ? T.accent : T.border}`,
                  borderRadius: 4, padding:"3px 10px", color: T.text,
                  fontFamily: T.font, fontSize: 12, cursor:"pointer" }}>
                {n}
              </button>
            ))}
            <Btn small variant="ghost" onClick={autoBalance}>Auto-balance weights</Btn>
          </div>

          {form.criteria.slice(0, form.criteriaCount).map((c, i) => (
            <div key={i} style={{ background: T.surface, border:`1px solid ${T.border}`,
              borderRadius: 8, padding:"14px", marginBottom: 12 }}>
              <div style={{ color: T.accent, fontSize: 11, fontFamily: T.font,
                marginBottom: 10, textTransform:"uppercase", letterSpacing:"0.06em" }}>
                Criterion {i+1}
              </div>
              <div style={{ display:"grid", gridTemplateColumns:"2fr 1fr", gap: 10 }}>
                <Input label="Signal / measurement name" value={c.name}
                  onChange={v => setCriterion(i,"name",v)} placeholder="Bearing Temperature" />
                <Input label="Unit" value={c.unit}
                  onChange={v => setCriterion(i,"unit",v)} placeholder="degC" />
              </div>
              <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr 1fr", gap: 10 }}>
                <Select label="Direction" value={c.direction}
                  onChange={v => setCriterion(i,"direction",v)}
                  options={[[">=","≥ (at least)"],["<=","≤ (at most)"],["==","= (equal to)"],["!=","≠ (not equal to)"]]} />
                <Input label="Threshold value" value={c.threshold}
                  onChange={v => setCriterion(i,"threshold",v)} placeholder="95.0" />
                <Input label="Weight (0–1)" value={c.weight}
                  onChange={v => setCriterion(i,"weight",v)} placeholder="0.30"
                  hint="All weights must sum to 1.0" />
              </div>
              <Select label="If this criterion fails…" value={c.onFail}
                onChange={v => setCriterion(i,"onFail",v)} options={ON_FAIL_OPTS} />
            </div>
          ))}

          {/* Weight sum indicator */}
          {(() => {
            const sum = form.criteria.slice(0, form.criteriaCount)
              .reduce((a, c) => a + (parseFloat(c.weight) || 0), 0);
            const ok = Math.abs(sum - 1.0) < 0.005;
            return (
              <div style={{ color: ok ? T.success : T.warn, fontSize: 12, fontFamily: T.font, marginBottom: 12 }}>
                Weight sum: {sum.toFixed(3)} {ok ? "✓" : "— must equal 1.000"}
              </div>
            );
          })()}

          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap: 12, marginTop: 8 }}>
            <Input label="PROCEED threshold" value={form.proceedThreshold}
              onChange={v => setF("proceedThreshold",v)}
              hint="Minimum confidence for autonomous action (0.75–0.95)" />
            <Input label="HOLD threshold" value={form.holdThreshold}
              onChange={v => setF("holdThreshold",v)}
              hint="Must be less than PROCEED threshold (0.40–0.70)" />
          </div>

          <div style={{ display:"flex", gap: 8, marginTop: 8 }}>
            <Btn onClick={() => setStep(5)}>Next →</Btn>
            <Btn variant="ghost" onClick={() => setStep(3)}>← Back</Btn>
          </div>
        </div>
      )}

      {/* Step 5: escalation */}
      {step === 5 && (
        <div>
          <Input label="Escalate when confidence falls below" value={form.escalationBelow}
            onChange={v => setF("escalationBelow",v)} placeholder="0.65"
            hint="When the system is uncertain, route to a human. Typical: 0.55–0.70" />
          <Select label="Escalation target" value={form.escalationTarget}
            onChange={v => setF("escalationTarget",v)} options={ESC_OPTS} />
          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap: 12 }}>
            <Input label="Escalation timeout" value={form.escalationTimeout}
              onChange={v => setF("escalationTimeout",v)} placeholder="PT10M"
              hint="Max wait for human response. PT5M–PT1H typical." />
            <Select label="Fallback if no response" value={form.fallbackVerdict}
              onChange={v => setF("fallbackVerdict",v)}
              options={[["HOLD","HOLD — do nothing (safe default)"],["ABORT","ABORT — emergency stop"]]}
              hint="What to do if timeout expires without human response" />
          </div>
          <div style={{ display:"flex", gap: 8, marginTop: 8 }}>
            <Btn onClick={() => setStep(6)}>Next →</Btn>
            <Btn variant="ghost" onClick={() => setStep(4)}>← Back</Btn>
          </div>
        </div>
      )}

      {/* Step 6: lineage */}
      {step === 6 && (
        <div>
          <Textarea label="Data source signal IDs (one per line)" value={form.lineageSources}
            onChange={v => setF("lineageSources",v)} rows={3}
            placeholder={"sig-pump-12a-bearing-temp\nsig-pump-12a-vibration\nsig-pump-12a-oil-pressure"} />
          <div style={{ display:"grid", gridTemplateColumns:"2fr 1fr", gap: 12 }}>
            <Input label="Model ID (if applicable)" value={form.modelId}
              onChange={v => setF("modelId",v)} placeholder="mdl-pump-health-v2" />
            <Input label="Model version" value={form.modelVersion}
              onChange={v => setF("modelVersion",v)} placeholder="2.1.0" />
          </div>
          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr 1fr", gap: 12 }}>
            <Select label="Capture mode" value={form.captureMode}
              onChange={v => setF("captureMode",v)}
              options={[["FULL","FULL — complete snapshot"],["SUMMARY","SUMMARY — results only"],["HASH_ONLY","HASH_ONLY — tamper-evident, edge-friendly"]]} />
            <Select label="Storage target" value={form.storageTarget}
              onChange={v => setF("storageTarget",v)}
              options={[["both","Both (edge + cloud)"],["edge-local","Edge local only"],["cloud","Cloud only"]]} />
            <Input label="Retention" value={form.retention}
              onChange={v => setF("retention",v)} placeholder="P365D"
              hint="ISO 8601 duration" />
          </div>
          <Input label="Verdict TTL (how long the verdict stays valid)" value={form.ttl}
            onChange={v => setF("ttl",v)} placeholder="PT5M"
            hint="Typical: 2–10× the debounce period" />

          <div style={{ display:"flex", gap: 8, marginTop: 16 }}>
            <Btn onClick={generate} disabled={loading}>
              {loading ? "Generating…" : "Generate Decision Unit →"}
            </Btn>
            <Btn variant="ghost" onClick={() => setStep(5)}>← Back</Btn>
          </div>
          {error && <div style={{ color: T.danger, fontSize: 12, fontFamily: T.font, marginTop: 8 }}>{error}</div>}
        </div>
      )}
    </div>
  );
}

// ── Main app ───────────────────────────────────────────────────────────────
const MODES = ["Explain", "Author", "Settings"];

export default function DMFStudio() {
  const [mode, setMode] = useState("Explain");
  const [cfg, setCfg] = useState({
    baseUrl: "https://api.anthropic.com",
    apiKey: "",
    model: "claude-sonnet-4-20250514",
  });

  return (
    <div style={{ background: T.bg, minHeight:"100vh", color: T.text,
      fontFamily: T.sans }}>

      {/* Header */}
      <div style={{ borderBottom:`1px solid ${T.border}`, padding:"0 28px",
        display:"flex", alignItems:"center", gap: 0, height: 52 }}>
        <div style={{ fontFamily: T.font, fontSize: 14, fontWeight:600,
          color: T.accent, marginRight: 32, letterSpacing:"0.05em" }}>
          DMF Studio
        </div>
        <div style={{ color: T.muted, fontSize: 11, fontFamily: T.font,
          marginRight: 40 }}>Decision Modeling Framework</div>

        {MODES.map(m => (
          <button key={m} onClick={() => setMode(m)}
            style={{ background:"none", border:"none", borderBottom:
              mode === m ? `2px solid ${T.accent}` : "2px solid transparent",
              color: mode === m ? T.text : T.muted, fontFamily: T.font,
              fontSize: 12, padding:"0 16px", height: 52, cursor:"pointer",
              transition:"color 0.15s" }}>
            {m}
          </button>
        ))}

        <div style={{ marginLeft:"auto", display:"flex", alignItems:"center", gap: 8 }}>
          <div style={{ width: 7, height: 7, borderRadius:"50%",
            background: cfg.apiKey ? T.success : T.warn }} />
          <span style={{ color: T.muted, fontSize: 11, fontFamily: T.font }}>
            {cfg.model || "no model set"}
          </span>
        </div>
      </div>

      {/* Mode description bar */}
      <div style={{ borderBottom:`1px solid ${T.border}44`, padding:"8px 28px",
        background: T.surface + "88" }}>
        <span style={{ color: T.muted, fontSize: 11, fontFamily: T.sans }}>
          {mode === "Explain" && "Paste a DMFL Decision Unit YAML to get a plain-language explanation and ask questions about it."}
          {mode === "Author" && "Define a new Decision Unit through a guided form. The LLM generates valid YAML. You review and approve."}
          {mode === "Settings" && "Configure the LLM endpoint. Any OpenAI-compatible API works — Anthropic, Azure, Ollama, vLLM, and more."}
        </span>
      </div>

      {/* Content */}
      <div style={{ padding:"20px 28px" }}>
        {mode === "Explain"  && <ExplainMode cfg={cfg} />}
        {mode === "Author"   && <AuthorMode  cfg={cfg} />}
        {mode === "Settings" && <SettingsPanel cfg={cfg} setCfg={setCfg} />}
      </div>
    </div>
  );
}
