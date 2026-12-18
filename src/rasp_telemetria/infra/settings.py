"""Application settings, read from environment variables and an optional .env file."""

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///./data/telemetria.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: SecretStr | None = None
    database_url: str = DEFAULT_DATABASE_URL
    log_level: str = "INFO"
    timezone: str = "Europe/Kyiv"

    hardware: Literal["gpiod", "fake"] = "fake"
    gpio_chip: str = "/dev/gpiochip0"
    gpio_red1: int = 17
    gpio_red2: int = 27
    gpio_red3: int = 22
    gpio_green: int = 23
    gpio_finish: int = 24
    gpio_finish_edge: Literal["rising", "falling"] = "falling"
    gpio_finish_bias: Literal["pull_up", "pull_down", "disabled"] = "pull_up"

    ui_fullscreen: bool = False
