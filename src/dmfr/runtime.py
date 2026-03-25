"""
dmfr.runtime
------------
EdgeGatewayRuntime — top-level DMFR runtime for the edge gateway profile.

Usage:
    config  = RuntimeConfig(du_directory=Path("/etc/dmf/decisions"))
    runtime = EdgeGatewayRuntime(config)
    await runtime.start()
    await runtime.run_forever()
"""

from __future__ import annotations

import asyncio
import logging
import signal
from dataclasses import dataclass
from pathlib import Path

from dmf.loader import load_directory
from dmfr.core.interfaces import DMFRuntime
from dmfr.engine.engine import EdgeDecisionEngine
from dmfr.eventbus.mqtt import MQTTAdapter, NullEventBusAdapter
from dmfr.lineage.store import EdgeLineageStore

logger = logging.getLogger("dmfr.runtime")


@dataclass
class RuntimeConfig:
    du_directory:     Path       = Path("/etc/dmf/decisions")
    mqtt_host:        str        = "localhost"
    mqtt_port:        int        = 1883
    mqtt_username:    str | None = None
    mqtt_password:    str | None = None
    use_mqtt:         bool       = True
    api_host:         str        = "127.0.0.1"
    api_port:         int        = 8765
    lineage_path:     Path       = Path.home() / ".dmf" / "lineage.ndjson"
    log_level:        str        = "INFO"
    shutdown_timeout: float      = 10.0


class EdgeGatewayRuntime(DMFRuntime):
    """Edge gateway DMFR runtime."""

    def __init__(self, config: RuntimeConfig) -> None:
        self.config   = config
        self._engine: EdgeDecisionEngine | None = None
        self._server  = None
        self._running = False
        logging.basicConfig(
            level  = getattr(logging, config.log_level.upper(), logging.INFO),
            format = "%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        )

    async def start(self) -> None:
        logger.info("DMFR starting  profile=edge-gateway")

        event_bus = (
            MQTTAdapter(
                host=self.config.mqtt_host, port=self.config.mqtt_port,
                username=self.config.mqtt_username, password=self.config.mqtt_password,
            )
            if self.config.use_mqtt
            else NullEventBusAdapter()
        )

        lineage_store = EdgeLineageStore(path=self.config.lineage_path)
        self._engine  = EdgeDecisionEngine(event_bus=event_bus, lineage_store=lineage_store)

        # Load and instantiate Decision Units
        units: dict = {}
        if self.config.du_directory.exists():
            units = load_directory(self.config.du_directory)
            logger.info("Found %d Decision Unit(s)", len(units))

        for path_str, du in units.items():
            await self._engine.load(du)
            logger.info("Loaded  du=%s  name=%s", du.id, du.name)

        # Connect event bus
        try:
            await event_bus.connect()
        except Exception as exc:
            logger.error("Event bus connect failed: %s", exc)
            if self.config.use_mqtt:
                raise

        # Start Query API
        try:
            import uvicorn                       # type: ignore
            from dmfr.query.api import build_app
            self._server = uvicorn.Server(uvicorn.Config(
                build_app(self._engine),
                host=self.config.api_host,
                port=self.config.api_port,
                log_level="warning",
            ))
            logger.info("Query API  http://%s:%d", self.config.api_host, self.config.api_port)
        except ImportError:
            logger.warning("uvicorn not installed — Query API disabled")

        self._running = True
        logger.info("DMFR started  loaded=%d", len(units))

    async def run_forever(self) -> None:
        if not self._engine:
            raise RuntimeError("Call start() first")
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self.shutdown()))
        tasks = []
        if self.config.use_mqtt:
            tasks.append(asyncio.create_task(self._mqtt_loop(), name="mqtt-loop"))
        if self._server:
            tasks.append(asyncio.create_task(self._server.serve(), name="query-api"))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def shutdown(self) -> None:
        logger.info("DMFR shutdown")
        self._running = False
        if self._server:
            self._server.should_exit = True
        await asyncio.sleep(1.0)
        if self._engine:
            try:
                await self._engine._event_bus.disconnect()  # type: ignore[attr-defined]
            except Exception as exc:
                logger.warning("Disconnect error: %s", exc)
        logger.info("DMFR stopped")

    async def _mqtt_loop(self) -> None:
        if not self._engine:
            return
        try:
            event_bus = self._engine._event_bus  # type: ignore[attr-defined]
            async for message in event_bus.messages():
                if not self._running:
                    break
                await self._engine.handle_event(str(message.topic), message.payload)
        except Exception as exc:
            if self._running:
                logger.error("MQTT loop error: %s", exc)
