"""Time source ports. Inject these instead of calling datetime.now() / time.*() in domain/app.

- ``Clock`` gives wall-clock UTC time, used only for record timestamps.
- ``MonotonicClock`` gives CLOCK_MONOTONIC nanoseconds, the only clock used for run durations
  (the same clock gpiod stamps edge events with, ADR-0004).
"""

import time
from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """Return the current time as a timezone-aware UTC datetime."""
        ...


class MonotonicClock(Protocol):
    def now_ns(self) -> int:
        """Return CLOCK_MONOTONIC time in integer nanoseconds."""
        ...


class SystemClock:
    """Clock backed by the system wall-clock time."""

    def now(self) -> datetime:
        return datetime.now(UTC)


class SystemMonotonicClock:
    """MonotonicClock backed by ``time.monotonic_ns()`` (CLOCK_MONOTONIC on Linux)."""

    def now_ns(self) -> int:
        return time.monotonic_ns()
