from __future__ import annotations

import asyncio
from typing import Optional

from .models import SensorReading


class EventBus:
    """Cola asíncrona simple para desacoplar sensores productores y consumidor central."""

    def __init__(self, maxsize: int = 1000) -> None:
        self._queue: asyncio.Queue[Optional[SensorReading]] = asyncio.Queue(maxsize=maxsize)

    async def publish(self, reading: SensorReading) -> None:
        await self._queue.put(reading)

    async def get(self) -> Optional[SensorReading]:
        return await self._queue.get()

    def task_done(self) -> None:
        self._queue.task_done()

    async def stop(self) -> None:
        await self._queue.put(None)

    async def join(self) -> None:
        await self._queue.join()
