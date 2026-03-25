"""
dmf.models
----------
Pydantic v2 models that mirror the DMFL schema (schema/v0.1/dmf-schema.yaml).
These are the canonical Python representations of every DMFL construct.
Used by DMFT tools and the DMFR runtime — single source of truth.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


# ── Enumerations ──────────────────────────────────────────────────────────────

class Domain(str, Enum):
    INDUSTRIAL_OT   = "INDUSTRIAL_OT"
    AI_ML_PIPELINE  = "AI_ML_PIPELINE"
    ENTERPRISE_IT   = "ENTERPRISE_IT"
    CROSS_DOMAIN    = "CROSS_DOMAIN"


class Layer(str, Enum):
    DECISION = "DECISION"


class TriggerType(str, Enum):
    SIGNAL_THRESHOLD = "SIGNAL_THRESHOLD"
    MODEL_OUTPUT     = "MODEL_OUTPUT"
    SCHEDULE         = "SCHEDULE"
    EXTERNAL         = "EXTERNAL"
    COMPOSITE        = "COMPOSITE"


class CompositeLogic(str, Enum):
    AND = "AND"
    OR  = "OR"


class SourceType(str, Enum):
    DATA_MODEL       = "DATA_MODEL"
    AI_MODEL_OUTPUT  = "AI_MODEL_OUTPUT"
    DECISION_VERDICT = "DECISION_VERDICT"


class OnFail(str, Enum):
    REDUCE_CONFIDENCE = "REDUCE_CONFIDENCE"
    HARD_BLOCK        = "HARD_BLOCK"
    ESCALATE          = "ESCALATE"


class VerdictStrategy(str, Enum):
    WEIGHTED_SUM = "WEIGHTED_SUM"
    MAJORITY     = "MAJORITY"
    UNANIMOUS    = "UNANIMOUS"
    CUSTOM       = "CUSTOM"


class Verdict(str, Enum):
    PROCEED  = "PROCEED"
    HOLD     = "HOLD"
    ESCALATE = "ESCALATE"
    ABORT    = "ABORT"


class EscalationTarget(str, Enum):
    HUMAN_QUEUE      = "HUMAN_QUEUE"
    SUPERVISOR_AGENT = "SUPERVISOR_AGENT"
    DUAL_APPROVAL    = "DUAL_APPROVAL"


class FallbackVerdict(str, Enum):
    HOLD  = "HOLD"
    ABORT = "ABORT"


class CaptureMode(str, Enum):
    FULL      = "FULL"
    SUMMARY   = "SUMMARY"
    HASH_ONLY = "HASH_ONLY"


class StorageTarget(str, Enum):
    EDGE_LOCAL = "edge-local"
    CLOUD      = "cloud"
    BOTH       = "both"


class EscalationReason(str, Enum):
    THRESHOLD = "THRESHOLD"
    CRITERIA  = "CRITERIA"
    NONE      = "NONE"


# ── EventSpec ─────────────────────────────────────────────────────────────────

class ScheduleSpec(BaseModel):
    interval: str | None = None   # ISO 8601 duration
    cron: str | None = None

    @model_validator(mode="after")
    def one_of(self) -> "ScheduleSpec":
        if not self.interval and not self.cron:
            raise ValueError("schedule requires either interval or cron")
        return self


class EventSpec(BaseModel):
    type: TriggerType
    source: str | None = None
    condition: str | None = None
    debounce: str | None = None           # ISO 8601 duration
    schedule: ScheduleSpec | None = None
    logic: CompositeLogic | None = None
    sub_triggers: list["EventSpec"] | None = None

    @model_validator(mode="after")
    def validate_type_requirements(self) -> "EventSpec":
        if self.type == TriggerType.SCHEDULE:
            if not self.schedule:
                raise ValueError("SCHEDULE trigger requires schedule block")
        elif self.type == TriggerType.COMPOSITE:
            if not self.logic or not self.sub_triggers:
                raise ValueError("COMPOSITE trigger requires logic and sub_triggers")
        else:
            if not self.source or not self.condition:
                raise ValueError(f"{self.type} trigger requires source and condition")
        return self


# ── InputRef ──────────────────────────────────────────────────────────────────

class InputRef(BaseModel):
    name: str
    source_type: SourceType
    source_ref: str
    field: str | None = None
    unit: str | None = None
    description: str | None = None


# ── Criterion ─────────────────────────────────────────────────────────────────

class Criterion(BaseModel):
    id: str
    name: str
    input_ref: str
    expression: str
    weight: Annotated[float, Field(ge=0.0, le=1.0)]
    rationale: str
    on_fail: OnFail


# ── VerdictPolicy ─────────────────────────────────────────────────────────────

class VerdictPolicy(BaseModel):
    strategy: VerdictStrategy
    proceed_threshold: Annotated[float, Field(ge=0.0, le=1.0)]
    hold_threshold: Annotated[float, Field(ge=0.0, le=1.0)]
    abort_conditions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def thresholds_ordered(self) -> "VerdictPolicy":
        if self.proceed_threshold <= self.hold_threshold:
            raise ValueError(
                f"proceed_threshold ({self.proceed_threshold}) must be "
                f"greater than hold_threshold ({self.hold_threshold})"
            )
        return self


# ── EscalationPolicy ──────────────────────────────────────────────────────────

class ThresholdEscalation(BaseModel):
    enabled: bool
    below: float | None = None

    @model_validator(mode="after")
    def below_required_when_enabled(self) -> "ThresholdEscalation":
        if self.enabled and self.below is None:
            raise ValueError("threshold_escalation.below required when enabled")
        return self


class CriteriaEscalationRule(BaseModel):
    criterion_id: str
    on_state: str  # FAIL | PASS


class CriteriaEscalation(BaseModel):
    enabled: bool
    rules: list[CriteriaEscalationRule] = Field(default_factory=list)

    @model_validator(mode="after")
    def rules_required_when_enabled(self) -> "CriteriaEscalation":
        if self.enabled and not self.rules:
            raise ValueError("criteria_escalation.rules required when enabled")
        return self


class EscalationPolicy(BaseModel):
    threshold_escalation: ThresholdEscalation
    criteria_escalation: CriteriaEscalation
    escalation_target: EscalationTarget | None = None
    timeout: str | None = None            # ISO 8601 duration
    fallback_verdict: FallbackVerdict | None = None

    @model_validator(mode="after")
    def validate_escalation_requirements(self) -> "EscalationPolicy":
        any_enabled = (
            self.threshold_escalation.enabled
            or self.criteria_escalation.enabled
        )
        if any_enabled and not self.escalation_target:
            raise ValueError("escalation_target required when any escalation is enabled")
        needs_fallback = self.escalation_target in (
            EscalationTarget.HUMAN_QUEUE,
            EscalationTarget.DUAL_APPROVAL,
        )
        if needs_fallback and not self.fallback_verdict:
            raise ValueError(
                "fallback_verdict required when escalation_target is "
                "HUMAN_QUEUE or DUAL_APPROVAL"
            )
        if self.timeout and not self.fallback_verdict:
            raise ValueError("fallback_verdict required when timeout is set")
        return self


# ── LineageSpec ───────────────────────────────────────────────────────────────

class ModelRef(BaseModel):
    id: str
    version: str


class LineageSpec(BaseModel):
    data_sources: list[str] = Field(default_factory=list)
    model_refs: list[ModelRef] = Field(default_factory=list)
    capture_mode: CaptureMode
    storage_target: StorageTarget
    retention: str | None = None          # ISO 8601 duration

    @model_validator(mode="after")
    def at_least_one_source(self) -> "LineageSpec":
        if not self.data_sources and not self.model_refs:
            raise ValueError("lineage requires at least one data_source or model_ref")
        return self


# ── DecisionUnit ──────────────────────────────────────────────────────────────

class DecisionUnit(BaseModel):
    dmf_version: str
    id: str
    version: str
    name: str
    description: str | None = None
    domain: Domain
    layer: Layer
    event_trigger: EventSpec
    inputs: list[InputRef]
    criteria: list[Criterion]
    verdict_policy: VerdictPolicy
    escalation: EscalationPolicy
    lineage: LineageSpec
    ttl: str                              # ISO 8601 duration — e.g. PT5M
    tags: dict[str, str] = Field(default_factory=dict)

    @field_validator("layer")
    @classmethod
    def layer_must_be_decision(cls, v: Layer) -> Layer:
        if v != Layer.DECISION:
            raise ValueError("layer must be DECISION")
        return v

    @model_validator(mode="after")
    def weights_sum_to_one(self) -> "DecisionUnit":
        total = sum(c.weight for c in self.criteria)
        if abs(total - 1.0) > 0.001:
            raise ValueError(
                f"criterion weights must sum to 1.0 (±0.001), got {total:.4f}"
            )
        return self

    @model_validator(mode="after")
    def input_refs_valid(self) -> "DecisionUnit":
        input_names = {i.name for i in self.inputs}
        for criterion in self.criteria:
            if criterion.input_ref not in input_names:
                raise ValueError(
                    f"criterion '{criterion.id}' references unknown input '{criterion.input_ref}'"
                )
        return self

    @model_validator(mode="after")
    def escalation_refs_valid(self) -> "DecisionUnit":
        criterion_ids = {c.id for c in self.criteria}
        for rule in self.escalation.criteria_escalation.rules:
            if rule.criterion_id not in criterion_ids:
                raise ValueError(
                    f"escalation rule references unknown criterion '{rule.criterion_id}'"
                )
        for cid in self.verdict_policy.abort_conditions:
            if cid not in criterion_ids:
                raise ValueError(
                    f"abort_condition references unknown criterion '{cid}'"
                )
        return self

    @property
    def input_map(self) -> dict[str, InputRef]:
        return {i.name: i for i in self.inputs}

    @property
    def criterion_map(self) -> dict[str, Criterion]:
        return {c.id: c for c in self.criteria}


# ── VerdictRecord — produced by DMFR after resolution ─────────────────────────

class CriterionResult(BaseModel):
    criterion_id: str
    name: str
    passed: bool
    input_value: Any
    contribution: float
    rationale: str


class VerdictRecord(BaseModel):
    decision_id: str
    decision_version: str
    verdict: Verdict
    confidence: float
    rationale: str
    criteria_results: list[CriterionResult]
    escalation_triggered: bool
    escalation_reason: EscalationReason
    hard_blocked_by: str | None = None
    timestamp: str                        # ISO 8601 UTC
    ttl_expires_at: str                   # ISO 8601 UTC
    lineage_ref: str                      # UUID reference to LineageRecord
    context_hash: str                     # SHA-256 of resolved inputs
