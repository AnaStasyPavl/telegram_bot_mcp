# Telegram chat moderation bot

Telegram moderation bot built with Python, aiogram 3 and PostgreSQL. It logs
incoming messages, deleted messages and errors to a rotating file, and records
message actions in the `action_logs` PostgreSQL table.

## Configuration

The project reads these variables from `.env`:

- `TELEGRAM_BOT_TOKEN` (required): token from BotFather.
- `DATABASE_URL` (optional): PostgreSQL URL. If set, it takes precedence over
  the individual `DB_*` settings.
- `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`: PostgreSQL
  connection settings. With Docker Compose, `DB_HOST` defaults to `db`.
- `LOG_LEVEL` (optional, defaults to `INFO`) and `LOG_FILE` (optional,
  defaults to `logs/moderation.log`).

Use the supplied `.env` or create one with at least:

```dotenv
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
DB_HOST=db
DB_PORT=5432
DB_USER=moderator
DB_PASSWORD=change-this-password
DB_NAME=moderation
LOG_LEVEL=INFO
LOG_FILE=logs/moderation.log
```

For a remote PostgreSQL server, set `DATABASE_URL` to its connection URL, or
set the `DB_*` values to the remote host and credentials. Do not commit `.env`.
The Compose PostgreSQL service remains available for local use, but the bot
connects to the configured remote database when its connection settings point
there.

## Start

Install dependencies and run locally from PowerShell:

```powershell
python -m pip install -r requirements.txt
python bot.py
```

The application loads `.env` from the project directory automatically, even
when launched with a different current working directory. Variables already
set in the process environment take precedence over values in `.env`.

To run with Docker:

```sh
docker compose up --build -d
```

Compose starts PostgreSQL and the bot. The bot creates `action_logs` on its
first connection. Logs are written to `./logs/` and also emitted to the
container output (`docker compose logs -f bot`).

Send the bot an `.xls`, `.xlsx`, `.pdf` or `.docx` document to receive a
converted `.md` file. Conversion is handled by the MarkItDown MCP server over
its stdio transport. The server limits uploaded files to 10 MB; the bot applies
the same limit before conversion.

## Telegram permissions

Add the bot to the group and grant it administrator permission to delete
messages. The profanity matcher checks message text and captions in private
chats, groups, and supergroups; its starter word patterns are in
`filters/profanity.py` and can be extended for the community's language and
moderation policy.

Incoming message text is included in application logs and in the database
`details` field. Apply appropriate access controls and retention policies to
these logs.
