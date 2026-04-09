from __future__ import annotations

from collections import deque
from typing import Deque, Dict, Iterable

from .models import SensorReading


class SlidingWindowAnalytics:
    """
    Mantiene ventanas deslizantes por sensor para calcular tendencias
    y medias móviles sin recorrer todos los datos persistidos.
    """

    def __init__(self, window_size: int = 5) -> None:
        if window_size <= 0:
            raise ValueError("window_size debe ser mayor que cero.")
        self.window_size = window_size
        self._windows: Dict[str, Deque[float]] = {}

    def update(self, reading: SensorReading) -> dict:
        window = self._windows.setdefault(reading.sensor_id, deque(maxlen=self.window_size))
        before = list(window)
        window.append(reading.moisture)
        avg = round(sum(window) / len(window), 2)
        trend = self._calculate_trend(before, list(window))
        return {"moving_average": avg, "trend": trend, "samples": len(window)}

    @staticmethod
    def _calculate_trend(before: Iterable[float], after: Iterable[float]) -> str:
        before = list(before)
        after = list(after)
        if len(after) < 2:
            return "estable"
        delta = after[-1] - after[0]
        if delta >= 5:
            return "subiendo"
        if delta <= -5:
            return "bajando"
        return "estable"
