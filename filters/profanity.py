import re

from aiogram.filters import BaseFilter
from aiogram.types import Message


_PROFANITY_PATTERN = re.compile(
    r"(?<!\w)(?:"
    r"бля(?:д(?:ь|ств\w*)?|ть|ха|ди)?|"
    r"бляд\w*|"
    r"еб(?:а\w*|у\w*|л\w*|н\w*|ат\w*|ись|ёт)|"
    r"ёб\w*|"
    r"заеб\w*|"
    r"наеб\w*|"
    r"пизд\w*|"
    r"ху(?:й\w*|я\w*|е\w*|и\w*|л\w*|йн\w*)|"
    r"мудач\w*|"
    r"сук\w*|"
    r"fuck\w*|"
    r"shit\w*|"
    r"bitch\w*"
    r")(?!\w)",
    re.IGNORECASE | re.UNICODE,
)


class ProfanityFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        text = message.text or message.caption or ""
        return bool(_PROFANITY_PATTERN.search(text))
