import asyncio

from aiogram import Bot, Dispatcher

from config import Settings
from database import Database
from handlers import moderation_router
from logging_config import configure_logging


async def main() -> None:
    settings = Settings.from_environment()
    logger = configure_logging(settings.log_level, settings.log_file)
    database = Database(settings.database_url)

    try:
        await database.connect()
    except Exception:
        logger.exception("Could not connect to PostgreSQL")
        raise

    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher["database"] = database
    dispatcher.include_router(moderation_router)

    try:
        await dispatcher.start_polling(bot)
    except Exception:
        logger.exception("Bot polling stopped because of an error")
        raise
    finally:
        await bot.session.close()
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())
