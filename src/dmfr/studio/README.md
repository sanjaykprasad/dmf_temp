# DMFR Studio

Web-based authoring and comprehension surface for the DMF runtime.

## Usage

```jsx
import DMFStudio from './DMFStudio'

function App() {
  return <DMFStudio />
}
```

Requires React 18+. No additional packages.

## Modes

**Explain** — Paste DMFL YAML, get plain-language explanation. Ask follow-up questions.

**Author** — Guided 6-step form. LLM generates YAML. JS validates DMFS invariants. SME reviews and downloads.

**Settings** — Configure LLM endpoint (any OpenAI-compatible API).

## LLM configuration

Set in the Settings panel at runtime:
- **Base URL** — `https://api.anthropic.com` | `http://localhost:11434` (Ollama) | any OpenAI-compatible endpoint
- **API Key** — your key, or `none` for local endpoints
- **Model** — `claude-sonnet-4-20250514` | `llama3.1:70b` | `gpt-4o` | any compatible model

See [docs/dmfr/studio-llm.md](../docs/dmfr/studio-llm.md) for full LLM requirements and deployment tier guidance.

## Validation

DMFS invariant checking runs in JavaScript — no LLM involvement.
The LLM generates; the validator certifies.
