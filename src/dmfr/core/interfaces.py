"""
dmfr.core.interfaces
--------------------
Abstract base classes defining the DMFR runtime contract.

These interfaces are the DMFS behavioral contract expressed in Python types.
A production DMFR implementation MUST implement every abstract method exactly
as specified in the docstrings.

This is a spec skeleton — all implementations raise NotImplementedError.
The edge gateway production implementation lives in dmfr/engine/.

Architecture (edge gateway, Tier 1):
    EventBusAdapter  ──► DecisionEngine  ──► AuditStore
         │                    │                   │
      MQTT broker      DMFS resolution       NDJSON file
                       algorithm              (dmft-audit)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from dmf.models import DecisionUnit, VerdictRecord


# ── Event bus adapter ─────────────────────────────────────────────────────────

class EventBusAdapter(ABC):
    """
    Abstracts the transport layer between external signal sources and DMFR.
    The edge gateway implementation uses MQTT (asyncio-mqtt).

    Responsibilities:
      - Subscribe to event topics declared in DecisionUnit event_trigger specs
      - Deliver inbound events to the DecisionEngine
      - Publish VerdictEvents after each resolution (for downstream DU chaining)
    """

    @abstractmethod
    async def connect(self) -> None:
        """
        Establish connection to the event bus.
        MUST be idempotent — safe to call if already connected.
        MUST raise EventBusError on connection failure.
        """
        raise NotImplementedError

    @abstractmethod
    async def disconnect(self) -> None:
        """
        Gracefully disconnect from the event bus.
        In-flight messages MUST be allowed to complete before disconnect.
        """
        raise NotImplementedError

    @abstractmethod
    async def subscribe(self, topic: str) -> None:
        """
        Subscribe to an event topic.
        Called by DMFR for each unique event_trigger.source across loaded DUs.

        Args:
            topic: The MQTT topic or event bus topic string.
        """
        raise NotImplementedError

    @abstractmethod
    async def publish_verdict_event(self, record: VerdictRecord) -> None:
        """
        Publish a VerdictEvent after a decision is resolved.
        Downstream DUs with DECISION_VERDICT event_trigger subscribe to these.

        Topic pattern: dmf/verdicts/{decision_id}
        Payload: JSON-serialized VerdictEvent envelope (see DMFS §4 VerdictEvent).
        """
        raise NotImplementedError

    @abstractmethod
    async def messages(self) -> Any:
        """
        Async iterator over inbound event messages.
        Each message must expose .topic (str) and .payload (bytes | str).

        Usage:
            async for message in adapter.messages():
                await engine.handle_event(message.topic, message.payload)
        """
        raise NotImplementedError


# ── Lineage store ─────────────────────────────────────────────────────────────

class LineageStore(ABC):
    """
    Persists LineageRecords per the capture_mode declared in each DU's LineageSpec.

    Edge gateway profile:
      - HASH_ONLY and SUMMARY: stored locally (filesystem)
      - FULL: stored locally; sync to cloud if configured
      - storage_target=cloud: forward to cloud endpoint (async, non-blocking)
    """

    @abstractmethod
    async def record(self, verdict: VerdictRecord, du: DecisionUnit) -> str:
        """
        Persist a lineage record for a verdict.

        Args:
            verdict: The VerdictRecord just produced.
            du:      The Decision Unit that produced it.

        Returns:
            lineage_ref: A UUID string identifying the stored lineage record.

        Behavior by capture_mode (DMFS §3.6):
          FULL      — Store complete input snapshot + all criterion results + verdict.
          SUMMARY   — Store criterion results + verdict (no raw input values).
          HASH_ONLY — Store SHA-256 of serialized inputs + verdict hash only.
        """
        raise NotImplementedError

    @abstractmethod
    async def retrieve(self, lineage_ref: str) -> dict | None:
        """
        Retrieve a lineage record by its reference ID.
        Returns None if the record does not exist or has been pruned.
        """
        raise NotImplementedError

    @abstractmethod
    async def prune(self, dry_run: bool = False) -> int:
        """
        Remove records that have exceeded their retention window.

        Args:
            dry_run: If True, count but do not delete.

        Returns:
            Number of records pruned (or that would be pruned in dry_run mode).
        """
        raise NotImplementedError


# ── Decision Object ───────────────────────────────────────────────────────────

class DecisionObject(ABC):
    """
    Runtime instantiation of a DMFL Decision Unit definition.
    Stateful. Holds activation count, last verdict, and escalation state.

    The DMFR engine creates one DecisionObject per loaded DU.
    Multiple versions of the same DU may co-exist as separate DecisionObjects.
    """

    @property
    @abstractmethod
    def du(self) -> DecisionUnit:
        """The underlying Decision Unit definition. Read-only."""
        raise NotImplementedError

    @property
    @abstractmethod
    def state(self) -> str:
        """
        Current lifecycle state.
        Must be one of: LOADING | ACTIVE | EXECUTING | ESCALATING | ERROR | RETIRED
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def activation_count(self) -> int:
        """Total number of times this DU has been triggered since load."""
        raise NotImplementedError

    @property
    @abstractmethod
    def last_verdict(self) -> VerdictRecord | None:
        """Most recent VerdictRecord produced. None if never activated."""
        raise NotImplementedError

    @abstractmethod
    async def activate(self, context: dict[str, Any]) -> VerdictRecord:
        """
        Activate this Decision Object with a resolved context.

        MUST implement the DMFS resolution algorithm (Steps 1-8) exactly.
        MUST update activation_count and last_verdict on completion.
        MUST transition state to EXECUTING during resolution.
        MUST transition state to ESCALATING if verdict is ESCALATE.
        MUST transition state back to ACTIVE after resolution.
        MUST persist lineage record via LineageStore.
        MUST publish VerdictEvent via EventBusAdapter.

        Args:
            context: Dict of { input_name: resolved_value }

        Returns:
            A fully populated VerdictRecord.
        """
        raise NotImplementedError

    @abstractmethod
    async def retire(self) -> None:
        """
        Transition this Decision Object to RETIRED state.
        MUST allow in-flight activations to complete before retiring.
        MUST unsubscribe from event triggers.
        """
        raise NotImplementedError


