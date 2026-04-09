from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .service import RealTimeMoistureSystem
from .simulator import SensorSimulator


async def _run_demo(project_root: Path, rounds: int, delay: float) -> None:
    db_path = project_root / "data" / "moisture_runtime.db"
    sensors_file = project_root / "data" / "sensors.json"
    system = RealTimeMoistureSystem(db_path)
    sensors = system.load_sensors_from_json(sensors_file)
    await system.start()

    simulator = SensorSimulator(system.event_bus, seed=91)
    await simulator.run_many(sensors, rounds=rounds, delay=delay)
    await system.event_bus.join()
    await system.stop()

    print("\nResumen del sistema")
    print("-" * 50)
    for key, value in system.summary().items():
        print(f"{key:>18}: {value}")
    print("\nAlertas recientes")
    print("-" * 50)
    for alert in system.recent_alerts(limit=5):
        print(f"[{alert['level'].upper()}] {alert['message']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo del sistema de humedad de la tierra en tiempo real.")
    parser.add_argument("--project-root", default=str(Path(__file__).resolve().parents[2]))
    parser.add_argument("--rounds", type=int, default=12)
    parser.add_argument("--delay", type=float, default=0.01)
    args = parser.parse_args()
    asyncio.run(_run_demo(Path(args.project_root), args.rounds, args.delay))


if __name__ == "__main__":
    main()
