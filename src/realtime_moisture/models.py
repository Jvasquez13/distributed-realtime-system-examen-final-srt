from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Optional


@dataclass(slots=True)
class Sensor:
    """Representa un sensor físico o simulado desplegado en una zona."""
    sensor_id: str
    zone: str
    crop_type: str
    min_threshold: float
    max_threshold: float
    enabled: bool = True


@dataclass(slots=True)
class SensorReading:
    """Evento de lectura de humedad recibido por el sistema."""
    sensor_id: str
    moisture: float
    temperature: float
    battery: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    source_node: str = "node-a"

    def validate(self) -> None:
        """Valida rangos razonables para evitar datos corruptos."""
        if not self.sensor_id:
            raise ValueError("sensor_id es obligatorio.")
        if not 0.0 <= self.moisture <= 100.0:
            raise ValueError("moisture debe estar entre 0 y 100.")
        if not -40.0 <= self.temperature <= 85.0:
            raise ValueError("temperature fuera de rango plausible.")
        if not 0.0 <= self.battery <= 100.0:
            raise ValueError("battery debe estar entre 0 y 100.")


@dataclass(slots=True)
class Alert:
    """Alerta generada a partir de una lectura crítica."""
    sensor_id: str
    zone: str
    level: str
    message: str
    reading_id: Optional[int] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
