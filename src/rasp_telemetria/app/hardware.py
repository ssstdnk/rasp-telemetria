"""Hardware ports: the start light and the finish sensor (ADR-0004).

Adapters live in ``infra/gpio/``: a libgpiod one for the Raspberry Pi and a fake one for
development and tests. Callers never touch GPIO directly.
"""

from enum import StrEnum
from typing import Protocol


class Lamp(StrEnum):
    """One controllable section of the start light."""

    RED1 = "red1"
    RED2 = "red2"
    RED3 = "red3"
    GREEN = "green"


class StartLight(Protocol):
    def show(self, lamps: frozenset[Lamp]) -> None:
        """Switch exactly ``lamps`` on and every other lamp off."""
        ...

    def close(self) -> None:
        """Switch everything off and release the hardware."""
        ...


class FinishSensor(Protocol):
    async def next_edge(self) -> int:
        """Wait for the next beam crossing; return its CLOCK_MONOTONIC timestamp in ns."""
        ...

    def close(self) -> None:
        """Release the hardware."""
        ...
