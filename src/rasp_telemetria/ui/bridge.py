"""The only place Qt and asyncio meet (ADR-0003).

- ``AsyncioThread`` owns an asyncio event loop running on a background thread. Use cases, the
  bot, the DB and GPIO all run there.
- ``Bridge`` lets Qt-thread code submit coroutines to that loop and get the result back on the
  Qt thread through a queued signal.

Rules: never touch Qt objects from the asyncio thread; never block the asyncio loop.
"""

import asyncio
import logging
import threading
from collections.abc import Callable, Coroutine
from concurrent.futures import Future
from typing import Any

from PySide6.QtCore import QObject, Qt, Signal, Slot

logger = logging.getLogger(__name__)

type ResultCallback = Callable[[Any, BaseException | None], None]


class AsyncioThread:
    """An asyncio event loop running forever on a daemon thread."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, name="asyncio", daemon=True)

    def _run(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
        self.loop.close()

    def start(self) -> None:
        self._thread.start()

    def submit[T](self, coro: Coroutine[Any, Any, T]) -> Future[T]:
        """Schedule ``coro`` on the loop from any thread."""
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def stop(self, timeout: float = 5.0) -> None:
        """Cancel pending tasks, stop the loop and join the thread."""
        if not self._thread.is_alive():
            return

        async def _cancel_all() -> None:
            current = asyncio.current_task()
            tasks = [t for t in asyncio.all_tasks() if t is not current]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

        try:
            self.submit(_cancel_all()).result(timeout)
        finally:
            self.loop.call_soon_threadsafe(self.loop.stop)
            self._thread.join(timeout)


class Bridge(QObject):
    """Submits coroutines from the Qt thread and delivers results back on the Qt thread."""

    _finished = Signal(object, object, object)  # callback, result, error

    def __init__(self, worker: AsyncioThread, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker = worker
        self._finished.connect(self._deliver, Qt.ConnectionType.QueuedConnection)

    def submit(self, coro: Coroutine[Any, Any, Any], on_done: ResultCallback | None = None) -> None:
        """Run ``coro`` on the asyncio thread; call ``on_done(result, error)`` on the Qt thread."""
        future = self._worker.submit(coro)

        def _done(f: Future[Any]) -> None:
            error = f.exception()
            if error is not None and on_done is None:
                logger.error("Background task failed", exc_info=error)
            if on_done is not None:
                result = None if error is not None else f.result()
                self._finished.emit(on_done, result, error)

        future.add_done_callback(_done)

    @Slot(object, object, object)
    def _deliver(self, callback: ResultCallback, result: Any, error: BaseException | None) -> None:
        callback(result, error)
