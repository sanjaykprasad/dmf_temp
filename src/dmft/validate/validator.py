"""
dmft.validate.validator
-----------------------
Five-stage DMFL validator implementing all DMFS invariants.

Stages:
  1. YAML syntax           — file parses as valid YAML
  2. Schema / Pydantic     — all required fields, correct types, enum values
  3. Semantic invariants   — DMFS INV_001 through INV_010
  4. Graph integrity       — cross-DU reference validation (directory mode)
  5. Quality warnings      — non-blocking hygiene checks (QUAL_*)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Sequence

from dmf.loader import DMFLoadError, load
from dmf.models import (
    DecisionUnit,
    EscalationTarget,
    Layer,
    TriggerType,
)


# ── Issue model ───────────────────────────────────────────────────────────────

class Severity(str, Enum):
    ERROR   = "ERROR"
    WARNING = "WARNING"
    INFO    = "INFO"


class Stage(str, Enum):
    STRUCTURAL  = "structural"
    INVARIANTS  = "invariants"
    GRAPH       = "graph"
    QUALITY     = "quality"


@dataclass
class Issue:
    severity: Severity
    stage: Stage
    code: str
    message: str
    field_path: str = ""


@dataclass
class ValidationResult:
    path: str
    du_id: str = ""
    du_name: str = ""
    issues: list[Issue] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not any(i.severity == Severity.ERROR for i in self.issues)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == Severity.ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == Severity.WARNING]

    def summary(self) -> dict:
        return {
            "valid": self.valid,
            "path": self.path,
            "du_id": self.du_id,
            "du_name": self.du_name,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [
                {
                    "severity": i.severity.value,
                    "stage": i.stage.value,
                    "code": i.code,
                    "message": i.message,
                    "field_path": i.field_path,
                }
                for i in self.issues
            ],
        }


# ── ISO 8601 duration pattern (basic) ────────────────────────────────────────

_DURATION_RE = re.compile(
    r"^P(?:\d+Y)?(?:\d+M)?(?:\d+W)?(?:\d+D)?(?:T(?:\d+H)?(?:\d+M)?(?:\d+(?:\.\d+)?S)?)?$"
)


def _valid_duration(value: str | None) -> bool:
    if not value:
        return True
    return bool(_DURATION_RE.match(value))


# ── Validator ─────────────────────────────────────────────────────────────────

class Validator:
    """
    Validates a single DMFL file through all five stages.
    Instantiate once, call .validate(path) for each file.
    """

    def validate(self, path: Path, strict: bool = True) -> ValidationResult:
        result = ValidationResult(path=str(path))

        # Stage 1 + 2: YAML parse + Pydantic schema
        try:
            du = load(path)
        except DMFLoadError as exc:
            result.issues.append(Issue(
                severity=Severity.ERROR,
                stage=Stage.STRUCTURAL,
                code="STR_000",
                message=str(exc.message),
            ))
            return result  # Cannot proceed without a parsed DU

        result.du_id   = du.id
        result.du_name = du.name

        # Stage 3: Semantic invariants
        self._check_invariants(du, result)

        # Stage 4: Graph integrity (requires directory context — skipped here)
        # Called separately by validate_directory()

        # Stage 5: Quality warnings (non-blocking)
        self._check_quality(du, result, strict)

        return result

    # ── Stage 3: invariants ───────────────────────────────────────────────────

    def _check_invariants(self, du: DecisionUnit, result: ValidationResult) -> None:

        # INV_001: layer must be DECISION (also enforced by Pydantic, belt+suspenders)
        if du.layer != Layer.DECISION:
            result.issues.append(Issue(
                severity=Severity.ERROR, stage=Stage.INVARIANTS,
                code="INV_001", message="layer must be DECISION",
                field_path="layer",
            ))

        # INV_002: proceed_threshold > hold_threshold (also Pydantic)
        if du.verdict_policy.proceed_threshold <= du.verdict_policy.hold_threshold:
            result.issues.append(Issue(
                severity=Severity.ERROR, stage=Stage.INVARIANTS,
                code="INV_002",
                message=(
                    f"proceed_threshold ({du.verdict_policy.proceed_threshold}) "
                    f"must be greater than hold_threshold ({du.verdict_policy.hold_threshold})"
                ),
                field_path="verdict_policy",
            ))

        # INV_003: weights sum to 1.0 ±0.001
        weight_sum = sum(c.weight for c in du.criteria)
        if abs(weight_sum - 1.0) > 0.001:
            result.issues.append(Issue(
                severity=Severity.ERROR, stage=Stage.INVARIANTS,
                code="INV_003",
                message=f"criterion weights sum to {weight_sum:.4f}, must be 1.0 (±0.001)",
                field_path="criteria[*].weight",
            ))

        # INV_004: all input_refs reference a declared input
        input_names = {i.name for i in du.inputs}
        for criterion in du.criteria:
            if criterion.input_ref not in input_names:
                result.issues.append(Issue(
                    severity=Severity.ERROR, stage=Stage.INVARIANTS,
                    code="INV_004",
                    message=(
                        f"criterion '{criterion.id}' references "
                        f"undeclared input '{criterion.input_ref}'"
                    ),
                    field_path=f"criteria[{criterion.id}].input_ref",
                ))

        # INV_005: escalation criteria_escalation rules reference declared criteria
        criterion_ids = {c.id for c in du.criteria}
        for rule in du.escalation.criteria_escalation.rules:
            if rule.criterion_id not in criterion_ids:
                result.issues.append(Issue(
                    severity=Severity.ERROR, stage=Stage.INVARIANTS,
                    code="INV_005",
                    message=(
                        f"escalation rule references undeclared "
                        f"criterion '{rule.criterion_id}'"
                    ),
                    field_path="escalation.criteria_escalation.rules",
                ))

        # INV_006: abort_conditions reference declared criteria
        for cid in du.verdict_policy.abort_conditions:
            if cid not in criterion_ids:
                result.issues.append(Issue(
                    severity=Severity.ERROR, stage=Stage.INVARIANTS,
                    code="INV_006",
                    message=f"abort_condition references undeclared criterion '{cid}'",
                    field_path="verdict_policy.abort_conditions",
                ))

        # INV_007: ttl must be a valid, non-empty duration
        if not du.ttl or not _valid_duration(du.ttl):
            result.issues.append(Issue(
                severity=Severity.ERROR, stage=Stage.INVARIANTS,
                code="INV_007",
                message=f"ttl '{du.ttl}' is not a valid ISO 8601 duration",
                field_path="ttl",
            ))

        # INV_008: fallback_verdict required for HUMAN_QUEUE / DUAL_APPROVAL
        needs_fallback = du.escalation.escalation_target in (
            EscalationTarget.HUMAN_QUEUE,
            EscalationTarget.DUAL_APPROVAL,
        )
        if needs_fallback and not du.escalation.fallback_verdict:
            result.issues.append(Issue(
                severity=Severity.ERROR, stage=Stage.INVARIANTS,
                code="INV_008",
                message=(
                    f"fallback_verdict required when escalation_target is "
                    f"{du.escalation.escalation_target}"
                ),
                field_path="escalation.fallback_verdict",
            ))

        # INV_009: fallback_verdict required when timeout is set
        if du.escalation.timeout and not du.escalation.fallback_verdict:
            result.issues.append(Issue(
                severity=Severity.ERROR, stage=Stage.INVARIANTS,
                code="INV_009",
                message="fallback_verdict required when timeout is set",
                field_path="escalation.fallback_verdict",
            ))

        # INV_010: COMPOSITE trigger requires logic and sub_triggers
        et = du.event_trigger
        if et.type == TriggerType.COMPOSITE:
            if not et.logic or not et.sub_triggers:
                result.issues.append(Issue(
                    severity=Severity.ERROR, stage=Stage.INVARIANTS,
                    code="INV_010",
                    message="COMPOSITE trigger requires logic and sub_triggers",
                    field_path="event_trigger",
                ))

    # ── Stage 5: quality warnings ─────────────────────────────────────────────

    def _check_quality(
        self, du: DecisionUnit, result: ValidationResult, strict: bool
    ) -> None:
        sev = Severity.ERROR if strict else Severity.WARNING

        if not du.description:
            result.issues.append(Issue(
                severity=sev, stage=Stage.QUALITY,
                code="QUAL_001",
                message="description is empty or missing",
                field_path="description",
            ))

        for criterion in du.criteria:
            if not criterion.rationale:
                result.issues.append(Issue(
                    severity=sev, stage=Stage.QUALITY,
                    code="QUAL_002",
                    message=f"criterion '{criterion.id}' has empty rationale",
                    field_path=f"criteria[{criterion.id}].rationale",
                ))

        if not du.tags.get("asset") or not du.tags.get("owner"):
            result.issues.append(Issue(
                severity=Severity.WARNING, stage=Stage.QUALITY,
                code="QUAL_003",
                message="tags.asset and/or tags.owner are missing",
                field_path="tags",
            ))

        for criterion in du.criteria:
            if criterion.weight < 0.05:
                result.issues.append(Issue(
                    severity=Severity.WARNING, stage=Stage.QUALITY,
                    code="QUAL_004",
                    message=(
                        f"criterion '{criterion.id}' has weight {criterion.weight:.3f} "
                        f"— below recommended minimum of 0.05"
                    ),
                    field_path=f"criteria[{criterion.id}].weight",
                ))


# ── Graph integrity (directory mode) ─────────────────────────────────────────

def check_graph_integrity(
    units: dict[str, DecisionUnit]
) -> list[Issue]:
    """
    Check cross-DU reference integrity across a directory of Decision Units.
    Returns a list of graph-level issues (GRP_*).
    """
    issues: list[Issue] = []
    all_ids = {du.id for du in units.values()}

    for path_str, du in units.items():
        # GRP_002: DECISION_VERDICT inputs must reference a known DU id
        from dmf.models import SourceType
        for inp in du.inputs:
            if inp.source_type == SourceType.DECISION_VERDICT:
                if inp.source_ref not in all_ids:
                    issues.append(Issue(
                        severity=Severity.ERROR,
                        stage=Stage.GRAPH,
                        code="GRP_002",
                        message=(
                            f"[{du.name}] DECISION_VERDICT input '{inp.name}' "
                            f"references unknown Decision Unit '{inp.source_ref}'"
                        ),
                        field_path=f"inputs[{inp.name}].source_ref",
                    ))

    # GRP_001: circular dependency detection via DFS
    # Build adjacency: du.id → set of upstream DU ids it depends on
    from dmf.models import SourceType as ST
    deps: dict[str, set[str]] = {}
    id_to_du = {du.id: du for du in units.values()}

    for du in units.values():
        deps[du.id] = {
            inp.source_ref
            for inp in du.inputs
            if inp.source_type == ST.DECISION_VERDICT
            and inp.source_ref in all_ids
        }

    def has_cycle(node: str, visited: set[str], stack: set[str]) -> bool:
        visited.add(node)
        stack.add(node)
        for neighbour in deps.get(node, set()):
            if neighbour not in visited:
                if has_cycle(neighbour, visited, stack):
                    return True
            elif neighbour in stack:
                return True
        stack.discard(node)
        return False

    visited: set[str] = set()
    for du_id in deps:
        if du_id not in visited:
            if has_cycle(du_id, visited, set()):
                du_name = id_to_du[du_id].name if du_id in id_to_du else du_id
                issues.append(Issue(
                    severity=Severity.ERROR,
                    stage=Stage.GRAPH,
                    code="GRP_001",
                    message=f"circular event_trigger chain detected involving '{du_name}'",
                    field_path="event_trigger",
                ))

    return issues
