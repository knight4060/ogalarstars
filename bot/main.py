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

# Both names are supported: Bothosting's dedicated token field may expose
# TELEGRAM_BOT_TOKEN, while other hosts can use BOT_TOKEN.
BOT_TOKEN = (
    os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    or os.getenv("BOT_TOKEN", "").strip()
)
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()

if not BOT_TOKEN:
    raise RuntimeError("Add your Telegram bot token in the hosting panel.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    first_name = message.from_user.first_name if message.from_user else "do'stim"
    text = (
        f"Salom, {first_name}!\n\n"
        "⭐ OG'ALAR STARS'ga xush kelibsan!\n\n"
        "Stars giveawaylari, mini-o'yinlar va sovrinlar "
        "bilan tanishish uchun Mini App'ni och."
    )

    # The Mini App button appears after its public HTTPS URL is configured.
    if WEBAPP_URL.startswith("https://"):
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
        await message.answer(text, reply_markup=keyboard)
    else:
        await message.answer(
            text + "\n\nMini App tez orada ishga tushadi."
        )


async def main() -> None:
    logger.info("OG'ALAR STARS bot started.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
