"""
dmfr.lineage.store
------------------
Edge-local lineage store for the edge gateway profile.

Persists LineageRecords as NDJSON to a local file.
Supports all three capture modes per DMFS §3.6:
  FULL      — complete input snapshot + criterion results + verdict
  SUMMARY   — criterion results + verdict (no raw input values)
  HASH_ONLY — SHA-256 of inputs + verdict hash only

Storage target handling:
  edge-local  — write to local file only
  cloud       — (stub) forward to cloud endpoint
  both        — write locally AND forward to cloud
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dmf.models import (
    CaptureMode,
    DecisionUnit,
    StorageTarget,
    VerdictRecord,
)
from dmfr.core.interfaces import LineageStore

logger = logging.getLogger("dmfr.lineage")

DEFAULT_LINEAGE_PATH = Path.home() / ".dmf" / "lineage.ndjson"


class EdgeLineageStore(LineageStore):
    """
    Edge-local lineage store backed by NDJSON file.
    Append-only writes. Prune by retention window.
    """

    def __init__(self, path: Path = DEFAULT_LINEAGE_PATH) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    async def record(
        self, verdict: VerdictRecord, du: DecisionUnit
    ) -> str:
        """
        Persist a lineage record. Returns the lineage_ref UUID.
        Capture detail is governed by du.lineage.capture_mode.
        """
        ref    = str(uuid.uuid4())
        mode   = du.lineage.capture_mode
        target = du.lineage.storage_target

        entry = self._build_entry(ref, verdict, du, mode)

        # Write locally for edge-local and both
        if target in (StorageTarget.EDGE_LOCAL, StorageTarget.BOTH):
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")

        # Cloud forwarding stub
        if target in (StorageTarget.CLOUD, StorageTarget.BOTH):
            await self._forward_to_cloud(entry)

        logger.debug(
            "Lineage recorded  ref=%s  mode=%s  target=%s",
            ref, mode.value, target.value,
        )
        return ref

    async def retrieve(self, lineage_ref: str) -> dict | None:
        """Find a lineage record by its ref UUID."""
        if not self.path.exists():
            return None
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    if entry.get("id") == lineage_ref:
                        return entry
                except json.JSONDecodeError:
                    continue
        return None

    async def prune(self, dry_run: bool = False) -> int:
        """
        Remove records whose retention window has expired.
        Retention is stored per-record at write time.
        Returns count of pruned (or prunable) records.
        """
        if not self.path.exists():
            return 0

        now     = datetime.now(tz=timezone.utc)
        keep    = []
        pruned  = 0

        with self.path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    expires = entry.get("expires_at")
                    if expires:
                        exp_dt = datetime.fromisoformat(expires)
                        if exp_dt < now:
                            pruned += 1
                            continue
                    keep.append(line)
                except Exception:
                    keep.append(line)  # Never drop unparseable lines

        if not dry_run and pruned > 0:
            with self.path.open("w", encoding="utf-8") as f:
                f.write("\n".join(keep) + ("\n" if keep else ""))

        logger.info("Lineage prune  pruned=%d  dry_run=%s", pruned, dry_run)
        return pruned

    # ── Private helpers ───────────────────────────────────────────────────────

    def _build_entry(
        self,
        ref:     str,
        verdict: VerdictRecord,
        du:      DecisionUnit,
        mode:    CaptureMode,
    ) -> dict:
        """Build a lineage record dict per capture mode."""
        base = {
            "id":               ref,
            "verdict_record_id": verdict.decision_id,
            "decision_id":      verdict.decision_id,
            "decision_version": verdict.decision_version,
            "timestamp":        verdict.timestamp,
            "capture_mode":     mode.value,
            "verdict":          verdict.verdict.value,
            "verdict_hash":     hashlib.sha256(
                f"{verdict.verdict.value}:{verdict.confidence}:{verdict.timestamp}"
                .encode()
            ).hexdigest(),
        }

        # Add retention expiry if configured
        if du.lineage.retention:
            from dmft.resolve.resolver import Resolver
            delta    = Resolver()._parse_duration(du.lineage.retention)
            now      = datetime.now(tz=timezone.utc)
            base["expires_at"] = (now + delta).isoformat()

        if mode == CaptureMode.FULL:
            base["criteria_results"] = [
                {
                    "criterion_id": r.criterion_id,
                    "name":         r.name,
                    "passed":       r.passed,
                    "input_value":  str(r.input_value),
                    "contribution": r.contribution,
                    "rationale":    r.rationale,
                }
                for r in verdict.criteria_results
            ]
            base["confidence"]            = verdict.confidence
            base["escalation_triggered"]  = verdict.escalation_triggered
            base["escalation_reason"]     = verdict.escalation_reason.value
            base["context_hash"]          = verdict.context_hash

        elif mode == CaptureMode.SUMMARY:
            base["criteria_results"] = [
                {
                    "criterion_id": r.criterion_id,
                    "passed":       r.passed,
                    "contribution": r.contribution,
                }
                for r in verdict.criteria_results
            ]
            base["confidence"]       = verdict.confidence
            base["escalation_triggered"] = verdict.escalation_triggered
            base["context_hash"]     = verdict.context_hash

        else:  # HASH_ONLY
            base["context_hash"] = verdict.context_hash

        return base

    async def _forward_to_cloud(self, entry: dict) -> None:
        """
        Forward a lineage record to the cloud endpoint.
        Stub implementation — logs and returns.
        Production implementation: HTTP POST to configured cloud endpoint.
        """
        logger.debug(
            "Cloud lineage forward (stub)  ref=%s", entry.get("id")
        )
