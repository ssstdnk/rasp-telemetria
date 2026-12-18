"""Skeleton smoke test: the app wires up and boots its --check path without Telegram or a window."""

import os
import subprocess
import sys

from pydantic import SecretStr

from rasp_telemetria.__main__ import build_app, check
from rasp_telemetria.infra.settings import Settings
from tests.conftest import FAKE_BOT_TOKEN


async def test_app_wires_up(database_url: str) -> None:
    settings = Settings(
        bot_token=SecretStr(FAKE_BOT_TOKEN), database_url=database_url, hardware="fake"
    )

    app = build_app(settings)

    assert app.dispatcher is not None
    assert app.clock.now().tzinfo is not None
    assert app.monotonic.now_ns() > 0
    await check(app)


async def test_app_wires_up_without_bot(database_url: str) -> None:
    settings = Settings(database_url=database_url, hardware="fake")

    app = build_app(settings, with_bot=False)

    assert app.bot is None
    await check(app)


def test_app_boots_with_check_flag(app_env: dict[str, str]) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "rasp_telemetria", "--check"],
        env={**os.environ, **app_env},
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr


BOOT_AND_QUIT = """
import sys
from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication

_exec = QGuiApplication.exec

def _exec_then_quit(*_args):
    QTimer.singleShot(1500, QGuiApplication.quit)
    return _exec()

QGuiApplication.exec = _exec_then_quit
from rasp_telemetria.__main__ import main
sys.exit(main(["--no-bot"]))
"""


def test_app_boots_ui_and_shuts_down_cleanly(app_env: dict[str, str]) -> None:
    """Full boot: Qt window (offscreen) + asyncio thread start, then a clean shutdown."""
    result = subprocess.run(
        [sys.executable, "-c", BOOT_AND_QUIT],
        env={**os.environ, **app_env},
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr, result.stderr
