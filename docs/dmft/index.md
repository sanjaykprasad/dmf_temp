# DMFT — Decision Modeling Framework Toolchain

DMFT is the operational layer of DMF. It is the collection of tools that decision engineers, DevOps practitioners, and operators use to author, validate, deploy, query, and audit Decision Units throughout their lifecycle.

DMFT tools operate on DMFL artifacts and communicate with DMFR instances.

---

## Tools

| Tool | Purpose |
|---|---|
| [`dmf-validate`](./tools/validate.md) | Schema and semantic validation. CI/CD gate. |
| [`dmf-resolve`](./tools/resolve.md) | Local test execution against a context. Unit-test your DUs. |
| [`dmf-lineage`](./tools/lineage.md) | Record, query, and export lineage chains. |
| [`dmf-audit`](./tools/audit.md) | Verdict history, health metrics, incident timelines. |
| [`dmf-diff`](./tools/diff.md) | Version diff. Detect breaking changes before deployment. |

---

## Planned tools (v0.2+)

| Tool | Purpose |
|---|---|
| `dmf-author` | Guided authoring wizard. Templates for common industrial patterns. |
| `dmf-test` | Formal test fixture format. Define scenarios, assert verdicts. |
| `dmf-registry` | Publish, version, and subscribe to Decision Unit definitions. |
| `dmf-sign` | Cryptographic signing for tamper-evident DU deployment. |
| `dmf-migrate` | Version migration for deployed Decision Objects in DMFR. |

---

## Common conventions

All DMFT tools follow consistent CLI patterns:

| Convention | Behavior |
|---|---|
| Exit codes | `0` = success, `1` = validation/logic failure, `2` = input/config error |
| `--output` | All tools: `human` \| `json` \| `yaml`. Default: `human`. |
| `--dry-run` | Available on write/mutating operations. Reports without executing. |
| Config file | `.dmfrc.yaml` in working directory or home directory. |
| Env vars | `DMF_REGISTRY_URL`, `DMF_RUNTIME_URL`, `DMF_OUTPUT_FORMAT`, `DMF_SCHEMA_VERSION` |
| Stdin | All tools accept DMFL content from stdin when file path is `-`. |

---

## Installation

```bash
pip install dmf-toolchain      # planned package name

dmf-validate --version
dmf-resolve --version
```
