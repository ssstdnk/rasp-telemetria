"""Fake hardware for development on Windows and for tests.

The fake finish sensor is triggered from code (the UI or a test) via ``trigger()``.
"""

import asyncio
import time

from rasp_telemetria.app.hardware import Lamp


class FakeStartLight:
    """Records which lamps are on instead of driving GPIO."""

    def __init__(self) -> None:
        self.lamps: frozenset[Lamp] = frozenset()
        self.closed = False

    def show(self, lamps: frozenset[Lamp]) -> None:
        self.lamps = lamps

    def close(self) -> None:
        self.lamps = frozenset()
        self.closed = True


class FakeFinishSensor:
    """A finish sensor whose crossings are injected with ``trigger()``.

    ``trigger()`` must be called on the asyncio thread (use the UI bridge from Qt).
    """

    def __init__(self) -> None:
        self._edges: asyncio.Queue[int] = asyncio.Queue()

    def trigger(self, timestamp_ns: int | None = None) -> None:
        self._edges.put_nowait(time.monotonic_ns() if timestamp_ns is None else timestamp_ns)

    async def next_edge(self) -> int:
        return await self._edges.get()

    def close(self) -> None:
        pass
