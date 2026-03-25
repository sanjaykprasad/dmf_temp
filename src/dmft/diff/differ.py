"""
dmft.diff.differ
----------------
Compares two versions of a DMFL Decision Unit.
Classifies every change as MAJOR (breaking), MINOR, or PATCH
per the DMFS versioning rules (docs/versioning.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from dmf.loader import load
from dmf.models import DecisionUnit


class BumpLevel(str, Enum):
    MAJOR = "MAJOR"   # breaking
    MINOR = "MINOR"   # non-breaking addition
    PATCH = "PATCH"   # non-breaking fix
    NONE  = "NONE"    # no change


@dataclass
class Change:
    field_path: str
    bump: BumpLevel
    description: str
    v1_value: Any
    v2_value: Any


@dataclass
class DiffResult:
    v1_path: str
    v2_path: str
    v1_version: str
    v2_version: str
    changes: list[Change]

    @property
    def recommended_bump(self) -> BumpLevel:
        if any(c.bump == BumpLevel.MAJOR for c in self.changes):
            return BumpLevel.MAJOR
        if any(c.bump == BumpLevel.MINOR for c in self.changes):
            return BumpLevel.MINOR
        if any(c.bump == BumpLevel.PATCH for c in self.changes):
            return BumpLevel.PATCH
        return BumpLevel.NONE

    @property
    def has_breaking_changes(self) -> bool:
        return any(c.bump == BumpLevel.MAJOR for c in self.changes)

    def to_dict(self) -> dict:
        return {
            "v1": {"path": self.v1_path, "version": self.v1_version},
            "v2": {"path": self.v2_path, "version": self.v2_version},
            "recommended_bump": self.recommended_bump.value,
            "breaking_changes": [
                _change_to_dict(c) for c in self.changes
                if c.bump == BumpLevel.MAJOR
            ],
            "non_breaking_changes": [
                _change_to_dict(c) for c in self.changes
                if c.bump != BumpLevel.MAJOR
            ],
            "gate_result": "FAIL" if self.has_breaking_changes else "PASS",
        }


def _change_to_dict(c: Change) -> dict:
    return {
        "field_path":  c.field_path,
        "bump":        c.bump.value,
        "description": c.description,
        "v1_value":    str(c.v1_value),
        "v2_value":    str(c.v2_value),
    }


class Differ:
    """Compares two DecisionUnit definitions and returns a DiffResult."""

    def diff(self, v1: DecisionUnit, v2: DecisionUnit,
             v1_path: str = "", v2_path: str = "") -> DiffResult:
        changes: list[Change] = []
        self._diff_units(v1, v2, changes)
        return DiffResult(
            v1_path    = v1_path,
            v2_path    = v2_path,
            v1_version = v1.version,
            v2_version = v2.version,
            changes    = changes,
        )

    def _diff_units(
        self, v1: DecisionUnit, v2: DecisionUnit, changes: list[Change]
    ) -> None:

        # ── domain: MAJOR ───────────────────────────────────────────────
        if v1.domain != v2.domain:
            changes.append(Change(
                field_path  = "domain",
                bump        = BumpLevel.MAJOR,
                description = "domain changed",
                v1_value    = v1.domain.value,
                v2_value    = v2.domain.value,
            ))

        # ── description: PATCH ──────────────────────────────────────────
        if v1.description != v2.description:
            changes.append(Change(
                field_path  = "description",
                bump        = BumpLevel.PATCH,
                description = "description updated",
                v1_value    = v1.description,
                v2_value    = v2.description,
            ))

        # ── ttl: MINOR ──────────────────────────────────────────────────
        if v1.ttl != v2.ttl:
            changes.append(Change(
                field_path  = "ttl",
                bump        = BumpLevel.MINOR,
                description = "ttl changed",
                v1_value    = v1.ttl,
                v2_value    = v2.ttl,
            ))

        # ── tags: MINOR ─────────────────────────────────────────────────
        if v1.tags != v2.tags:
            changes.append(Change(
                field_path  = "tags",
                bump        = BumpLevel.MINOR,
                description = "tags changed",
                v1_value    = v1.tags,
                v2_value    = v2.tags,
            ))

        # ── event_trigger: MAJOR if type or condition changed ───────────
        et1, et2 = v1.event_trigger, v2.event_trigger
        if et1.type != et2.type:
            changes.append(Change(
                field_path  = "event_trigger.type",
                bump        = BumpLevel.MAJOR,
                description = "event_trigger type changed",
                v1_value    = et1.type.value,
                v2_value    = et2.type.value,
            ))
        if et1.condition != et2.condition:
            changes.append(Change(
                field_path  = "event_trigger.condition",
                bump        = BumpLevel.MAJOR,
                description = "event_trigger condition changed",
                v1_value    = et1.condition,
                v2_value    = et2.condition,
            ))
        if et1.source != et2.source:
            changes.append(Change(
                field_path  = "event_trigger.source",
                bump        = BumpLevel.MAJOR,
                description = "event_trigger source changed",
                v1_value    = et1.source,
                v2_value    = et2.source,
            ))

        # ── criteria: additions/removals are MAJOR ──────────────────────
        v1_crit = {c.id: c for c in v1.criteria}
        v2_crit = {c.id: c for c in v2.criteria}

        for cid in set(v1_crit) - set(v2_crit):
            changes.append(Change(
                field_path  = f"criteria[{cid}]",
                bump        = BumpLevel.MAJOR,
                description = f"criterion '{cid}' removed",
                v1_value    = cid,
                v2_value    = None,
            ))

        for cid in set(v2_crit) - set(v1_crit):
            changes.append(Change(
                field_path  = f"criteria[{cid}]",
                bump        = BumpLevel.MAJOR,
                description = f"criterion '{cid}' added",
                v1_value    = None,
                v2_value    = cid,
            ))

        for cid in set(v1_crit) & set(v2_crit):
            c1, c2 = v1_crit[cid], v2_crit[cid]

            # weight change > 0.05 → MAJOR; ≤ 0.05 → MINOR
            weight_delta = abs(c1.weight - c2.weight)
            if weight_delta > 0.001:
                bump = BumpLevel.MAJOR if weight_delta > 0.05 else BumpLevel.MINOR
                changes.append(Change(
                    field_path  = f"criteria[{cid}].weight",
                    bump        = bump,
                    description = f"criterion '{cid}' weight changed by {weight_delta:.3f}",
                    v1_value    = c1.weight,
                    v2_value    = c2.weight,
                ))

            # on_fail escalation increase → MAJOR
            _on_fail_rank = {"REDUCE_CONFIDENCE": 0, "HARD_BLOCK": 1, "ESCALATE": 2}
            if _on_fail_rank.get(c1.on_fail, 0) < _on_fail_rank.get(c2.on_fail, 0):
                changes.append(Change(
                    field_path  = f"criteria[{cid}].on_fail",
                    bump        = BumpLevel.MAJOR,
                    description = f"criterion '{cid}' on_fail escalation increased",
                    v1_value    = c1.on_fail,
                    v2_value    = c2.on_fail,
                ))

            # rationale change → PATCH
            if c1.rationale != c2.rationale:
                changes.append(Change(
                    field_path  = f"criteria[{cid}].rationale",
                    bump        = BumpLevel.PATCH,
                    description = f"criterion '{cid}' rationale updated",
                    v1_value    = c1.rationale,
                    v2_value    = c2.rationale,
                ))

            # name change → PATCH
            if c1.name != c2.name:
                changes.append(Change(
                    field_path  = f"criteria[{cid}].name",
                    bump        = BumpLevel.PATCH,
                    description = f"criterion '{cid}' name changed",
                    v1_value    = c1.name,
                    v2_value    = c2.name,
                ))

        # ── verdict_policy thresholds: MAJOR ────────────────────────────
        vp1, vp2 = v1.verdict_policy, v2.verdict_policy
        if abs(vp1.proceed_threshold - vp2.proceed_threshold) > 0.001:
            changes.append(Change(
                field_path  = "verdict_policy.proceed_threshold",
                bump        = BumpLevel.MAJOR,
                description = "proceed_threshold changed",
                v1_value    = vp1.proceed_threshold,
                v2_value    = vp2.proceed_threshold,
            ))
        if abs(vp1.hold_threshold - vp2.hold_threshold) > 0.001:
            changes.append(Change(
                field_path  = "verdict_policy.hold_threshold",
                bump        = BumpLevel.MAJOR,
                description = "hold_threshold changed",
                v1_value    = vp1.hold_threshold,
                v2_value    = vp2.hold_threshold,
            ))
        if set(vp1.abort_conditions) != set(vp2.abort_conditions):
            changes.append(Change(
                field_path  = "verdict_policy.abort_conditions",
                bump        = BumpLevel.MAJOR,
                description = "abort_conditions changed",
                v1_value    = vp1.abort_conditions,
                v2_value    = vp2.abort_conditions,
            ))

        # ── escalation_target: MAJOR ─────────────────────────────────────
        esc1, esc2 = v1.escalation, v2.escalation
        if esc1.escalation_target != esc2.escalation_target:
            changes.append(Change(
                field_path  = "escalation.escalation_target",
                bump        = BumpLevel.MAJOR,
                description = "escalation_target changed",
                v1_value    = esc1.escalation_target,
                v2_value    = esc2.escalation_target,
            ))

        # ── lineage retention: MINOR ─────────────────────────────────────
        if v1.lineage.retention != v2.lineage.retention:
            changes.append(Change(
                field_path  = "lineage.retention",
                bump        = BumpLevel.MINOR,
                description = "lineage.retention changed",
                v1_value    = v1.lineage.retention,
                v2_value    = v2.lineage.retention,
            ))
