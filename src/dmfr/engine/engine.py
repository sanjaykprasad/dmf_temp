"""
dmfr.engine.engine
------------------
Concrete DecisionEngine and DecisionObject for the edge gateway profile.

Implements the DMFR spec interfaces from dmfr.core.interfaces.
Uses the dmft Resolver for the resolution algorithm — single source of truth
for the DMFS algorithm across both DMFT (local testing) and DMFR (production).
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any

from dmf.models import DecisionUnit, VerdictRecord
from dmfr.core.interfaces import (
    DecisionEngine,
    DecisionObject,
    EventBusAdapter,
    LineageStore,
)
from dmft.resolve.resolver import ResolutionError, Resolver

logger = logging.getLogger("dmfr.engine")


# ── Debounce tracker ──────────────────────────────────────────────────────────

class DebounceTracker:
    """Tracks last activation time per DU to enforce debounce windows."""

    def __init__(self) -> None:
        self._last: dict[str, datetime] = {}

    def is_debounced(self, du_id: str, debounce_seconds: float) -> bool:
        now = datetime.now(tz=timezone.utc)
        last = self._last.get(du_id)
        if last is None:
            return False
        elapsed = (now - last).total_seconds()
        return elapsed < debounce_seconds

    def mark(self, du_id: str) -> None:
        self._last[du_id] = datetime.now(tz=timezone.utc)


# ── DecisionObject implementation ─────────────────────────────────────────────

class EdgeDecisionObject(DecisionObject):
    """
    Edge gateway Decision Object.
    Wraps a validated DecisionUnit and tracks runtime state.
    """

    def __init__(
        self,
        du: DecisionUnit,
        resolver: Resolver,
        event_bus: EventBusAdapter,
        lineage_store: LineageStore,
    ) -> None:
        self._du             = du
        self._resolver       = resolver
        self._event_bus      = event_bus
        self._lineage_store  = lineage_store
        self._state          = "LOADING"
        self._activation_count = 0
        self._last_verdict: VerdictRecord | None = None
        self._lock           = asyncio.Lock()

    @property
    def du(self) -> DecisionUnit:
        return self._du

    @property
    def state(self) -> str:
        return self._state

    @property
    def activation_count(self) -> int:
        return self._activation_count

    @property
    def last_verdict(self) -> VerdictRecord | None:
        return self._last_verdict

    def mark_active(self) -> None:
        self._state = "ACTIVE"
        logger.info("DecisionObject ACTIVE  du=%s  version=%s",
                    self._du.id, self._du.version)

    async def activate(self, context: dict[str, Any]) -> VerdictRecord:
        """
        Run the DMFS resolution algorithm for this Decision Object.
        Thread-safe via asyncio lock — one activation at a time per object.
        """
        async with self._lock:
            self._state = "EXECUTING"
            self._activation_count += 1
            logger.debug("Activating  du=%s  activation=%d",
                         self._du.id, self._activation_count)

            try:
                record = self._resolver.resolve(self._du, context)
            except ResolutionError as exc:
                self._state = "ERROR"
                logger.error("Resolution error  du=%s  error=%s", self._du.id, exc)
                raise

            # Persist lineage
            try:
                lineage_ref = await self._lineage_store.record(record, self._du)
                # Patch lineage_ref into record (resolver generates a placeholder UUID)
                record = record.model_copy(update={"lineage_ref": lineage_ref})
            except Exception as exc:
                logger.warning("Lineage store failed  du=%s  error=%s",
                               self._du.id, exc)

            # Publish VerdictEvent
            try:
                await self._event_bus.publish_verdict_event(record)
            except Exception as exc:
                logger.warning("VerdictEvent publish failed  du=%s  error=%s",
                               self._du.id, exc)

            self._last_verdict = record
            self._state = "ESCALATING" if record.escalation_triggered else "ACTIVE"

            logger.info(
                "Verdict  du=%s  verdict=%s  confidence=%.4f  escalated=%s",
                self._du.id,
                record.verdict.value,
                record.confidence,
                record.escalation_triggered,
            )
            return record

    async def retire(self) -> None:
        logger.info("Retiring DecisionObject  du=%s", self._du.id)
        self._state = "RETIRED"


# ── DecisionEngine implementation ─────────────────────────────────────────────

class EdgeDecisionEngine(DecisionEngine):
    """
    Edge gateway Decision Engine.

    Maintains a registry of DecisionObjects keyed by DU id.
    Dispatches inbound events by matching topics to registered triggers.
    """

    def __init__(
        self,
        event_bus: EventBusAdapter,
        lineage_store: LineageStore,
    ) -> None:
        self._event_bus     = event_bus
        self._lineage_store = lineage_store
        self._resolver      = Resolver()
        self._objects:  dict[str, EdgeDecisionObject] = {}  # du_id → object
        self._topics:   dict[str, list[str]] = {}           # topic → [du_id]
        self._debounce  = DebounceTracker()

    async def load(self, du: DecisionUnit) -> DecisionObject:
        logger.info("Loading DU  id=%s  name=%s", du.id, du.name)

        obj = EdgeDecisionObject(
            du            = du,
            resolver      = self._resolver,
            event_bus     = self._event_bus,
            lineage_store = self._lineage_store,
        )

        # Register event trigger subscription
        et = du.event_trigger
        if et.source:
            topic = self._trigger_topic(du)
            if topic:
                await self._event_bus.subscribe(topic)
                self._topics.setdefault(topic, []).append(du.id)
                logger.debug("Subscribed  topic=%s  du=%s", topic, du.id)

        self._objects[du.id] = obj
        obj.mark_active()
        return obj

    async def unload(self, du_id: str) -> None:
        obj = self._objects.pop(du_id, None)
        if obj:
            await obj.retire()
            # Remove topic mappings for this DU
            for topic, ids in list(self._topics.items()):
                if du_id in ids:
                    ids.remove(du_id)
                    if not ids:
                        del self._topics[topic]

    async def handle_event(self, topic: str, payload: bytes | str) -> None:
        """
        Dispatch an inbound event to all matching Decision Objects.
        Evaluates trigger condition, checks debounce, builds context, activates.
        """
        du_ids = self._topics.get(topic, [])
        if not du_ids:
            logger.debug("No DU registered for topic=%s", topic)
            return

        # Parse payload
        try:
            if isinstance(payload, bytes):
                payload = payload.decode("utf-8")
            event_data = json.loads(payload)
        except Exception as exc:
            logger.warning("Cannot parse event payload  topic=%s  error=%s",
                           topic, exc)
            return

        for du_id in du_ids:
            obj = self._objects.get(du_id)
            if not obj or obj.state == "RETIRED":
                continue

            du = obj.du
            et = du.event_trigger

            # Evaluate trigger condition
            if et.condition:
                try:
                    value = self._extract_trigger_value(event_data, du)
                    if not self._resolver._evaluate_expression(et.condition, value):
                        logger.debug(
                            "Trigger condition not met  du=%s  value=%s  condition=%s",
                            du_id, value, et.condition,
                        )
                        continue
                except Exception as exc:
                    logger.warning(
                        "Trigger condition eval failed  du=%s  error=%s", du_id, exc
                    )
                    continue

            # Check debounce
            debounce_secs = self._parse_debounce(et.debounce)
            if debounce_secs and self._debounce.is_debounced(du_id, debounce_secs):
                logger.debug("Debounced  du=%s", du_id)
                continue

            self._debounce.mark(du_id)

            # Build context from event data
            context = self._build_context(event_data, du)

            # Activate asynchronously (fire and forget with error capture)
            asyncio.create_task(
                self._safe_activate(obj, context),
                name=f"activate-{du_id}",
            )

    async def _safe_activate(
        self, obj: EdgeDecisionObject, context: dict[str, Any]
    ) -> None:
        try:
            await obj.activate(context)
        except Exception as exc:
            logger.error("Activation failed  du=%s  error=%s", obj.du.id, exc)

    def get_object(self, du_id: str) -> DecisionObject | None:
        return self._objects.get(du_id)

    def list_objects(self) -> list[DecisionObject]:
        return list(self._objects.values())

    # ── Private helpers ───────────────────────────────────────────────────────

    def _trigger_topic(self, du: DecisionUnit) -> str | None:
        """
        Derive the MQTT topic for a DU's event_trigger.
        Convention: dmf/signals/{source} for SIGNAL_THRESHOLD
                    dmf/models/{source}   for MODEL_OUTPUT
                    {source}              for EXTERNAL (used as-is)
        """
        from dmf.models import TriggerType
        et = du.event_trigger
        if et.type == TriggerType.SIGNAL_THRESHOLD:
            return f"dmf/signals/{et.source}"
        elif et.type == TriggerType.MODEL_OUTPUT:
            return f"dmf/models/{et.source}"
        elif et.type == TriggerType.EXTERNAL:
            return et.source
        return None

    def _extract_trigger_value(
        self, event_data: dict, du: DecisionUnit
    ) -> Any:
        """
        Extract the value used to evaluate the trigger condition.
        For MODEL_OUTPUT: looks for 'confidence' field.
        For SIGNAL_THRESHOLD: looks for 'value' field.
        Falls back to the raw event_data dict.
        """
        from dmf.models import TriggerType
        et = du.event_trigger
        if et.type == TriggerType.MODEL_OUTPUT:
            return event_data.get("confidence", event_data)
        elif et.type == TriggerType.SIGNAL_THRESHOLD:
            return event_data.get("value", event_data)
        return event_data

    def _build_context(self, event_data: dict, du: DecisionUnit) -> dict[str, Any]:
        """
        Build the resolution context from the inbound event payload.
        Maps input names to values found in event_data.
        Values not found in event_data are left absent (ResolutionError will fire).
        """
        context: dict[str, Any] = {}
        for inp in du.inputs:
            # Try direct key match, then nested field path
            if inp.name in event_data:
                context[inp.name] = event_data[inp.name]
            elif inp.field:
                # Traverse dot-path: "predictions.anomaly_score"
                parts = inp.field.split(".")
                val = event_data
                for part in parts:
                    if isinstance(val, dict):
                        val = val.get(part)
                    else:
                        val = None
                        break
                if val is not None:
                    context[inp.name] = val
        return context

    def _parse_debounce(self, debounce: str | None) -> float | None:
        """Parse ISO 8601 duration to seconds. Returns None if no debounce."""
        if not debounce:
            return None
        import re
        m = re.match(
            r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?",
            debounce,
        )
        if not m:
            return None
        days    = int(m.group(1) or 0)
        hours   = int(m.group(2) or 0)
        minutes = int(m.group(3) or 0)
        seconds = float(m.group(4) or 0)
        return days * 86400 + hours * 3600 + minutes * 60 + seconds
