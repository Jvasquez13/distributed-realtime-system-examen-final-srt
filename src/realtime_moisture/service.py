from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Iterable

from .alerting import AlertEngine
from .analytics import SlidingWindowAnalytics
from .database import DatabaseManager
from .event_bus import EventBus
from .models import Sensor, SensorReading


class RealTimeMoistureSystem:
    """Orquesta registro, procesamiento concurrente, persistencia y consultas."""

    def __init__(self, db_path: str | Path) -> None:
        self.db = DatabaseManager(db_path)
        self.db.seed_nodes()
        self.analytics = SlidingWindowAnalytics(window_size=5)
        self.alert_engine = AlertEngine()
        self.event_bus = EventBus(maxsize=5000)
        self._consumer_task: asyncio.Task | None = None

    def load_sensors_from_json(self, file_path: str | Path) -> list[Sensor]:
        with open(file_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        sensors = [Sensor(**item) for item in payload]
        for sensor in sensors:
            self.db.upsert_sensor(sensor)
        return sensors

    def register_sensor(self, sensor: Sensor) -> None:
        self.db.upsert_sensor(sensor)

    async def start(self) -> None:
        if self._consumer_task is None:
            self._consumer_task = asyncio.create_task(self._consume_events())

    async def stop(self) -> None:
        await self.event_bus.stop()
        if self._consumer_task is not None:
            await self._consumer_task
            self._consumer_task = None

    async def ingest(self, reading: SensorReading) -> int:
        reading.validate()
        sensor_row = self.db.get_sensor(reading.sensor_id)
        if sensor_row is None:
            raise KeyError(f"El sensor {reading.sensor_id} no está registrado.")
        analytics_data = self.analytics.update(reading)
        alerts = self.alert_engine.evaluate(reading, sensor_row, analytics_data)
        return self.db.insert_reading_transaction(reading, alerts)

    async def publish_reading(self, reading: SensorReading) -> None:
        reading.validate()
        await self.event_bus.publish(reading)

    async def _consume_events(self) -> None:
        while True:
            reading = await self.event_bus.get()
            if reading is None:
                self.event_bus.task_done()
                break
            try:
                await self.ingest(reading)
            finally:
                self.event_bus.task_done()

    async def process_batch(self, readings: Iterable[SensorReading]) -> None:
        for reading in readings:
            await self.publish_reading(reading)
        await self.event_bus.join()

    def summary(self) -> dict:
        return self.db.get_summary()

    def recent_alerts(self, limit: int = 10) -> list[dict]:
        return [dict(row) for row in self.db.get_recent_alerts(limit=limit)]

    def recent_readings(self, sensor_id: str, limit: int = 10) -> list[dict]:
        return [dict(row) for row in self.db.get_recent_readings(sensor_id, limit=limit)]
