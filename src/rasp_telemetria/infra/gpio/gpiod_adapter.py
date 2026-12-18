"""libgpiod v2 adapters for the start light and the finish sensor (ADR-0004). Linux only.

Edge events carry a kernel ``timestamp_ns`` on CLOCK_MONOTONIC (the libgpiod default event
clock), the same clock as ``time.monotonic_ns()``, so run time = finish edge - green moment.
"""

import asyncio
from collections import deque
from collections.abc import Mapping
from typing import Literal

import gpiod
from gpiod.line import Bias, Clock, Direction, Edge, Value

from rasp_telemetria.app.hardware import Lamp

CONSUMER = "rasp-telemetria"

_EDGES: dict[str, Edge] = {"rising": Edge.RISING, "falling": Edge.FALLING}
_BIASES: dict[str, Bias] = {
    "pull_up": Bias.PULL_UP,
    "pull_down": Bias.PULL_DOWN,
    "disabled": Bias.DISABLED,
}


class GpiodStartLight:
    """Drives one output line per lamp; active = lamp on."""

    def __init__(self, chip: str, pins: Mapping[Lamp, int]) -> None:
        self._pins = dict(pins)
        settings = gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.INACTIVE)
        self._request = gpiod.request_lines(
            chip, config={tuple(self._pins.values()): settings}, consumer=CONSUMER
        )

    def show(self, lamps: frozenset[Lamp]) -> None:
        values: dict[int | str, Value] = {
            pin: Value.ACTIVE if lamp in lamps else Value.INACTIVE
            for lamp, pin in self._pins.items()
        }
        self._request.set_values(values)

    def close(self) -> None:
        self.show(frozenset())
        self._request.release()


class GpiodFinishSensor:
    """Reads beam crossings from one input line with kernel edge timestamps.

    ``next_edge`` must be awaited on the asyncio thread: it watches the request's file
    descriptor with ``loop.add_reader`` instead of blocking.
    """

    def __init__(
        self,
        chip: str,
        pin: int,
        *,
        edge: Literal["rising", "falling"],
        bias: Literal["pull_up", "pull_down", "disabled"],
    ) -> None:
        settings = gpiod.LineSettings(
            direction=Direction.INPUT,
            edge_detection=_EDGES[edge],
            bias=_BIASES[bias],
            event_clock=Clock.MONOTONIC,
        )
        self._request = gpiod.request_lines(chip, config={pin: settings}, consumer=CONSUMER)
        self._pending: deque[int] = deque()

    async def next_edge(self) -> int:
        loop = asyncio.get_running_loop()
        fd = self._request.fd
        while not self._pending:
            readable: asyncio.Future[None] = loop.create_future()

            def _wake(fut: asyncio.Future[None] = readable) -> None:
                if not fut.done():
                    fut.set_result(None)

            loop.add_reader(fd, _wake)
            try:
                await readable
            finally:
                loop.remove_reader(fd)
            self._pending.extend(e.timestamp_ns for e in self._request.read_edge_events())
        return self._pending.popleft()

    def close(self) -> None:
        self._request.release()
