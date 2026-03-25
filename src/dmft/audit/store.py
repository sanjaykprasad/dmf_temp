"""
dmft.audit.store
----------------
Edge-local audit store. Persists VerdictRecords as newline-delimited JSON
(NDJSON) to a local file. Designed for the edge gateway profile:
low overhead, no external dependencies, append-only writes.

In production DMFR, the runtime writes records here automatically.
dmf-audit reads from this store.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from dmf.models import Verdict, VerdictRecord


DEFAULT_STORE_PATH = Path.home() / ".dmf" / "audit.ndjson"


class AuditStore:
    """
    Append-only NDJSON audit store.
    Each line is a serialized VerdictRecord.
    """

    def __init__(self, path: Path = DEFAULT_STORE_PATH) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, record: VerdictRecord) -> None:
        """Append a VerdictRecord to the store."""
        with self.path.open("a", encoding="utf-8") as f:
            f.write(record.model_dump_json() + "\n")

    def records(self) -> Iterator[VerdictRecord]:
        """Yield all records in the store, oldest first."""
        if not self.path.exists():
            return
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        yield VerdictRecord.model_validate_json(line)
                    except Exception:
                        continue  # Skip corrupted lines

    def query(
        self,
        decision_id:    str | None = None,
        verdict:        Verdict | None = None,
        asset:          str | None = None,
        since:          str | None = None,   # ISO 8601
        until:          str | None = None,   # ISO 8601
        escalated_only: bool = False,
    ) -> list[VerdictRecord]:
        """Filter records by one or more criteria."""
        results = []

        since_dt = _parse_dt(since) if since else None
        until_dt = _parse_dt(until) if until else None

        for record in self.records():
            if decision_id and record.decision_id != decision_id:
                continue
            if verdict and record.verdict != verdict:
                continue
            if escalated_only and not record.escalation_triggered:
                continue
            # asset filter: checked against decision_id prefix convention
            # Full asset filtering requires tag storage in record (v0.2)
            if asset and asset not in record.decision_id:
                continue
            if since_dt:
                rec_dt = _parse_dt(record.timestamp)
                if rec_dt and rec_dt < since_dt:
                    continue
            if until_dt:
                rec_dt = _parse_dt(record.timestamp)
                if rec_dt and rec_dt > until_dt:
                    continue
            results.append(record)

        return results

    def health(
        self,
        decision_id: str | None = None,
        window: str = "P7D",
    ) -> "HealthMetrics":
        """Compute health metrics for a DU over a lookback window."""
        from dmft.audit.store import _parse_duration
        delta = _parse_duration(window)
        cutoff = datetime.now(tz=timezone.utc) - delta

        records = [
            r for r in self.records()
            if (not decision_id or r.decision_id == decision_id)
            and _parse_dt(r.timestamp) is not None
            and _parse_dt(r.timestamp) >= cutoff  # type: ignore[operator]
        ]

        return HealthMetrics.from_records(records, window)


@dataclass
class HealthMetrics:
    window: str
    total_activations: int
    verdict_distribution: dict[str, int]
    escalation_rate: float
    avg_confidence: float
    confidence_p10: float
    confidence_p50: float
    confidence_p90: float
    hard_block_count: int

    @classmethod
    def from_records(cls, records: list[VerdictRecord], window: str) -> "HealthMetrics":
        if not records:
            return cls(
                window=window, total_activations=0,
                verdict_distribution={}, escalation_rate=0.0,
                avg_confidence=0.0, confidence_p10=0.0,
                confidence_p50=0.0, confidence_p90=0.0,
                hard_block_count=0,
            )

        dist: dict[str, int] = {}
        for r in records:
            dist[r.verdict.value] = dist.get(r.verdict.value, 0) + 1

        total      = len(records)
        escalated  = sum(1 for r in records if r.escalation_triggered)
        confidences = sorted(r.confidence for r in records)
        avg        = sum(confidences) / total

        def percentile(data: list[float], p: float) -> float:
            idx = int(len(data) * p / 100)
            return data[min(idx, len(data) - 1)]

        return cls(
            window                = window,
            total_activations     = total,
            verdict_distribution  = dist,
            escalation_rate       = escalated / total,
            avg_confidence        = round(avg, 4),
            confidence_p10        = round(percentile(confidences, 10), 4),
            confidence_p50        = round(percentile(confidences, 50), 4),
            confidence_p90        = round(percentile(confidences, 90), 4),
            hard_block_count      = sum(1 for r in records if r.hard_blocked_by),
        )

    def to_dict(self) -> dict:
        return {
            "window":               self.window,
            "total_activations":    self.total_activations,
            "verdict_distribution": self.verdict_distribution,
            "escalation_rate":      self.escalation_rate,
            "avg_confidence":       self.avg_confidence,
            "confidence_p10":       self.confidence_p10,
            "confidence_p50":       self.confidence_p50,
            "confidence_p90":       self.confidence_p90,
            "hard_block_count":     self.hard_block_count,
        }


def _parse_dt(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except Exception:
        return None


def _parse_duration(duration: str):  # -> timedelta
    import re
    from datetime import timedelta
    m = re.match(
        r"P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?",
        duration,
    )
    if not m:
        return timedelta(days=7)
    days    = int(m.group(3) or 0) + int(m.group(1) or 0) * 365 + int(m.group(2) or 0) * 30
    hours   = int(m.group(4) or 0)
    minutes = int(m.group(5) or 0)
    return timedelta(days=days, hours=hours, minutes=minutes)