# ── Decision Engine ───────────────────────────────────────────────────────────

class DecisionEngine(ABC):
    """
    The DMFR core. Loads Decision Units, manages Decision Objects,
    dispatches inbound events, and coordinates resolution.

    This is the component that implements the DMFR runtime contract.
    """

    @abstractmethod
    async def load(self, du: DecisionUnit) -> DecisionObject:
        """
        Load a Decision Unit definition and instantiate a Decision Object.

        MUST validate the DU against DMFS invariants before instantiation.
        MUST register event_trigger subscriptions via EventBusAdapter.
        MUST support multiple versions of the same DU co-existing.

        Args:
            du: A validated DecisionUnit instance.

        Returns:
            The instantiated and ACTIVE DecisionObject.

        Raises:
            DMFRLoadError: If the DU fails runtime validation.
        """
        raise NotImplementedError

    @abstractmethod
    async def unload(self, du_id: str) -> None:
        """
        Retire and unload all DecisionObjects for a given DU id.
        In-flight executions MUST be allowed to complete.
        """
        raise NotImplementedError

    @abstractmethod
    async def handle_event(self, topic: str, payload: bytes | str) -> None:
        """
        Process an inbound event from the event bus.

        MUST:
          1. Match topic to registered event_trigger subscriptions.
          2. Evaluate the trigger condition against the payload.
          3. Check debounce — skip if within the debounce window.
          4. Build the resolution context from all declared inputs.
          5. Call DecisionObject.activate(context).

        Args:
            topic:   The event bus topic string.
            payload: The raw event payload (JSON bytes or string).
        """
        raise NotImplementedError

    @abstractmethod
    def get_object(self, du_id: str) -> DecisionObject | None:
        """
        Retrieve the active DecisionObject for a DU id.
        Returns None if no object is loaded for this id.
        """
        raise NotImplementedError

    @abstractmethod
    def list_objects(self) -> list[DecisionObject]:
        """Return all currently loaded Decision Objects."""
        raise NotImplementedError


# ── Query interface ───────────────────────────────────────────────────────────

class QueryInterface(ABC):
    """
    HTTP Query API surface — the REST interface described in DMFR Query API docs.
    Edge gateway profile: FastAPI application served on localhost.

    All endpoints are read-only. They do not trigger resolution.
    POST /decisions/{id}/resolve is the one exception — on-demand resolution.
    """

    @abstractmethod
    async def list_decisions(self) -> list[dict]:
        """
        GET /decisions
        List all loaded Decision Objects and their current state.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_decision(self, du_id: str) -> dict | None:
        """
        GET /decisions/{id}
        Get the current state of a specific Decision Object.
        Returns None → 404.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_verdicts(
        self,
        du_id: str,
        limit: int = 50,
        since: str | None = None,
    ) -> list[dict]:
        """
        GET /decisions/{id}/verdicts
        Paginated verdict history for a Decision Unit.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_latest_verdict(self, du_id: str) -> dict | None:
        """
        GET /decisions/{id}/verdicts/latest
        Most recent VerdictRecord. Returns None → 404.
        """
        raise NotImplementedError

    @abstractmethod
    async def resolve_on_demand(
        self, du_id: str, context: dict[str, Any]
    ) -> dict:
        """
        POST /decisions/{id}/resolve
        Submit a context and get an immediate VerdictRecord.
        Does NOT emit a VerdictEvent (dry-run semantics by default).
        """
        raise NotImplementedError

    @abstractmethod
    async def get_graph(self) -> dict:
        """
        GET /graph
        Current Decision Graph topology as adjacency list.
        { "nodes": [...], "edges": [...] }
        """
        raise NotImplementedError


# ── Runtime ───────────────────────────────────────────────────────────────────

class DMFRuntime(ABC):
    """
    Top-level DMFR runtime. Owns the engine, event bus, lineage store,
    and query interface. Entry point for starting and stopping DMFR.

    Edge gateway usage:
        runtime = EdgeGatewayRuntime(config)
        await runtime.start()         # loads DUs, connects MQTT, starts API
        await runtime.run_forever()   # event loop
        await runtime.shutdown()      # graceful stop
    """

    @abstractmethod
    async def start(self) -> None:
        """
        Start the DMFR runtime.

        MUST, in order:
          1. Load all DMFL files from the configured DU directory.
          2. Validate each file (DMFS conformance).
          3. Instantiate Decision Objects via DecisionEngine.
          4. Connect EventBusAdapter.
          5. Subscribe to all required event topics.
          6. Start the QueryInterface HTTP server.

        MUST fail fast on any DMFS validation error.
        MUST log which DUs were loaded successfully.
        """
        raise NotImplementedError

    @abstractmethod
    async def run_forever(self) -> None:
        """
        Enter the main event loop. Blocks until shutdown is requested.
        Processes inbound events and dispatches to DecisionEngine.
        """
        raise NotImplementedError

    @abstractmethod
    async def shutdown(self) -> None:
        """
        Gracefully shut down the runtime.

        MUST, in order:
          1. Stop accepting new events.
          2. Allow in-flight resolutions to complete (with timeout).
          3. Disconnect EventBusAdapter.
          4. Stop the QueryInterface HTTP server.
          5. Flush pending lineage records.
        """
        raise NotImplementedError
