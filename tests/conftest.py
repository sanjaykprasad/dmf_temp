"""Shared pytest fixtures for DMFT and DMFR tests."""

from __future__ import annotations

import pytest
from dmf.models import (
    CaptureMode,
    CompositeLogic,
    CriteriaEscalation,
    CriteriaEscalationRule,
    Criterion,
    DecisionUnit,
    Domain,
    EscalationPolicy,
    EscalationTarget,
    EventSpec,
    FallbackVerdict,
    InputRef,
    Layer,
    LineageSpec,
    ModelRef,
    OnFail,
    SourceType,
    StorageTarget,
    ThresholdEscalation,
    TriggerType,
    VerdictPolicy,
    VerdictStrategy,
)


@pytest.fixture
def compressor_du() -> DecisionUnit:
    """
    A minimal but complete Decision Unit for a compressor anomaly decision.
    Used across validator, resolver, and diff tests.
    """
    return DecisionUnit(
        dmf_version = "0.1",
        id          = "3f8a1c2d-4e5b-6789-abcd-ef0123456701",
        version     = "1.0.0",
        name        = "Compressor Anomaly Shutdown Decision",
        description = "Evaluates compressor health to determine shutdown action.",
        domain      = Domain.INDUSTRIAL_OT,
        layer       = Layer.DECISION,
        event_trigger = EventSpec(
            type      = TriggerType.MODEL_OUTPUT,
            source    = "mdl-compressor-health-v3",
            condition = "confidence >= 0.70",
            debounce  = "PT2M",
        ),
        inputs = [
            InputRef(
                name        = "anomaly_score",
                source_type = SourceType.AI_MODEL_OUTPUT,
                source_ref  = "mdl-compressor-health-v3",
                field       = "predictions.anomaly_score",
                description = "Composite anomaly score [0.0=healthy, 1.0=critical]",
            ),
            InputRef(
                name        = "bearing_temp_c",
                source_type = SourceType.DATA_MODEL,
                source_ref  = "sig-comp-01-bearing-temp",
                unit        = "degC",
                description = "Bearing temperature from PT100 sensor",
            ),
            InputRef(
                name        = "vibration_rms",
                source_type = SourceType.DATA_MODEL,
                source_ref  = "sig-comp-01-vibration-rms",
                unit        = "mm/s",
                description = "RMS vibration from accelerometer",
            ),
            InputRef(
                name        = "oil_pressure_bar",
                source_type = SourceType.DATA_MODEL,
                source_ref  = "sig-comp-01-oil-pressure",
                unit        = "bar",
                description = "Lube oil supply pressure",
            ),
        ],
        criteria = [
            Criterion(
                id         = "c1_anomaly_severity",
                name       = "AI Anomaly Score Threshold",
                input_ref  = "anomaly_score",
                expression = "value >= 0.80",
                weight     = 0.45,
                rationale  = "Anomaly score {value} exceeds threshold 0.80",
                on_fail    = OnFail.REDUCE_CONFIDENCE,
            ),
            Criterion(
                id         = "c2_bearing_temp",
                name       = "Bearing Temperature Critical Limit",
                input_ref  = "bearing_temp_c",
                expression = "value <= 95.0",
                weight     = 0.30,
                rationale  = "Bearing temperature {value}°C at or below 95°C limit",
                on_fail    = OnFail.HARD_BLOCK,
            ),
            Criterion(
                id         = "c3_vibration",
                name       = "Vibration RMS Alert Band",
                input_ref  = "vibration_rms",
                expression = "value >= 7.1",
                weight     = 0.15,
                rationale  = "Vibration RMS {value} mm/s exceeds 7.1 mm/s alert threshold",
                on_fail    = OnFail.REDUCE_CONFIDENCE,
            ),
            Criterion(
                id         = "c4_oil_pressure",
                name       = "Oil Pressure Low Limit",
                input_ref  = "oil_pressure_bar",
                expression = "value >= 1.8",
                weight     = 0.10,
                rationale  = "Oil pressure {value} bar at or above 1.8 bar minimum",
                on_fail    = OnFail.ESCALATE,
            ),
        ],
        verdict_policy = VerdictPolicy(
            strategy          = VerdictStrategy.WEIGHTED_SUM,
            proceed_threshold = 0.80,
            hold_threshold    = 0.55,
            abort_conditions  = ["c2_bearing_temp"],
        ),
        escalation = EscalationPolicy(
            threshold_escalation = ThresholdEscalation(
                enabled = True,
                below   = 0.65,
            ),
            criteria_escalation = CriteriaEscalation(
                enabled = True,
                rules   = [
                    CriteriaEscalationRule(
                        criterion_id = "c4_oil_pressure",
                        on_state     = "FAIL",
                    )
                ],
            ),
            escalation_target = EscalationTarget.HUMAN_QUEUE,
            timeout           = "PT8M",
            fallback_verdict  = FallbackVerdict.HOLD,
        ),
        lineage = LineageSpec(
            data_sources   = [
                "sig-comp-01-bearing-temp",
                "sig-comp-01-vibration-rms",
                "sig-comp-01-oil-pressure",
            ],
            model_refs     = [ModelRef(id="mdl-compressor-health-v3", version="3.1.2")],
            capture_mode   = CaptureMode.FULL,
            storage_target = StorageTarget.BOTH,
            retention      = "P365D",
        ),
        ttl  = "PT3M",
        tags = {
            "asset":       "COMP-C01",
            "site":        "Downstream-Processing-Unit-4",
            "owner":       "rotating-equipment-team@ops",
            "criticality": "HIGH",
        },
    )


@pytest.fixture
def nominal_context() -> dict:
    """All criteria pass — should produce PROCEED."""
    return {
        "anomaly_score":   0.87,
        "bearing_temp_c":  88.3,
        "vibration_rms":   9.2,
        "oil_pressure_bar": 2.1,
    }


@pytest.fixture
def low_confidence_context() -> dict:
    """Anomaly and vibration below threshold — low confidence, should ESCALATE."""
    return {
        "anomaly_score":   0.55,   # fails c1
        "bearing_temp_c":  82.0,   # passes c2
        "vibration_rms":   5.0,    # fails c3
        "oil_pressure_bar": 2.2,   # passes c4
    }


@pytest.fixture
def hard_block_context() -> dict:
    """Bearing temperature above critical limit — should ABORT."""
    return {
        "anomaly_score":    0.91,
        "bearing_temp_c":   98.5,  # fails c2 (HARD_BLOCK + abort_condition)
        "vibration_rms":    9.5,
        "oil_pressure_bar": 2.0,
    }


@pytest.fixture
def oil_pressure_low_context() -> dict:
    """Oil pressure below minimum — criteria escalation should trigger."""
    return {
        "anomaly_score":    0.85,
        "bearing_temp_c":   87.0,
        "vibration_rms":    8.0,
        "oil_pressure_bar": 1.2,   # fails c4 (ESCALATE on_fail)
    }
