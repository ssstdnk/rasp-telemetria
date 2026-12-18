"""The bridge runs a coroutine on the asyncio thread and delivers the result on the Qt thread."""

import asyncio
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QGuiApplication

from rasp_telemetria.ui.bridge import AsyncioThread, Bridge


@pytest.fixture
def worker() -> Iterator[AsyncioThread]:
    thread = AsyncioThread()
    thread.start()
    yield thread
    thread.stop()


def _wait_for(condition: list[Any], timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition and time.monotonic() < deadline:
        QCoreApplication.processEvents()
        time.sleep(0.01)


def test_round_trip_result_arrives_on_qt_thread(
    qt_app: QGuiApplication, worker: AsyncioThread
) -> None:
    bridge = Bridge(worker)
    calls: list[tuple[Any, BaseException | None, str]] = []

    async def compute() -> str:
        await asyncio.sleep(0)
        return threading.current_thread().name

    bridge.submit(compute(), lambda r, e: calls.append((r, e, threading.current_thread().name)))
    _wait_for(calls)

    assert calls == [("asyncio", None, threading.main_thread().name)]


def test_errors_are_delivered_to_the_callback(
    qt_app: QGuiApplication, worker: AsyncioThread
) -> None:
    bridge = Bridge(worker)
    calls: list[BaseException | None] = []

    async def fail() -> None:
        raise ValueError("boom")

    bridge.submit(fail(), lambda _r, e: calls.append(e))
    _wait_for(calls)

    assert isinstance(calls[0], ValueError)


def test_stop_cancels_pending_tasks(worker: AsyncioThread) -> None:
    started = threading.Event()

    async def forever() -> None:
        started.set()
        await asyncio.Event().wait()

    worker.submit(forever())
    assert started.wait(5)

    worker.stop()

    assert not worker.loop.is_running()
