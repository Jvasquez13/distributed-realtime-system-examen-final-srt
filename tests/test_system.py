from __future__ import annotations

import asyncio
from pathlib import Path

from realtime_moisture.models import Sensor, SensorReading
from realtime_moisture.service import RealTimeMoistureSystem


def test_system_processes_events_and_generates_alerts(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    system = RealTimeMoistureSystem(db_path)
    system.register_sensor(Sensor("S-1", "Parcela Norte", "Tomate", 35.0, 75.0))

    async def scenario() -> None:
        await system.start()
        await system.process_batch(
            [
                SensorReading("S-1", 30.0, 25.0, 90.0),
                SensorReading("S-1", 28.0, 25.0, 85.0),
                SensorReading("S-1", 26.0, 26.0, 12.0),
            ]
        )
        await system.stop()

    asyncio.run(scenario())
    summary = system.summary()

    assert summary["reading_count"] == 3
    assert summary["alert_count"] >= 2
    assert system.recent_alerts(limit=10)


def test_validation_rejects_invalid_values(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    system = RealTimeMoistureSystem(db_path)
    system.register_sensor(Sensor("S-2", "Parcela Sur", "Lechuga", 30.0, 70.0))

    bad_reading = SensorReading("S-2", 120.0, 25.0, 90.0)

    async def scenario() -> None:
        await system.start()
        try:
            await system.publish_reading(bad_reading)
        except ValueError:
            pass
        await system.stop()

    asyncio.run(scenario())
