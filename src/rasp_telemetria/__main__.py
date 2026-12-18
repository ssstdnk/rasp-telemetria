"""Composition root: wire settings -> database -> hardware -> bot -> UI, then run (ADR-0003).

Run with ``uv run python -m rasp_telemetria``.

- ``--check`` wires everything and exits without opening a window or contacting Telegram
  (used by the skeleton smoke test).
- ``--no-bot`` runs the UI without the Telegram bot (development without a token).

Threads: the Qt UI runs on the main thread; use cases, the bot, the DB and GPIO run on the
asyncio thread owned by ``AsyncioThread``. They meet only in ``ui/bridge.py``.
"""

import argparse
import asyncio
import contextlib
import logging
import signal
import sys
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rasp_telemetria.app.clock import Clock, MonotonicClock, SystemClock, SystemMonotonicClock
from rasp_telemetria.app.hardware import FinishSensor, StartLight
from rasp_telemetria.bot.middleware import ErrorMiddleware
from rasp_telemetria.infra.db.engine import create_engine, create_session_factory
from rasp_telemetria.infra.gpio import build_hardware
from rasp_telemetria.infra.settings import Settings

logger = logging.getLogger("rasp_telemetria")


@dataclass(frozen=True)
class App:
    settings: Settings
    timezone: ZoneInfo
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    clock: Clock
    monotonic: MonotonicClock
    light: StartLight
    finish: FinishSensor
    bot: Bot | None
    dispatcher: Dispatcher | None


def build_app(settings: Settings, *, with_bot: bool = True) -> App:
    """Wire every layer. Does not open a window, touch the network or start any loop."""
    timezone = ZoneInfo(settings.timezone)
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    light, finish = build_hardware(settings)

    bot: Bot | None = None
    dispatcher: Dispatcher | None = None
    if with_bot:
        if settings.bot_token is None:
            raise SystemExit("BOT_TOKEN is not set. Put it in .env, or run with --no-bot.")
        bot = Bot(token=settings.bot_token.get_secret_value())
        dispatcher = Dispatcher()
        dispatcher.update.outer_middleware(ErrorMiddleware())
        # Feature routers are included here, e.g. dispatcher.include_router(sessions.router)

    return App(
        settings=settings,
        timezone=timezone,
        engine=engine,
        session_factory=session_factory,
        clock=SystemClock(),
        monotonic=SystemMonotonicClock(),
        light=light,
        finish=finish,
        bot=bot,
        dispatcher=dispatcher,
    )


async def shutdown(app: App) -> None:
    """Release every resource. Runs on the asyncio thread (or in --check)."""
    app.light.close()
    app.finish.close()
    if app.bot is not None:
        await app.bot.session.close()
    await app.engine.dispose()


async def check(app: App) -> None:
    # Import the UI layer so a broken import fails the check, without creating a window.
    import rasp_telemetria.ui.app  # noqa: F401
    import rasp_telemetria.ui.bridge  # noqa: F401

    await shutdown(app)


async def _poll(bot: Bot, dispatcher: Dispatcher) -> None:
    logger.info("Starting long polling")
    # Signals belong to the Qt main thread; the asyncio thread must not install handlers.
    await dispatcher.start_polling(bot, handle_signals=False)


def run(app: App) -> int:
    """Start the asyncio thread and the bot, then run the Qt UI until the window closes."""
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from rasp_telemetria.ui.app import load_main_window
    from rasp_telemetria.ui.bridge import AsyncioThread, Bridge

    qt_app = QGuiApplication(sys.argv)
    worker = AsyncioThread()
    worker.start()
    bridge = Bridge(worker)

    if app.bot is not None and app.dispatcher is not None:
        bridge.submit(_poll(app.bot, app.dispatcher))

    engine = QQmlApplicationEngine()
    load_main_window(engine, fullscreen=app.settings.ui_fullscreen)

    # Let Ctrl+C quit: Python only sees signals while the interpreter runs, so tick it.
    signal.signal(signal.SIGINT, lambda *_: qt_app.quit())
    ticker = QTimer()
    ticker.start(250)
    ticker.timeout.connect(lambda: None)

    exit_code = qt_app.exec()

    async def _stop() -> None:
        if app.dispatcher is not None:
            # RuntimeError: polling never started (e.g. no network yet).
            with contextlib.suppress(RuntimeError):
                await app.dispatcher.stop_polling()
        await shutdown(app)

    try:
        worker.submit(_stop()).result(timeout=10)
    finally:
        worker.stop()
    return exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rasp_telemetria")
    parser.add_argument(
        "--check",
        action="store_true",
        help="wire the app and exit without opening a window or contacting Telegram",
    )
    parser.add_argument(
        "--no-bot", action="store_true", help="run without the Telegram bot (development)"
    )
    args = parser.parse_args(argv)

    settings = Settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(threadName)s %(name)s: %(message)s",
    )
    app = build_app(settings, with_bot=not args.no_bot)

    if args.check:
        asyncio.run(check(app))
        logger.info("Wiring check passed")
        return 0

    return run(app)


if __name__ == "__main__":
    raise SystemExit(main())
