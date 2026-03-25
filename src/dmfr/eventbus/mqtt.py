"""
dmfr.eventbus.mqtt
------------------
MQTT event bus adapter for the edge gateway profile.
Uses asyncio-mqtt (paho-mqtt asyncio wrapper).

Topic conventions:
  Inbound signals:      dmf/signals/{signal_id}
  Inbound model output: dmf/models/{model_id}
  Outbound verdicts:    dmf/verdicts/{decision_id}
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, AsyncIterator

from dmf.models import VerdictRecord
from dmfr.core.interfaces import EventBusAdapter

logger = logging.getLogger("dmfr.eventbus.mqtt")


class EventBusError(Exception):
    """Raised on connection or publish failure."""


class MQTTAdapter(EventBusAdapter):
    """
    MQTT event bus adapter.
    Uses asyncio-mqtt for async message handling.
    Designed for a local MQTT broker (Mosquitto) on the edge gateway.
    """

    def __init__(
        self,
        host:      str       = "localhost",
        port:      int       = 1883,
        username:  str | None = None,
        password:  str | None = None,
        client_id: str       = "dmfr-edge-gateway",
        keepalive: int       = 60,
        qos:       int       = 1,
    ) -> None:
        self.host      = host
        self.port      = port
        self.username  = username
        self.password  = password
        self.client_id = client_id
        self.keepalive = keepalive
        self.qos       = qos
        self._client: Any = None
        self._connected   = False
        self._subscriptions: set[str] = set()

    async def connect(self) -> None:
        if self._connected:
            return
        try:
            import asyncio_mqtt as mqtt  # type: ignore
            self._client = mqtt.Client(
                hostname=self.host, port=self.port,
                username=self.username, password=self.password,
                identifier=self.client_id, keepalive=self.keepalive,
            )
            await self._client.__aenter__()
            self._connected = True
            logger.info("MQTT connected  broker=%s:%d", self.host, self.port)
        except ImportError:
            raise EventBusError("asyncio-mqtt not installed. pip install asyncio-mqtt")
        except Exception as exc:
            raise EventBusError(f"MQTT connect failed: {exc}") from exc

    async def disconnect(self) -> None:
        if self._client and self._connected:
            try:
                await self._client.__aexit__(None, None, None)
            except Exception as exc:
                logger.warning("MQTT disconnect error: %s", exc)
            finally:
                self._connected = False

    async def subscribe(self, topic: str) -> None:
        self._subscriptions.add(topic)
        if not self._connected or not self._client:
            return
        try:
            await self._client.subscribe(topic, qos=self.qos)
            logger.debug("Subscribed  topic=%s", topic)
        except Exception as exc:
            raise EventBusError(f"Subscribe failed  topic={topic}: {exc}") from exc

    async def publish_verdict_event(self, record: VerdictRecord) -> None:
        if not self._connected or not self._client:
            logger.warning("Cannot publish VerdictEvent — not connected")
            return
        topic = f"dmf/verdicts/{record.decision_id}"
        payload = json.dumps({
            "decision_id":    record.decision_id,
            "verdict":        record.verdict.value,
            "confidence":     record.confidence,
            "rationale":      record.rationale,
            "lineage_ref":    record.lineage_ref,
            "timestamp":      record.timestamp,
            "ttl_expires_at": record.ttl_expires_at,
        })
        try:
            await self._client.publish(topic, payload, qos=self.qos)
        except Exception as exc:
            logger.warning("VerdictEvent publish failed  topic=%s: %s", topic, exc)

    async def messages(self) -> AsyncIterator[Any]:
        if not self._connected or not self._client:
            raise EventBusError("Not connected.")
        async with self._client.messages() as msgs:
            async for message in msgs:
                yield message


class NullEventBusAdapter(EventBusAdapter):
    """No-op adapter for testing and local dmf-resolve usage."""

    async def connect(self) -> None:
        pass

    async def disconnect(self) -> None:
        pass

    async def subscribe(self, topic: str) -> None:
        logger.debug("NullEventBus: subscribe  topic=%s", topic)

    async def publish_verdict_event(self, record: VerdictRecord) -> None:
        logger.debug("NullEventBus: verdict  du=%s  verdict=%s",
                     record.decision_id, record.verdict.value)

    async def messages(self) -> AsyncIterator[Any]:
        return
        yield
