"""
dmft.resolve.resolver
---------------------
Implements the DMFS resolution algorithm (Steps 1-8).
This is the normative algorithm — any DMFR runtime must implement
the same logic. This module is the reference implementation.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any

from dmf.models import (
    CriterionResult,
    DecisionUnit,
    EscalationReason,
    OnFail,
    Verdict,
    VerdictRecord,
    VerdictStrategy,
)


class ResolutionError(Exception):
    """Raised when inputs cannot be resolved or expressions cannot be evaluated."""
    pass


class Resolver:
    """
    Stateless resolver. Given a DecisionUnit and a resolved context
    (dict mapping input name → value), runs the full DMFS resolution
    algorithm and returns a VerdictRecord.
    """

    def resolve(
        self,
        du: DecisionUnit,
        context: dict[str, Any],
    ) -> VerdictRecord:
        """
        Run the DMFS resolution algorithm.

        Args:
            du:      Validated DecisionUnit definition.
            context: Dict of { input_name: resolved_value }.
                     For DECISION_VERDICT inputs, value should be
                     { "verdict": "PROCEED", "confidence": 0.91 }.

        Returns:
            A fully populated VerdictRecord.

        Raises:
            ResolutionError: If a required input is missing.
        """

        # ── Step 1: Input resolution ──────────────────────────────────────────
        resolved = self._resolve_inputs(du, context)

        # ── Step 2+3: Criterion evaluation + failure handling ─────────────────
        criteria_results: list[CriterionResult] = []
        hard_block_flag       = False
        hard_blocked_by: str | None = None
        criteria_escalation_flag = False

        for criterion in du.criteria:
            value = resolved[criterion.input_ref]
            passed = self._evaluate_expression(criterion.expression, value)

            if passed:
                contribution = criterion.weight
            else:
                if criterion.on_fail == OnFail.HARD_BLOCK:
                    hard_block_flag   = True
                    hard_blocked_by   = criterion.id
                    contribution      = 0.0
                elif criterion.on_fail == OnFail.ESCALATE:
                    criteria_escalation_flag = True
                    contribution             = 0.0
                else:  # REDUCE_CONFIDENCE
                    contribution = 0.0

            rationale = self._populate_rationale(criterion.rationale, value)

            criteria_results.append(CriterionResult(
                criterion_id  = criterion.id,
                name          = criterion.name,
                passed        = passed,
                input_value   = value,
                contribution  = contribution,
                rationale     = rationale,
            ))

            # Short-circuit on HARD_BLOCK
            if hard_block_flag:
                # Remaining criteria get zero contribution
                for remaining in du.criteria[len(criteria_results):]:
                    rem_value = resolved.get(remaining.input_ref, None)
                    criteria_results.append(CriterionResult(
                        criterion_id = remaining.id,
                        name         = remaining.name,
                        passed       = False,
                        input_value  = rem_value,
                        contribution = 0.0,
                        rationale    = self._populate_rationale(
                            remaining.rationale, rem_value
                        ),
                    ))
                break

        # ── Step 4: Confidence computation ────────────────────────────────────
        if hard_block_flag:
            confidence = 0.0
        else:
            confidence = sum(r.contribution for r in criteria_results)
            confidence = round(min(max(confidence, 0.0), 1.0), 6)

        # ── Step 5: Verdict determination ─────────────────────────────────────
        vp = du.verdict_policy

        # Check abort conditions
        failed_criteria = {r.criterion_id for r in criteria_results if not r.passed}
        abort_triggered = any(
            cid in failed_criteria for cid in vp.abort_conditions
        ) and hard_block_flag

        if abort_triggered:
            verdict = Verdict.ABORT
        elif confidence >= vp.proceed_threshold:
            verdict = Verdict.PROCEED
        elif confidence >= vp.hold_threshold:
            verdict = Verdict.HOLD
        else:
            verdict = Verdict.ESCALATE

        # ── Step 6: Escalation override ───────────────────────────────────────
        escalation_triggered = False
        escalation_reason    = EscalationReason.NONE
        esc                  = du.escalation

        if verdict != Verdict.ABORT:
            # Threshold escalation
            if (
                esc.threshold_escalation.enabled
                and esc.threshold_escalation.below is not None
                and confidence < esc.threshold_escalation.below
            ):
                verdict              = Verdict.ESCALATE
                escalation_triggered = True
                escalation_reason    = EscalationReason.THRESHOLD

            # Criteria escalation (takes precedence over threshold for reason)
            if esc.criteria_escalation.enabled and criteria_escalation_flag:
                verdict              = Verdict.ESCALATE
                escalation_triggered = True
                escalation_reason    = EscalationReason.CRITERIA

        # ── Step 7: VerdictRecord construction ────────────────────────────────
        now       = datetime.now(tz=timezone.utc)
        ttl_delta = self._parse_duration(du.ttl)
        expires   = now + ttl_delta

        composite_rationale = self._build_composite_rationale(
            criteria_results, verdict, confidence
        )

        context_hash = hashlib.sha256(
            json.dumps(
                {k: str(v) for k, v in sorted(resolved.items())},
                sort_keys=True,
            ).encode()
        ).hexdigest()

        return VerdictRecord(
            decision_id          = du.id,
            decision_version     = du.version,
            verdict              = verdict,
            confidence           = confidence,
            rationale            = composite_rationale,
            criteria_results     = criteria_results,
            escalation_triggered = escalation_triggered,
            escalation_reason    = escalation_reason,
            hard_blocked_by      = hard_blocked_by,
            timestamp            = now.isoformat(),
            ttl_expires_at       = expires.isoformat(),
            lineage_ref          = str(uuid.uuid4()),
            context_hash         = context_hash,
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _resolve_inputs(
        self, du: DecisionUnit, context: dict[str, Any]
    ) -> dict[str, Any]:
        """Bind context values to declared inputs. Raise on missing."""
        resolved: dict[str, Any] = {}
        for inp in du.inputs:
            if inp.name not in context:
                raise ResolutionError(
                    f"Required input '{inp.name}' not found in context. "
                    f"Available keys: {list(context.keys())}"
                )
            value = context[inp.name]
            # For DECISION_VERDICT inputs, extract the verdict string
            if isinstance(value, dict) and "verdict" in value:
                resolved[inp.name] = value
            else:
                # Attempt numeric coercion for numeric units
                if inp.unit and inp.unit not in ("", "bool", "string"):
                    try:
                        value = float(value)
                    except (TypeError, ValueError):
                        pass
                resolved[inp.name] = value
        return resolved

    def _evaluate_expression(self, expression: str, value: Any) -> bool:
        """
        Evaluate a DMFL v0.1 expression string against a resolved value.

        Supported patterns:
          value >= 85.0        numeric comparison
          value <= 95.0
          value > 0
          value < 10
          value == 'CRITICAL'  string equality
          value == 'PROCEED'   verdict check
          value == true        boolean

        DMFL-EL (v0.2) will replace this with a formal grammar.
        """
        expr = expression.strip()

        # Evaluate in a minimal, safe namespace
        eval_context = {"value": value}

        # Normalise string literals: 'PROCEED' → "PROCEED"
        expr_normalised = expr.replace("'", '"')

        # Handle boolean literals
        expr_normalised = (
            expr_normalised
            .replace("true", "True")
            .replace("false", "False")
        )

        # Handle AND/OR
        expr_normalised = (
            expr_normalised
            .replace(" AND ", " and ")
            .replace(" OR ",  " or ")
        )

        try:
            result = eval(expr_normalised, {"__builtins__": {}}, eval_context)  # noqa: S307
            return bool(result)
        except Exception as exc:
            raise ResolutionError(
                f"Failed to evaluate expression '{expression}' "
                f"with value={value!r}: {exc}"
            ) from exc

    def _populate_rationale(self, template: str, value: Any) -> str:
        """Substitute {value} tokens in a rationale template."""
        if value is None:
            return template
        try:
            formatted = f"{value:.4g}" if isinstance(value, float) else str(value)
            return template.replace("{value}", formatted)
        except Exception:
            return template

    def _build_composite_rationale(
        self,
        results: list[CriterionResult],
        verdict: Verdict,
        confidence: float,
    ) -> str:
        passing  = [r for r in results if r.passed]
        failing  = [r for r in results if not r.passed]
        parts    = [f"Verdict: {verdict.value} (confidence: {confidence:.2f})."]
        if passing:
            parts.append(
                "Passing: " + "; ".join(r.rationale for r in passing) + "."
            )
        if failing:
            parts.append(
                "Failing: " + "; ".join(r.rationale for r in failing) + "."
            )
        return " ".join(parts)

    def _parse_duration(self, duration: str) -> timedelta:
        """
        Parse ISO 8601 duration string to timedelta.
        Supports PT#S, PT#M, PT#H, P#D patterns used in DMF.
        """
        import re
        pattern = re.compile(
            r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?"
        )
        m = pattern.match(duration)
        if not m:
            return timedelta(minutes=5)  # safe default

        days    = int(m.group(1) or 0)
        hours   = int(m.group(2) or 0)
        minutes = int(m.group(3) or 0)
        seconds = float(m.group(4) or 0)
        return timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)
