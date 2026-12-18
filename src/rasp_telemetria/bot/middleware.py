"""Error middleware: one place that turns exceptions into user-facing replies."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

from rasp_telemetria.domain.errors import TelemetriaError

logger = logging.getLogger(__name__)

GENERIC_ERROR_TEXT = "Щось пішло не так. Спробуйте ще раз."


class ErrorMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        try:
            return await handler(event, data)
        except TelemetriaError as error:
            logger.info("Domain error: %s", error)
            await _reply(event, str(error))
        except Exception:
            logger.exception("Unhandled error while processing an update")
            await _reply(event, GENERIC_ERROR_TEXT)
        return None


async def _reply(event: TelegramObject, text: str) -> None:
    if not isinstance(event, Update):
        return
    if event.message is not None:
        await event.message.answer(text)
    elif event.callback_query is not None:
        await event.callback_query.answer(text, show_alert=True)
