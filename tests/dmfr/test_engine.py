"""
Tests for the DMFR engine components.

Uses NullEventBusAdapter and a mock LineageStore so tests
run without an MQTT broker or filesystem.
"""

from __future__ import annotations

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from dmf.models import Verdict, VerdictRecord
from dmfr.core.interfaces import LineageStore, EventBusAdapter


# ── Minimal test doubles ──────────────────────────────────────────────────────

class MockLineageStore(LineageStore):
    def __init__(self):
        self.records_written: list = []

    async def record(self, verdict: VerdictRecord, du) -> str:
        self.records_written.append(verdict)
        return "mock-lineage-ref"

    async def retrieve(self, lineage_ref: str):
        return None

    async def prune(self, dry_run: bool = False) -> int:
        return 0


class MockEventBus(EventBusAdapter):
    def __init__(self):
        self.published: list[VerdictRecord] = []
        self.subscribed: list[str] = []

    async def connect(self): pass
    async def disconnect(self): pass

    async def subscribe(self, topic: str) -> None:
        self.subscribed.append(topic)

    async def publish_verdict_event(self, record: VerdictRecord) -> None:
        self.published.append(record)

    async def messages(self):
        return
        yield


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_lineage():
    return MockLineageStore()


@pytest.fixture
def mock_event_bus():
    return MockEventBus()


@pytest.fixture
def engine(mock_lineage, mock_event_bus):
    from dmfr.engine.engine import EdgeDecisionEngine
    return EdgeDecisionEngine(
        event_bus     = mock_event_bus,
        lineage_store = mock_lineage,
    )


# ── DecisionEngine tests ──────────────────────────────────────────────────────

class TestDecisionEngineLoad:

    @pytest.mark.asyncio
    async def test_load_creates_active_object(
        self, engine, compressor_du
    ):
        obj = await engine.load(compressor_du)
        assert obj is not None
        assert obj.state == "ACTIVE"

    @pytest.mark.asyncio
    async def test_load_registers_object(
        self, engine, compressor_du
    ):
        await engine.load(compressor_du)
        retrieved = engine.get_object(compressor_du.id)
        assert retrieved is not None
        assert retrieved.du.id == compressor_du.id

    @pytest.mark.asyncio
    async def test_load_subscribes_to_topic(
        self, engine, mock_event_bus, compressor_du
    ):
        await engine.load(compressor_du)
        # Should have subscribed to the model output topic
        assert any(
            "compressor-health" in t for t in mock_event_bus.subscribed
        )

    @pytest.mark.asyncio
    async def test_list_objects_returns_all_loaded(
        self, engine, compressor_du
    ):
        await engine.load(compressor_du)
        objects = engine.list_objects()
        assert len(objects) == 1
        assert objects[0].du.id == compressor_du.id

    @pytest.mark.asyncio
    async def test_unload_removes_object(
        self, engine, compressor_du
    ):
        await engine.load(compressor_du)
        await engine.unload(compressor_du.id)
        assert engine.get_object(compressor_du.id) is None

    @pytest.mark.asyncio
    async def test_unload_retires_object(
        self, engine, compressor_du
    ):
        obj = await engine.load(compressor_du)
        await engine.unload(compressor_du.id)
        assert obj.state == "RETIRED"


class TestDecisionObjectActivation:

    @pytest.mark.asyncio
    async def test_activate_nominal_returns_proceed(
        self, engine, compressor_du, nominal_context
    ):
        obj = await engine.load(compressor_du)
        record = await obj.activate(nominal_context)
        assert record.verdict == Verdict.PROCEED

    @pytest.mark.asyncio
    async def test_activate_increments_count(
        self, engine, compressor_du, nominal_context
    ):
        obj = await engine.load(compressor_du)
        assert obj.activation_count == 0
        await obj.activate(nominal_context)
        assert obj.activation_count == 1

    @pytest.mark.asyncio
    async def test_activate_sets_last_verdict(
        self, engine, compressor_du, nominal_context
    ):
        obj = await engine.load(compressor_du)
        record = await obj.activate(nominal_context)
        assert obj.last_verdict is not None
        assert obj.last_verdict.verdict == record.verdict

    @pytest.mark.asyncio
    async def test_activate_writes_lineage(
        self, engine, mock_lineage, compressor_du, nominal_context
    ):
        obj = await engine.load(compressor_du)
        await obj.activate(nominal_context)
        assert len(mock_lineage.records_written) == 1

    @pytest.mark.asyncio
    async def test_activate_publishes_verdict_event(
        self, engine, mock_event_bus, compressor_du, nominal_context
    ):
        obj = await engine.load(compressor_du)
        await obj.activate(nominal_context)
        assert len(mock_event_bus.published) == 1
        assert mock_event_bus.published[0].verdict == Verdict.PROCEED

    @pytest.mark.asyncio
    async def test_activate_hard_block_returns_abort(
        self, engine, compressor_du, hard_block_context
    ):
        obj = await engine.load(compressor_du)
        record = await obj.activate(hard_block_context)
        assert record.verdict == Verdict.ABORT

    @pytest.mark.asyncio
    async def test_activate_low_confidence_returns_escalate(
        self, engine, compressor_du, low_confidence_context
    ):
        obj = await engine.load(compressor_du)
        record = await obj.activate(low_confidence_context)
        assert record.verdict == Verdict.ESCALATE

    @pytest.mark.asyncio
    async def test_state_returns_to_active_after_activation(
        self, engine, compressor_du, nominal_context
    ):
        obj = await engine.load(compressor_du)
        await obj.activate(nominal_context)
        assert obj.state == "ACTIVE"

    @pytest.mark.asyncio
    async def test_concurrent_activations_are_serialized(
        self, engine, compressor_du, nominal_context
    ):
        """Multiple concurrent activations must not produce race conditions."""
        obj = await engine.load(compressor_du)
        tasks = [
            asyncio.create_task(obj.activate(nominal_context))
            for _ in range(5)
        ]
        records = await asyncio.gather(*tasks)
        assert len(records) == 5
        assert obj.activation_count == 5
        # All should be PROCEED with identical confidence
        assert all(r.verdict == Verdict.PROCEED for r in records)


class TestEventDispatching:

    @pytest.mark.asyncio
    async def test_handle_event_activates_matching_du(
        self, engine, mock_event_bus, compressor_du
    ):
        """An event matching the DU's trigger topic should produce a VerdictEvent."""
        import json
        await engine.load(compressor_du)

        # Build a model output event payload that meets the trigger condition
        payload = json.dumps({
            "confidence":     0.85,
            "anomaly_score":  0.87,
            "bearing_temp_c": 88.3,
            "vibration_rms":  9.2,
            "oil_pressure_bar": 2.1,
        })

        # Determine the topic the engine registered for this DU
        topic = next(iter(mock_event_bus.subscribed), None)
        assert topic is not None

        await engine.handle_event(topic, payload)
        # Give the async task time to complete
        await asyncio.sleep(0.05)

        # A VerdictEvent should have been published
        assert len(mock_event_bus.published) >= 1

    @pytest.mark.asyncio
    async def test_handle_event_unknown_topic_is_ignored(
        self, engine, mock_event_bus, compressor_du
    ):
        """Events for unknown topics produce no activations."""
        await engine.load(compressor_du)
        await engine.handle_event("unknown/topic/xyz", b'{"value": 1.0}')
        await asyncio.sleep(0.05)
        assert len(mock_event_bus.published) == 0
