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
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ogalar-stars")

BOT_TOKEN = (
    os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    or os.getenv("BOT_TOKEN", "").strip()
)
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()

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
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                phone TEXT NOT NULL,
                first_name TEXT,
                username TEXT,
                registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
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
                    text="✖️ Bekor qilish",
                    callback_data=f"gift:r:{request_id}",
                ),
            ]
        ]
    )


async def send_gift_request(user_id: int, gift_name: str, requested_by: int) -> int:
    """Create a pending prize request. Call before delivering any prize."""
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
        "🎁 <b>YANGI SOVG'A SO'ROVI</b>\n"
        "━━━━━━━━━━━━━━\n\n"
        "👤 <b>G'olib</b>\n"
        f"{winner_name}\n"
        f"🔗 {html.escape(username)}\n"
        f"🆔 <code>{user_id}</code>\n\n"
        "🏆 <b>Sovrin</b>\n"
        f"{html.escape(gift_name)}\n\n"
        f"📌 So'rov: <code>#{request_id}</code>\n"
        "━━━━━━━━━━━━━━\n"
        "❔ Sovrinni berishni tasdiqlaysanmi?"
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


def is_registered(user_id: int) -> bool:
    with db_connect() as db:
        return db.execute(
            "SELECT 1 FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone() is not None


def registration_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Telefon raqamni ulashish", request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Kontaktni yuborish",
    )


def app_keyboard(user_id: int) -> InlineKeyboardMarkup:
    with db_connect() as db:
        row = db.execute(
            "SELECT phone FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    digits = "".join(ch for ch in (row["phone"] if row else "") if ch.isdigit())
    last4 = digits[-4:] if len(digits) >= 4 else "----"
    app_url = f"{WEBAPP_URL}?card_last4={last4}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚀 Mini App'ni ochish",
                    web_app=WebAppInfo(url=app_url),
                )
            ]
        ]
    )


async def send_welcome(message: Message) -> None:
    first_name = html.escape(
        message.from_user.first_name if message.from_user else "do'stim"
    )
    text = (
        f"👋 Salom, {first_name}!\n\n"
        "⭐ <b>OG'ALAR STARS</b>ga xush kelibsan!\n"
        "🎁 Giveaway'larda qatnash, 🎮 mini-o'yinlarni sinab ko'r "
        "va 🏆 sovrinlarni yutib ol."
    )
    if WEBAPP_URL.startswith("https://"):
        await message.answer(
            text,
            reply_markup=app_keyboard(message.from_user.id),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            text + "\n\n⏳ Mini App tez orada ishga tushadi.",
            parse_mode="HTML",
        )


@dp.message(CommandStart())
async def start(message: Message) -> None:
    if not message.from_user:
        return

    if is_registered(message.from_user.id):
        await send_welcome(message)
        return

    await message.answer(
        "📝 <b>Ro'yxatdan o'tish</b>\n\n"
        "⭐ OG'ALAR STARS'dan foydalanish uchun telefon raqamingni "
        "kontakt orqali ulash.\n\n"
        "🔒 Raqam kartangning oxirgi 4 raqamini ko'rsatish uchun ishlatiladi.",
        reply_markup=registration_keyboard(),
        parse_mode="HTML",
    )


@dp.message(F.contact)
async def register_contact(message: Message) -> None:
    if not message.from_user or not message.contact:
        return

    contact = message.contact
    if contact.user_id != message.from_user.id:
        await message.answer(
            "⚠️ Faqat o'zingga tegishli telefon kontaktini yubor. "
            "Quyidagi tugma orqali ulash.",
            reply_markup=registration_keyboard(),
        )
        return

    phone = contact.phone_number.strip()
    if not phone:
        await message.answer("⚠️ Telefon raqamini o'qib bo'lmadi. Qayta urinib ko'r.")
        return

    with db_connect() as db:
        db.execute(
            """
            INSERT INTO users (user_id, phone, first_name, username)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                phone = excluded.phone,
                first_name = excluded.first_name,
                username = excluded.username
            """,
            (
                message.from_user.id,
                phone,
                message.from_user.first_name,
                message.from_user.username,
            ),
        )

    await message.answer(
        "✅ Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!",
        reply_markup=ReplyKeyboardRemove(),
    )
    await send_welcome(message)


