"""
Tests for the DMFS resolution algorithm (dmft.resolve.resolver).

Each test corresponds to a specific resolution path through the
DMFS algorithm. Tests are named after the path they exercise.
"""

from __future__ import annotations

import pytest
from dmf.models import EscalationReason, Verdict
from dmft.resolve.resolver import ResolutionError, Resolver


@pytest.fixture
def resolver() -> Resolver:
    return Resolver()


class TestNominalResolution:
    """All criteria pass — PROCEED verdict expected."""

    def test_verdict_is_proceed(self, resolver, compressor_du, nominal_context):
        record = resolver.resolve(compressor_du, nominal_context)
        assert record.verdict == Verdict.PROCEED

    def test_confidence_is_full(self, resolver, compressor_du, nominal_context):
        record = resolver.resolve(compressor_du, nominal_context)
        # All four criteria pass → confidence = 1.0
        assert abs(record.confidence - 1.0) < 0.001

    def test_all_criteria_pass(self, resolver, compressor_du, nominal_context):
        record = resolver.resolve(compressor_du, nominal_context)
        assert all(r.passed for r in record.criteria_results)

    def test_no_escalation(self, resolver, compressor_du, nominal_context):
        record = resolver.resolve(compressor_du, nominal_context)
        assert not record.escalation_triggered
        assert record.escalation_reason == EscalationReason.NONE

    def test_verdict_record_fields_populated(
        self, resolver, compressor_du, nominal_context
    ):
        record = resolver.resolve(compressor_du, nominal_context)
        assert record.decision_id      == compressor_du.id
        assert record.decision_version == compressor_du.version
        assert record.timestamp
        assert record.ttl_expires_at
        assert record.lineage_ref
        assert record.context_hash
        assert len(record.criteria_results) == 4

    def test_rationale_populated(self, resolver, compressor_du, nominal_context):
        record = resolver.resolve(compressor_du, nominal_context)
        # Check rationale template substitution worked
        assert "0.87" in record.criteria_results[0].rationale


class TestLowConfidenceEscalation:
    """Confidence below threshold_escalation.below → ESCALATE."""

    def test_verdict_is_escalate(
        self, resolver, compressor_du, low_confidence_context
    ):
        record = resolver.resolve(compressor_du, low_confidence_context)
        assert record.verdict == Verdict.ESCALATE

    def test_escalation_triggered(
        self, resolver, compressor_du, low_confidence_context
    ):
        record = resolver.resolve(compressor_du, low_confidence_context)
        assert record.escalation_triggered

    def test_escalation_reason_threshold(
        self, resolver, compressor_du, low_confidence_context
    ):
        record = resolver.resolve(compressor_du, low_confidence_context)
        assert record.escalation_reason == EscalationReason.THRESHOLD

    def test_confidence_below_threshold(
        self, resolver, compressor_du, low_confidence_context
    ):
        record = resolver.resolve(compressor_du, low_confidence_context)
        # c1 (0.45) and c3 (0.15) fail → confidence = 0.30 + 0.10 = 0.40
        assert record.confidence < compressor_du.escalation.threshold_escalation.below  # type: ignore


class TestHardBlockAndAbort:
    """Bearing temp above 95°C → HARD_BLOCK → ABORT."""

    def test_verdict_is_abort(
        self, resolver, compressor_du, hard_block_context
    ):
        record = resolver.resolve(compressor_du, hard_block_context)
        assert record.verdict == Verdict.ABORT

    def test_hard_blocked_by_set(
        self, resolver, compressor_du, hard_block_context
    ):
        record = resolver.resolve(compressor_du, hard_block_context)
        assert record.hard_blocked_by == "c2_bearing_temp"

    def test_confidence_is_zero(
        self, resolver, compressor_du, hard_block_context
    ):
        record = resolver.resolve(compressor_du, hard_block_context)
        assert record.confidence == 0.0

    def test_criteria_after_hard_block_have_zero_contribution(
        self, resolver, compressor_du, hard_block_context
    ):
        record = resolver.resolve(compressor_du, hard_block_context)
        for r in record.criteria_results:
            if r.criterion_id != "c2_bearing_temp":
                assert r.contribution == 0.0


class TestCriteriaEscalation:
    """Oil pressure fails (on_fail=ESCALATE) → ESCALATE regardless of confidence."""

    def test_verdict_is_escalate(
        self, resolver, compressor_du, oil_pressure_low_context
    ):
        record = resolver.resolve(compressor_du, oil_pressure_low_context)
        assert record.verdict == Verdict.ESCALATE

    def test_escalation_reason_criteria(
        self, resolver, compressor_du, oil_pressure_low_context
    ):
        record = resolver.resolve(compressor_du, oil_pressure_low_context)
        assert record.escalation_reason == EscalationReason.CRITERIA

    def test_oil_pressure_criterion_failed(
        self, resolver, compressor_du, oil_pressure_low_context
    ):
        record = resolver.resolve(compressor_du, oil_pressure_low_context)
        c4 = next(r for r in record.criteria_results if r.criterion_id == "c4_oil_pressure")
        assert not c4.passed


class TestResolutionErrors:
    """Error handling — missing inputs, bad expressions."""

    def test_missing_input_raises(self, resolver, compressor_du):
        with pytest.raises(ResolutionError, match="anomaly_score"):
            resolver.resolve(compressor_du, {})

    def test_partial_context_raises(self, resolver, compressor_du, nominal_context):
        partial = {k: v for k, v in nominal_context.items() if k != "bearing_temp_c"}
        with pytest.raises(ResolutionError, match="bearing_temp_c"):
            resolver.resolve(compressor_du, partial)


class TestContextHash:
    """Same context must produce same hash; different context must differ."""

    def test_same_context_same_hash(
        self, resolver, compressor_du, nominal_context
    ):
        r1 = resolver.resolve(compressor_du, nominal_context)
        r2 = resolver.resolve(compressor_du, nominal_context)
        assert r1.context_hash == r2.context_hash

    def test_different_context_different_hash(
        self, resolver, compressor_du, nominal_context, low_confidence_context
    ):
        r1 = resolver.resolve(compressor_du, nominal_context)
        r2 = resolver.resolve(compressor_du, low_confidence_context)
        assert r1.context_hash != r2.context_hash


class TestWeightedSumStrategy:
    """Verify weighted sum is computed correctly."""

    def test_partial_pass_confidence(
        self, resolver, compressor_du, low_confidence_context
    ):
        record = resolver.resolve(compressor_du, low_confidence_context)
        # c1 (0.45) fails, c2 (0.30) passes, c3 (0.15) fails, c4 (0.10) passes
        expected_confidence = 0.30 + 0.10  # = 0.40
        assert abs(record.confidence - expected_confidence) < 0.001
