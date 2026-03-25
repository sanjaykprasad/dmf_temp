# Studio — LLM Configuration

DMFR Studio connects to any OpenAI-compatible LLM endpoint. The endpoint, API key, and model are configured in the Settings panel at runtime — no code changes required between deployments.

---

## Configuration

Open **Settings** in DMFR Studio and set:

| Field | Description | Example |
|---|---|---|
| Base URL | API endpoint base URL | `https://api.anthropic.com` |
| API Key | Authentication key (`none` for unauthenticated local) | `sk-ant-...` |
| Model name | Model identifier as expected by the endpoint | `claude-sonnet-4-20250514` |

The Settings panel includes preset buttons for common endpoints. All requests go to `{baseUrl}/v1/chat/completions` using the standard OpenAI chat completions format.

---

## Supported endpoints

Any endpoint implementing the OpenAI chat completions API works. Verified configurations:

| Provider | Base URL | Notes |
|---|---|---|
| Anthropic | `https://api.anthropic.com` | Claude models. Requires API key. |
| OpenAI | `https://api.openai.com` | GPT-4o and other models. |
| Azure OpenAI | `https://{resource}.openai.azure.com/openai/deployments/{deployment}` | Data residency support. |
| AWS Bedrock | Via OpenAI-compatible proxy | Claude and other models on AWS. |
| GCP Vertex AI | Via OpenAI-compatible proxy | Gemini models on GCP. |
| Ollama (local) | `http://localhost:11434` | On-premises, no data leaves the network. |
| vLLM (local) | `http://localhost:8000` | GPU-accelerated inference server. |
| llama.cpp server | `http://localhost:8080` | CPU inference, minimal hardware. |

---

## LLM task requirements

Studio uses the LLM for two tasks with different requirements:

### Explain (translate YAML → plain language)
- **Temperature:** 0.2 — allows natural explanatory language without hallucination
- **Max tokens:** ~1,800
- **Critical requirement:** Must follow structured output format (section headers)
- **Context needed:** ~4K tokens (system prompt + schema + YAML)

### Author (form inputs → YAML generation)
- **Temperature:** 0.0 — deterministic, minimal variation
- **Max tokens:** ~2,500
- **Critical requirement:** Must produce syntactically valid YAML. Must not invent field names. Must follow the DMFL schema exactly.
- **Context needed:** ~5K tokens (system prompt + schema + form data)

YAML generation is the harder task. Weaker models frequently produce invalid YAML or invent fields. The JS validator catches this and reports specific errors — but repeated generation failures degrade the authoring experience.

---

## Minimum requirements

```
Context window      8,000 tokens minimum
                    16,000+ recommended (leaves room for large forms and full schema)

Instruction follow  Strong — model must reliably produce structured sections
                    and valid YAML on first or second attempt

YAML generation     Must not hallucinate DMFL field names
                    Must respect weight sum = 1.0 constraint
                    Must follow enum values exactly
```

---

## Recommended models by deployment tier

### Tier 1 — Cloud, no restrictions

| Model | Provider | Notes |
|---|---|---|
| `claude-sonnet-4-20250514` | Anthropic | Strong instruction following, reliable YAML |
| `gpt-4o` | OpenAI | Excellent structured output |
| `gemini-1.5-pro` | Google | Large context window |

### Tier 2 — Cloud with data residency

| Model | Provider | Notes |
|---|---|---|
| Azure OpenAI GPT-4o | Azure | EU/US data residency options |
| AWS Bedrock Claude | AWS | Claude on AWS infrastructure |
| Vertex AI Gemini | GCP | Gemini on GCP infrastructure |

### Tier 3 — On-premises / air-gapped

| Model | Min VRAM | Notes |
|---|---|---|
| `llama3.1:70b` (Ollama) | ~40GB | Recommended minimum for Author mode |
| `mistral-large` (vLLM) | ~40GB | Strong structured output |
| `qwen2.5:72b` (Ollama) | ~40GB | Good YAML generation, smaller footprint than Llama 70B |
| `llama3.1:13b` (Ollama) | ~10GB | Marginal for Author mode. Explain mode works well. |

!!! warning "On-premises minimum"
    Models below 13B parameters are not recommended for Author mode. They frequently produce invalid YAML that fails the JS validator, requiring multiple retries. 7B models are suitable for Explain mode only.

### Tier 4 — CPU-only / very constrained

| Model | Notes |
|---|---|
| `phi3:mini` (3.8B, Ollama) | Explain mode only. Author mode unreliable. |
| `llama3.2:3b` (Ollama) | Explain mode only. |

For CPU-only deployments, consider a hybrid: Explain mode runs locally, Author mode routes to a cloud endpoint.

---

## The validation boundary

The LLM generates; JavaScript validates.

DMFS invariant checking in Studio runs entirely in the browser — no LLM involvement:

```javascript
validateDMFL(yamlText) → { valid, issues[], warnings[] }
// Checks: weight sum, threshold ordering, required fields,
//         enum values, unfilled placeholders, owner/asset tags
```

This is intentional. LLMs cannot reliably verify their own output. A weaker model on a constrained deployment may generate a weight sum of 0.97 or use an invalid enum value. The JS validator catches this with certainty regardless of which LLM produced the YAML.

If validation fails, Studio shows specific errors and the SME can manually edit the YAML or regenerate. The validation quality is constant across all LLM tiers.

---

## Privacy note

When using cloud endpoints, the DMFL YAML and form inputs are sent to the LLM provider. For operational decision definitions that may contain sensitive asset identifiers, signal names, or threshold values, use an on-premises endpoint (Ollama, vLLM) to ensure data stays within your network.
