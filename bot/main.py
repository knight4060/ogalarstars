import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ogalar-stars")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required.")
if not WEBAPP_URL.startswith("https://"):
    raise RuntimeError("WEBAPP_URL must be a public HTTPS URL for Telegram Mini Apps.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    first_name = message.from_user.first_name if message.from_user else "do'stim"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⭐ Starslarni shu yerdan oling",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )
    await message.answer(
        f"Salom, {first_name}!\n\n"
        "⭐ OG'ALAR STARS'ga xush kelibsan!\n\n"
        "Stars giveawaylari, mini-o'yinlar va sovrinlar "
        "bilan tanishish uchun Mini App'ni och.",
        reply_markup=keyboard,
    )


async def main() -> None:
    logger.info("OG'ALAR STARS bot started.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
