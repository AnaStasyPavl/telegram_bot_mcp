import json
from typing import Any

import asyncpg


class DatabaseError(RuntimeError):
    pass


class Database:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(self._database_url)
        async with self._pool.acquire() as connection:
            await connection.execute(
                """
                CREATE TABLE IF NOT EXISTS action_logs (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT,
                    action TEXT NOT NULL,
                    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    action_type TEXT NOT NULL,
                    chat_id BIGINT,
                    message_id BIGINT,
                    details JSONB NOT NULL DEFAULT '{}'::jsonb
                )
                """
            )

    async def record_action(
        self,
        *,
        user_id: int | None,
        action: str,
        action_type: str,
        chat_id: int | None = None,
        message_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        if self._pool is None:
            raise RuntimeError("Database is not connected")

        try:
            await self._pool.execute(
                """
                INSERT INTO action_logs
                    (user_id, action, action_type, chat_id, message_id, details)
                VALUES ($1, $2, $3, $4, $5, $6::jsonb)
                """,
                user_id,
                action,
                action_type,
                chat_id,
                message_id,
                json.dumps(details or {}, ensure_ascii=False),
            )
        except (
            asyncpg.PostgresError,
            asyncpg.InterfaceError,
            OSError,
            TimeoutError,
        ) as error:
            raise DatabaseError("Could not write action to PostgreSQL") from error

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