@dp.message(Command("gift_request"))
async def gift_request_command(message: Message) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        await message.answer("⛔ Bu buyruq faqat admin uchun.")
        return

    raw = message.text.partition(" ")[2].strip() if message.text else ""
    if "|" not in raw:
        await message.answer(
            "📝 <b>Buyruq shakli</b>\n"
            "━━━━━━━━━━━━━━\n"
            "<code>/gift_request USER_ID | Sovrin nomi</code>\n\n"
            "💡 <b>Misol</b>\n"
            "<code>/gift_request 123456789 | NFT Gift</code>",
            parse_mode="HTML",
        )
        return

    user_text, gift_name = (part.strip() for part in raw.split("|", 1))
    if not user_text.isdigit() or not gift_name:
        await message.answer(
            "⚠️ <b>Ma'lumot noto'g'ri.</b>\n"
            "🆔 User ID raqam bo'lishi kerak.\n"
            "🎁 Sovrin nomini ham yoz.",
            parse_mode="HTML",
        )
        return

    request_id = await send_gift_request(
        int(user_text), gift_name, message.from_user.id
    )
    await message.answer(
        "📨 <b>So'rov adminga yuborildi!</b>\n\n"
        f"🆔 So'rov: <code>#{request_id}</code>\n"
        "⏳ Tasdiqlash kutilmoqda.",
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
        await message.answer(
            "📭 <b>Kutilayotgan so'rov yo'q.</b>\n\n"
            "✨ Yangi sovg'a so'rovlari shu yerda chiqadi.",
            parse_mode="HTML",
        )
        return

    await message.answer(
        f"🎁 <b>KUTILAYOTGAN SOVG'ALAR</b>\n"
        f"📦 Jami: <b>{len(rows)} ta</b>",
        parse_mode="HTML",
    )
    for row in rows:
        await message.answer(
            "🎁 <b>SOVG'A SO'ROVI</b>\n"
            "━━━━━━━━━━━━━━\n"
            f"🆔 So'rov: <code>#{row['id']}</code>\n"
            f"👤 User: <code>{row['user_id']}</code>\n"
            f"🏆 Sovrin: <b>{html.escape(row['gift_name'])}</b>\n"
            f"🕒 Sana: {html.escape(row['created_at'])}\n"
            "━━━━━━━━━━━━━━\n"
            "❔ Qaror qil:",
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
        await callback.answer("⚠️ So'rov formati noto'g'ri.", show_alert=True)
        return

    if action not in {"a", "r"}:
        await callback.answer("⚠️ Noma'lum amal.", show_alert=True)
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
            "ℹ️ Bu so'rov oldin ko'rib chiqilgan yoki topilmadi.",
            show_alert=True,
        )
        if callback.message:
            await callback.message.edit_reply_markup(reply_markup=None)
        return

    if not row:
        await callback.answer("⚠️ So'rov topilmadi.", show_alert=True)
        return

    gift_name = row["gift_name"]
    winner_id = row["user_id"]

    if action == "a":
        winner_text = (
            "🎉 <b>TABRIKLAYMIZ!</b>\n"
            "━━━━━━━━━━━━━━\n\n"
            f"🏆 Sovrin: <b>{html.escape(gift_name)}</b>\n"
            "📦 Sovg'ang tayyorlanmoqda.\n"
            "🚚 Sovg'ang yo'lda — tez orada yetkaziladi!\n\n"
            "💫 OG'ALAR STARS"
        )
        admin_text = (
            "✅ <b>TASDIQLANDI</b>\n"
            "📨 G'olibga xabar yuborildi."
        )
    else:
        winner_text = (
            "😔 <b>SOVG'A SO'ROVI BEKOR QILINDI</b>\n"
            "━━━━━━━━━━━━━━\n\n"
            f"🎁 Sovrin: <b>{html.escape(gift_name)}</b>\n"
            "📩 Savoling bo'lsa, admin bilan bog'lan."
        )
        admin_text = "✖️ <b>BEKOR QILINDI</b>"

    try:
        await bot.send_message(winner_id, winner_text, parse_mode="HTML")
        delivery_note = ""
    except Exception:
        logger.exception("Could not notify winner %s", winner_id)
        delivery_note = (
            "\n\n⚠️ <b>Xabar yuborilmadi.</b>\n"
            "Foydalanuvchi botga /start bosmagan bo'lishi mumkin."
        )
        if action == "a":
            admin_text = "✅ <b>TASDIQLANDI</b>\n⚠️ G'olibga xabar yuborilmadi."

    if callback.message:
        await callback.message.edit_text(
            (callback.message.text or "🎁 Sovg'a so'rovi")
            + "\n\n━━━━━━━━━━━━━━\n"
            + admin_text
            + delivery_note,
            reply_markup=None,
            parse_mode="HTML",
        )
    await callback.answer("✅ Qaror saqlandi.")


async def main() -> None:
    init_db()
    logger.info("OG'ALAR STARS bot started.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
