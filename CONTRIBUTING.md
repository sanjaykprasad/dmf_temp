# Contributing to DMF

## Ground rules

- No direct commits to `main`. All changes go through a pull request.
- All PRs require maintainer review and approval before merging.
- CI must pass before any PR can be merged.
- Schema changes and DMFS specification changes have a higher review bar than documentation changes. See below.

---

## Change categories

### Documentation only
Changes to prose, examples, rationale text, or formatting that do not affect the schema or specification behavior.

- Lowest friction. One review cycle expected.
- Does not require a version bump.

### DMFL schema change
Changes to `schema/v0.1/dmf-schema.yaml` or the field definitions in `docs/dmfl/`.

- Requires maintainer approval.
- Must include updated `schema/v0.1/dmf-schema.json` (regenerated from YAML).
- Must update any affected examples in `examples/`.
- Breaking schema changes require a minor or major version bump per the [versioning policy](./docs/versioning.md).

### DMFS specification change
Changes to conformance requirements, the resolution algorithm, VerdictRecord schema, or escalation behavior in `docs/dmfs/`.

- Highest review bar. These changes affect what every conformant runtime must implement.
- Must clearly state whether the change is breaking for existing Decision Unit definitions or conformant runtimes.
- Non-trivial changes may require a DMF Enhancement Proposal (DEP) — see below.

### Toolchain or runtime documentation
Changes to `docs/dmft/` or `docs/dmfr/`.

- Standard review. One cycle expected.
- Tool interface changes (CLI flags, API endpoints, output schemas) require a version bump.

---

## Workflow

```
1. Fork or create a branch from main
2. Make your changes
3. Validate examples if schema was changed:
     python -m yamllint schema/v0.1/dmf-schema.yaml
     python -m yamllint examples/
4. Run docs locally to check rendering:
     mkdocs serve
5. Open a PR using the pull request template
6. Address review comments
7. Maintainer merges
```

---

## DMF Enhancement Proposals (DEPs)

For significant changes to DMFL grammar or DMFS specification behavior, open a DEP issue before writing any code or documentation. A DEP describes:

- What problem it solves
- What it changes
- What it breaks (if anything)
- Alternatives considered

Use the `DEP` issue template. DEPs are discussed before work begins — this saves revision cycles.

---

## Style guide

**Specification language (DMFS sections)**
Use RFC 2119 keywords where precision matters:
- `MUST` / `MUST NOT` — mandatory requirements
- `SHOULD` / `SHOULD NOT` — strong recommendations
- `MAY` — optional

**Prose**
Short declarative sentences. No executive framing. The spec assumes you already know why you're here.

**Code and YAML blocks**
Always use fenced code blocks with a language tag:
````
```yaml
dmf_version: "0.1"
```
````

**Admonitions**
Use MkDocs Material admonitions for callouts:
```markdown
!!! note
    Informational context.

!!! warning "Breaking Change"
    This affects existing Decision Unit definitions.

!!! danger "Safety Critical"
    Changes to escalation behavior in process safety contexts.
```

---

## Running CI locally

```bash
# Lint YAML
pip install yamllint
yamllint schema/ examples/

# Build docs
pip install mkdocs-material
mkdocs build --strict
```
