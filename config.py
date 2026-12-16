import logging
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    bot_token: str
    database_url: str
    log_level: str
    log_file: str

    @classmethod
    def from_environment(cls) -> "Settings":
        load_dotenv(Path(__file__).resolve().parent / ".env")

        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        if not bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN must be set in the environment")

        database_url = os.getenv("DATABASE_URL", "").strip()
        if not database_url:
            host = os.getenv("DB_HOST", "").strip() or "db"
            port = os.getenv("DB_PORT", "").strip() or "5432"
            user = quote(os.getenv("DB_USER", "").strip() or "moderator", safe="")
            password = quote(
                os.getenv("DB_PASSWORD", "").strip() or "moderator", safe=""
            )
            name = quote(os.getenv("DB_NAME", "").strip() or "moderation", safe="")
            database_url = (
                f"postgresql://{user}:{password}@{host}:{port}/{name}"
            )

        log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO"
        if not isinstance(logging.getLevelName(log_level), int):
            raise ValueError(f"Invalid LOG_LEVEL: {log_level}")

        return cls(
            bot_token=bot_token,
            database_url=database_url,
            log_level=log_level,
            log_file=os.getenv("LOG_FILE", "").strip() or "logs/moderation.log",
        )
