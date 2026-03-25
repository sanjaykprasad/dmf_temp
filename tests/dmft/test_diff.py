"""Tests for dmft.diff.differ."""

from __future__ import annotations

import pytest
from dmf.models import Domain, VerdictPolicy, VerdictStrategy
from dmft.diff.differ import BumpLevel, Differ


@pytest.fixture
def differ() -> Differ:
    return Differ()


class TestNoDiff:
    def test_identical_units_no_changes(self, differ, compressor_du):
        result = differ.diff(compressor_du, compressor_du)
        assert not result.changes
        assert result.recommended_bump == BumpLevel.NONE
        assert not result.has_breaking_changes


class TestBreakingChanges:
    def test_threshold_change_is_major(self, differ, compressor_du):
        v2 = compressor_du.model_copy(
            update={
                "version": "2.0.0",
                "verdict_policy": VerdictPolicy(
                    strategy=VerdictStrategy.WEIGHTED_SUM,
                    proceed_threshold=0.85,   # changed
                    hold_threshold=0.55,
                ),
            }
        )
        result = differ.diff(compressor_du, v2)
        assert result.has_breaking_changes
        paths = [c.field_path for c in result.changes]
        assert "verdict_policy.proceed_threshold" in paths

    def test_domain_change_is_major(self, differ, compressor_du):
        v2 = compressor_du.model_copy(
            update={"version": "2.0.0", "domain": Domain.ENTERPRISE_IT}
        )
        result = differ.diff(compressor_du, v2)
        assert result.has_breaking_changes

    def test_criterion_removal_is_major(self, differ, compressor_du):
        v2 = compressor_du.model_copy(
            update={
                "version": "2.0.0",
                "criteria": compressor_du.criteria[:3],  # remove c4
                # Fix weights to sum to 1.0 for the copy
            }
        )
        # Just check that removal is detected as MAJOR
        result = differ.diff(compressor_du, v2)
        major_changes = [c for c in result.changes if c.bump == BumpLevel.MAJOR]
        assert any("c4_oil_pressure" in c.field_path for c in major_changes)


class TestNonBreakingChanges:
    def test_ttl_change_is_minor(self, differ, compressor_du):
        v2 = compressor_du.model_copy(update={"version": "1.1.0", "ttl": "PT5M"})
        result = differ.diff(compressor_du, v2)
        assert not result.has_breaking_changes
        minor = [c for c in result.changes if c.bump == BumpLevel.MINOR]
        assert any(c.field_path == "ttl" for c in minor)

    def test_description_change_is_patch(self, differ, compressor_du):
        v2 = compressor_du.model_copy(
            update={"version": "1.0.1", "description": "Updated description."}
        )
        result = differ.diff(compressor_du, v2)
        assert not result.has_breaking_changes
        patch = [c for c in result.changes if c.bump == BumpLevel.PATCH]
        assert any(c.field_path == "description" for c in patch)

    def test_rationale_change_is_patch(self, differ, compressor_du):
        new_criteria = []
        for c in compressor_du.criteria:
            if c.id == "c1_anomaly_severity":
                new_criteria.append(c.model_copy(
                    update={"rationale": "Updated rationale text for {value}"}
                ))
            else:
                new_criteria.append(c)
        v2 = compressor_du.model_copy(
            update={"version": "1.0.1", "criteria": new_criteria}
        )
        result = differ.diff(compressor_du, v2)
        patch = [c for c in result.changes if c.bump == BumpLevel.PATCH]
        assert any("rationale" in c.field_path for c in patch)


class TestGateResult:
    def test_gate_passes_on_no_breaking_changes(self, differ, compressor_du):
        v2 = compressor_du.model_copy(update={"version": "1.0.1", "ttl": "PT5M"})
        result = differ.diff(compressor_du, v2)
        assert result.to_dict()["gate_result"] == "PASS"

    def test_gate_fails_on_breaking_changes(self, differ, compressor_du):
        v2 = compressor_du.model_copy(
            update={
                "version": "2.0.0",
                "verdict_policy": VerdictPolicy(
                    strategy=VerdictStrategy.WEIGHTED_SUM,
                    proceed_threshold=0.90,
                    hold_threshold=0.60,
                ),
            }
        )
        result = differ.diff(compressor_du, v2)
        assert result.to_dict()["gate_result"] == "FAIL"
