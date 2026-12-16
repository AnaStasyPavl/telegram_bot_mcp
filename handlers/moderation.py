import logging
from collections.abc import Awaitable, Callable
from io import BytesIO
from pathlib import Path
from typing import Any

from aiogram import BaseMiddleware, F, Router
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BufferedInputFile, Message, TelegramObject
from mcp.shared.exceptions import McpError

from database import Database, DatabaseError
from document_converter import (
    MAX_DOCUMENT_SIZE,
    convert_document_to_markdown,
)
from filters import ProfanityFilter


moderation_router = Router(name="moderation")
logger = logging.getLogger("moderation_bot")
SUPPORTED_DOCUMENT_EXTENSIONS = {".xls", ".xlsx", ".pdf", ".docx"}


class IncomingMessageLogger(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message):
            text = event.text or event.caption or ""
            user_id = event.from_user.id if event.from_user else None
            chat_id = event.chat.id

            logger.info(
                "Incoming message chat_id=%s user_id=%s message_id=%s text=%r",
                chat_id,
                user_id,
                event.message_id,
                text,
            )
            try:
                await data["database"].record_action(
                    user_id=user_id,
                    action="incoming_message",
                    action_type="incoming",
                    chat_id=chat_id,
                    message_id=event.message_id,
                    details={"text": text},
                )
            except DatabaseError:
                logger.exception(
                    "Could not store incoming message chat_id=%s message_id=%s",
                    chat_id,
                    event.message_id,
                )
        return await handler(event, data)


moderation_router.message.outer_middleware(IncomingMessageLogger())


@moderation_router.message(ProfanityFilter())
async def delete_profanity(
    message: Message, database: Database
) -> None:
    if message.chat.type not in (
        ChatType.PRIVATE,
        ChatType.GROUP,
        ChatType.SUPERGROUP,
    ):
        return

    user_id = message.from_user.id if message.from_user else None
    try:
        await message.delete()
    except TelegramAPIError:
        logger.exception(
            "Could not delete message chat_id=%s message_id=%s",
            message.chat.id,
            message.message_id,
        )
        try:
            await database.record_action(
                user_id=user_id,
                action="message_deletion_failed",
                action_type="error",
                chat_id=message.chat.id,
                message_id=message.message_id,
                details={"reason": "Telegram API error"},
            )
        except DatabaseError:
            logger.exception("Could not store message deletion error")
        return

    logger.info(
        "Deleted message chat_id=%s user_id=%s message_id=%s",
        message.chat.id,
        user_id,
        message.message_id,
    )
    try:
        await database.record_action(
            user_id=user_id,
            action="profanity_message_deleted",
            action_type="deleted",
            chat_id=message.chat.id,
            message_id=message.message_id,
        )
    except DatabaseError:
        logger.exception(
            "Could not store deletion action chat_id=%s message_id=%s",
            message.chat.id,
            message.message_id,
        )


@moderation_router.message(F.document)
async def convert_document(message: Message) -> None:
    document = message.document
    if document is None:
        return

    filename = document.file_name or ""
    if Path(filename).suffix.lower() not in SUPPORTED_DOCUMENT_EXTENSIONS:
        await message.answer("Поддерживаются файлы .xls, .xlsx, .pdf и .docx.")
        return

    if document.file_size is not None and document.file_size > MAX_DOCUMENT_SIZE:
        await message.answer("Размер файла не должен превышать 10 МБ.")
        return

    file_buffer = BytesIO()
    await message.bot.download(document, destination=file_buffer)
    file_content = file_buffer.getvalue()
    if len(file_content) > MAX_DOCUMENT_SIZE:
        await message.answer("Размер файла не должен превышать 10 МБ.")
        return

    try:
        markdown = await convert_document_to_markdown(file_content, filename)
    except (McpError, OSError, TimeoutError, RuntimeError, ValueError):
        logger.exception(
            "Could not convert document chat_id=%s message_id=%s filename=%r",
            message.chat.id,
            message.message_id,
            filename,
        )
        await message.answer(
            "Не удалось преобразовать файл. Проверьте формат и попробуйте снова."
        )
        return

    output_name = f"{Path(filename).stem}.md"
    await message.answer_document(
        BufferedInputFile(markdown.encode("utf-8"), filename=output_name),
        caption="Готово: файл преобразован в Markdown.",
    )
