"""Shared fixtures: an isolated environment, fake hardware and a temporary SQLite database.

Qt runs offscreen in tests, so no display is needed (CI, headless Pi).
"""

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

FAKE_BOT_TOKEN = "123456:TEST-token-not-real"


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    return f"sqlite+aiosqlite:///{(tmp_path / 'telemetria.db').as_posix()}"


@pytest.fixture
def app_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, database_url: str) -> dict[str, str]:
    """Environment for the app: fake token, fake hardware, temp DB, no stray .env from the repo."""
    monkeypatch.chdir(tmp_path)
    env = {
        "BOT_TOKEN": FAKE_BOT_TOKEN,
        "DATABASE_URL": database_url,
        "LOG_LEVEL": "WARNING",
        "HARDWARE": "fake",
        "QT_QPA_PLATFORM": "offscreen",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return env
