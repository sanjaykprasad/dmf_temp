.PHONY: install test test-dmft test-dmfr test-cov lint typecheck \
        schema validate-examples resolve-nominal resolve-hard-block \
        docs-serve docs-build run-dev clean

# ── Setup ─────────────────────────────────────────────────────────────────────

install:
	pip install -e ".[dev]"

# ── Testing ───────────────────────────────────────────────────────────────────

test:
	pytest tests/ -v --tb=short

test-dmft:
	pytest tests/dmft/ -v --tb=short

test-dmfr:
	pytest tests/dmfr/ -v --tb=short

test-cov:
	pytest tests/ --cov=src --cov-report=term-missing --cov-report=html

# ── Code quality ──────────────────────────────────────────────────────────────

lint:
	ruff check src/ tests/

typecheck:
	mypy src/dmf src/dmft src/dmfr

# ── Schema ────────────────────────────────────────────────────────────────────
# Regenerate schema/v0.1/dmf-schema.json from Pydantic models.
# Run this after any change to src/dmf/models.py.
# CI will fail if this is out of sync.

schema:
	python - <<'EOF'
	import json, sys
	sys.path.insert(0, "src")
	from dmf.models import DecisionUnit
	from pathlib import Path
	schema = DecisionUnit.model_json_schema()
	out = Path("schema/v0.1/dmf-schema.json")
	out.parent.mkdir(parents=True, exist_ok=True)
	out.write_text(json.dumps(schema, indent=2))
	print(f"Written: {out}  ({len(json.dumps(schema))} bytes)")
	EOF

# ── Examples ──────────────────────────────────────────────────────────────────

validate-examples:
	dmf-validate --mode lenient examples/

resolve-nominal:
	dmf-resolve examples/compressor-shutdown.dmf.yaml \
	  --context examples/contexts/compressor-nominal.json --explain

resolve-hard-block:
	dmf-resolve examples/compressor-shutdown.dmf.yaml \
	  --context examples/contexts/compressor-hard-block.json --explain

resolve-low-confidence:
	dmf-resolve examples/compressor-shutdown.dmf.yaml \
	  --context examples/contexts/compressor-low-confidence.json --explain

# ── Documentation ─────────────────────────────────────────────────────────────

docs-serve:
	mkdocs serve

docs-build:
	mkdocs build --strict

# ── Runtime ───────────────────────────────────────────────────────────────────

run-dev:
	dmfr start --du-dir examples/ --no-mqtt --log-level DEBUG

status:
	dmfr status

# ── Housekeeping ──────────────────────────────────────────────────────────────

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	rm -rf .coverage htmlcov/ dist/ build/ *.egg-info site/
