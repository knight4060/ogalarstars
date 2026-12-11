import asyncio
import html
import logging
import os
import sqlite3
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    Message,
    WebAppInfo,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ogalar-stars")

BOT_TOKEN = (
    os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    or os.getenv("BOT_TOKEN", "").strip()
)
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()

# Admin IDs can be changed/extended in the hosting panel with ADMIN_IDS.
ADMIN_IDS = {7922383397}
ADMIN_IDS.update(
    int(value.strip())
    for value in os.getenv("ADMIN_IDS", "").split(",")
    if value.strip().isdigit()
)

DB_PATH = Path(__file__).resolve().parent.parent / "ogalar_stars.db"

if not BOT_TOKEN:
    raise RuntimeError("Add your Telegram bot token in the hosting panel.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def db_connect():
    connection = sqlite3.connect(DB_PATH, timeout=20)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with db_connect() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS gift_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                gift_name TEXT NOT NULL,
                requested_by INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                decided_at TEXT,
                decided_by INTEGER
            )
            """
        )


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def request_keyboard(request_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Tasdiqlash",
                    callback_data=f"gift:a:{request_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Bekor qilish",
                    callback_data=f"gift:r:{request_id}",
                ),
            ]
        ]
    )


async def send_gift_request(user_id: int, gift_name: str, requested_by: int) -> int:
    """Create a pending prize request and send its approval card to every admin.

    Call this function from giveaway/winner logic BEFORE sending or transferring
    any prize. It deliberately does not deliver the NFT or other prize.
    """
    gift_name = gift_name.strip()[:120]
    if not gift_name:
        raise ValueError("Gift name cannot be empty.")

    with db_connect() as db:
        cursor = db.execute(
            """
            INSERT INTO gift_requests (user_id, gift_name, requested_by)
            VALUES (?, ?, ?)
            """,
            (user_id, gift_name, requested_by),
        )
        request_id = cursor.lastrowid

    try:
        winner = await bot.get_chat(user_id)
        winner_name = html.escape(
            getattr(winner, "full_name", None) or str(user_id)
        )
        username = f"@{winner.username}" if winner.username else "username yo'q"
    except Exception:
        winner_name = str(user_id)
        username = "profil olinmadi"

    card = (
        "🎁 <b>Yangi sovg'a so'rovi</b>\n\n"
        f"👤 G'olib: {winner_name}\n"
        f"🔗 {html.escape(username)}\n"
        f"🆔 User ID: <code>{user_id}</code>\n"
        f"🏆 Sovg'a: <b>{html.escape(gift_name)}</b>\n"
        f"📌 So'rov: <code>#{request_id}</code>\n\n"
        "Sovg'ani berishdan oldin qaror qil:"
    )

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                card,
                reply_markup=request_keyboard(request_id),
                parse_mode="HTML",
            )
        except Exception:
            logger.exception("Could not send gift request to admin %s", admin_id)

    return request_id


@dp.message(CommandStart())
async def start(message: Message) -> None:
    first_name = message.from_user.first_name if message.from_user else "do'stim"
    text = (
        f"Salom, {first_name}!\n\n"
        "⭐ OG'ALAR STARS'ga xush kelibsan!\n\n"
        "Stars giveawaylari, mini-o'yinlar va sovrinlar "
        "bilan tanishish uchun Mini App'ni och."
    )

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
        await message.answer(text + "\n\nMini App tez orada ishga tushadi.")


@dp.message(Command("gift_request"))
async def gift_request_command(message: Message) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        await message.answer("⛔ Bu buyruq faqat admin uchun.")
        return

    # Usage: /gift_request USER_ID | NFT nomi
    raw = message.text.partition(" ")[2].strip() if message.text else ""
    if "|" not in raw:
        await message.answer(
            "📌 Foydalanish:\n"
            "<code>/gift_request USER_ID | NFT nomi</code>\n\n"
            "Masalan: <code>/gift_request 123456789 | NFT Gift</code>",
            parse_mode="HTML",
        )
        return

    user_text, gift_name = (part.strip() for part in raw.split("|", 1))
    if not user_text.isdigit() or not gift_name:
        await message.answer("⚠️ User ID raqam va sovg'a nomi to'g'ri kiritilsin.")
        return

    request_id = await send_gift_request(
        int(user_text), gift_name, message.from_user.id
    )
    await message.answer(
        f"📨 So'rov adminga yuborildi. ID: <code>#{request_id}</code>",
        parse_mode="HTML",
    )


@dp.message(Command("pending_gifts"))
async def pending_gifts_command(message: Message) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        await message.answer("⛔ Bu buyruq faqat admin uchun.")
        return

    with db_connect() as db:
        rows = db.execute(
            """
            SELECT id, user_id, gift_name, created_at
            FROM gift_requests
            WHERE status = 'pending'
            ORDER BY id DESC
            LIMIT 20
            """
        ).fetchall()

    if not rows:
        await message.answer("📭 Hozir kutilayotgan sovg'a so'rovlari yo'q.")
        return

    await message.answer(f"🎁 Kutilayotgan so'rovlar: {len(rows)} ta")
    for row in rows:
        await message.answer(
            "🎁 <b>Sovg'a so'rovi</b>\n"
            f"🆔 #{row['id']}\n"
            f"👤 User: <code>{row['user_id']}</code>\n"
            f"🏆 Sovg'a: <b>{html.escape(row['gift_name'])}</b>\n"
            f"🕒 {html.escape(row['created_at'])}",
            reply_markup=request_keyboard(row["id"]),
            parse_mode="HTML",
        )


@dp.callback_query(F.data.startswith("gift:"))
async def decide_gift_request(callback: CallbackQuery) -> None:
    if not callback.from_user or not is_admin(callback.from_user.id):
        await callback.answer("⛔ Bu tugma faqat admin uchun.", show_alert=True)
        return

    try:
        _, action, request_id_text = callback.data.split(":")
        request_id = int(request_id_text)
    except (ValueError, AttributeError):
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    if action not in {"a", "r"}:
        await callback.answer("Noma'lum amal.", show_alert=True)
        return

    new_status = "approved" if action == "a" else "rejected"
    with db_connect() as db:
        cursor = db.execute(
            """
            UPDATE gift_requests
            SET status = ?, decided_at = CURRENT_TIMESTAMP, decided_by = ?
            WHERE id = ? AND status = 'pending'
            """,
            (new_status, callback.from_user.id, request_id),
        )
        changed = cursor.rowcount
        row = db.execute(
            "SELECT user_id, gift_name FROM gift_requests WHERE id = ?",
            (request_id,),
        ).fetchone()

    if changed != 1:
        await callback.answer(
            "Bu so'rov avval ko'rib chiqilgan yoki topilmadi.",
            show_alert=True,
        )
        if callback.message:
            await callback.message.edit_reply_markup(reply_markup=None)
        return

    if not row:
        await callback.answer("So'rov topilmadi.", show_alert=True)
        return

    gift_name = row["gift_name"]
    winner_id = row["user_id"]

    if action == "a":
        winner_text = (
            "🎉 <b>Tabriklaymiz!</b>\n\n"
            f"🏆 Sen <b>{html.escape(gift_name)}</b> sovg'asini yutding!\n"
            "📦 Sovg'ang yo'lda. Tez orada yetkaziladi!\n\n"
            "⭐ OG'ALAR STARS"
        )
        admin_text = f"✅ #{request_id} tasdiqlandi. G'olibga xabar yuborildi."
    else:
        winner_text = (
            "📩 <b>Sovg'a so'rovi bekor qilindi.</b>\n\n"
            f"🎁 Sovg'a: {html.escape(gift_name)}\n"
            "ℹ️ Batafsil ma'lumot uchun admin bilan bog'lan."
        )
        admin_text = f"❌ #{request_id} bekor qilindi."

    try:
        await bot.send_message(winner_id, winner_text, parse_mode="HTML")
        delivery_note = ""
    except Exception:
        logger.exception("Could not notify winner %s", winner_id)
        delivery_note = "\n⚠️ G'olibga xabar yuborilmadi (botni avval /start qilishi kerak bo'lishi mumkin)."

    if callback.message:
        await callback.message.edit_text(
            (callback.message.text or "🎁 Sovg'a so'rovi")
            + f"\n\n{admin_text}{delivery_note}",
            reply_markup=None,
        )
    await callback.answer("Qaror saqlandi.")


async def main() -> None:
    init_db()
    logger.info("OG'ALAR STARS bot started.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
