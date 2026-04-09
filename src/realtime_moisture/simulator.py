from __future__ import annotations

import asyncio
import random
from typing import Iterable

from .event_bus import EventBus
from .models import Sensor, SensorReading


class SensorSimulator:
    """Genera lecturas pseudoaleatorias para varios sensores simultáneamente."""

    def __init__(self, event_bus: EventBus, seed: int = 42) -> None:
        self.event_bus = event_bus
        self._rng = random.Random(seed)

    async def run_sensor(self, sensor: Sensor, rounds: int, delay: float) -> None:
        moisture = self._rng.uniform(sensor.min_threshold + 5, sensor.max_threshold - 5)
        for _ in range(rounds):
            moisture += self._rng.uniform(-9, 9)
            moisture = max(0.0, min(100.0, moisture))
            temperature = self._rng.uniform(19.0, 36.0)
            battery = max(2.0, min(100.0, self._rng.uniform(8.0, 100.0)))
            reading = SensorReading(
                sensor_id=sensor.sensor_id,
                moisture=round(moisture, 2),
                temperature=round(temperature, 2),
                battery=round(battery, 2),
                source_node=self._rng.choice(["node-a", "node-b", "node-c"]),
            )
            await self.event_bus.publish(reading)
            await asyncio.sleep(delay)

    async def run_many(self, sensors: Iterable[Sensor], rounds: int = 10, delay: float = 0.02) -> None:
        tasks = [asyncio.create_task(self.run_sensor(sensor, rounds, delay)) for sensor in sensors]
        await asyncio.gather(*tasks)
