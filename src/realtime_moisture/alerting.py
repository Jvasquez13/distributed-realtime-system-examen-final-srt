from __future__ import annotations

from datetime import datetime, UTC
from typing import List

from .models import Alert, SensorReading


class AlertEngine:
    """Aplica reglas de negocio para traducir lecturas en alertas accionables."""

    def evaluate(self, reading: SensorReading, sensor_row, analytics: dict) -> List[Alert]:
        alerts: List[Alert] = []
        zone = sensor_row["zone"]
        min_threshold = sensor_row["min_threshold"]
        max_threshold = sensor_row["max_threshold"]

        if reading.moisture < min_threshold:
            alerts.append(
                Alert(
                    sensor_id=reading.sensor_id,
                    zone=zone,
                    level="critica" if reading.moisture < min_threshold - 10 else "media",
                    message=f"Humedad baja en {zone}: {reading.moisture:.1f}% (mínimo esperado {min_threshold:.1f}%).",
                    timestamp=datetime.now(UTC),
                )
            )

        if reading.moisture > max_threshold:
            alerts.append(
                Alert(
                    sensor_id=reading.sensor_id,
                    zone=zone,
                    level="alta",
                    message=f"Exceso de humedad en {zone}: {reading.moisture:.1f}% (máximo esperado {max_threshold:.1f}%).",
                    timestamp=datetime.now(UTC),
                )
            )

        if reading.battery < 15:
            alerts.append(
                Alert(
                    sensor_id=reading.sensor_id,
                    zone=zone,
                    level="media",
                    message=f"Batería baja en sensor {reading.sensor_id}: {reading.battery:.1f}%.",
                    timestamp=datetime.now(UTC),
                )
            )

        if analytics["trend"] == "bajando" and analytics["moving_average"] < min_threshold:
            alerts.append(
                Alert(
                    sensor_id=reading.sensor_id,
                    zone=zone,
                    level="preventiva",
                    message=f"Tendencia descendente persistente en {zone}; media móvil {analytics['moving_average']:.1f}%.",
                    timestamp=datetime.now(UTC),
                )
            )

        return alerts
