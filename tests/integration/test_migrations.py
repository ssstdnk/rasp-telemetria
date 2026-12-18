"""Migrations apply and revert cleanly against a real (temporary) SQLite database."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from rasp_telemetria.infra.db.engine import create_engine

REPO_ROOT = Path(__file__).resolve().parents[2]


def _alembic_config() -> Config:
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "migrations"))
    config.attributes["configure_logger"] = False
    return config


def test_migrations_upgrade_and_downgrade(app_env: dict[str, str]) -> None:
    config = _alembic_config()

    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")


async def test_engine_uses_wal_journal(database_url: str) -> None:
    engine = create_engine(database_url)
    try:
        async with engine.connect() as connection:
            mode = (await connection.execute(text("PRAGMA journal_mode"))).scalar_one()
    finally:
        await engine.dispose()

    assert mode == "wal"
