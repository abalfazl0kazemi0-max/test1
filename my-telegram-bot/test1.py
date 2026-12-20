from telegram import Update
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
    CallbackQueryHandler
)

import sqlite3
import os

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN تنظیم نشده است.")

ADMIN_ID = 6516043296

def init_db():

    conn = sqlite3.connect("bot.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS blocked_users (
            user_id INTEGER PRIMARY KEY
        )
    """)

    conn.commit()
    conn.close()


def block_user(user_id):

    conn = sqlite3.connect("bot.db")
    cursor = conn.cursor()

    cursor.execute(
        "INSERT OR IGNORE INTO blocked_users (user_id) VALUES (?)",
        (user_id,)
    )

    conn.commit()
    conn.close()
def unblock_user(user_id):

    conn = sqlite3.connect("bot.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM blocked_users WHERE user_id = ?",
        (user_id,)
    )

    conn.commit()
    conn.close()


def is_blocked(user_id):

    conn = sqlite3.connect("bot.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT user_id FROM blocked_users WHERE user_id = ?",
        (user_id,)
    )

    result = cursor.fetchone()

    conn.close()

    return result is not None



async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    admin = await context.bot.get_chat(6516043296)

    await update.message.reply_text(f"""
در حال ارسال پیام ناشناس به {admin.full_name} هستی!

با خیال راحت هر حرف یا انتقادی که تو دلت هست بنویس :)
""")


async def recive_message(update: Update, context: ContextTypes.DEFAULT_TYPE):

    message = update.message.text
    sender_id = update.effective_user.id


    if sender_id != ADMIN_ID and is_blocked(sender_id):

        await update.message.reply_text(
            "🚫 شما اجازه ارسال پیام ندارید."
        )
        return


    if sender_id == ADMIN_ID:

        user_id = context.user_data.get("reply_to")

        if user_id is None:
            return

        context.user_data.pop("reply_to", None)

        context.bot_data[f"last_message_{user_id}"] = message
        context.bot_data[f"sender_{user_id}"] = ADMIN_ID
        context.bot_data[f"origin_message_id_{user_id}"] = update.message.message_id

        btn = InlineKeyboardButton(
            "👁 مشاهده پیام",
            callback_data="newmsg"
        )

        keyboard = InlineKeyboardMarkup([[btn]])

        await context.bot.send_message(
            chat_id=user_id,
            text="📬 شما یک پاسخ ناشناس جدید دارید!\n\nجهت دریافت کلیک کنید 👇",
            reply_markup=keyboard
        )

        return


    user_id = sender_id

    context.bot_data[f"last_message_{ADMIN_ID}"] = message
    context.bot_data[f"sender_{ADMIN_ID}"] = user_id
    context.bot_data[f"origin_message_id_{ADMIN_ID}"] = update.message.message_id
    context.bot_data[f"message_id_{ADMIN_ID}"] = None

    btn = InlineKeyboardButton(
        "👁 مشاهده پیام",
        callback_data="newmsg"
    )

    keyboard = InlineKeyboardMarkup([[btn]])
    sent = await context.bot.send_message(
         chat_id=ADMIN_ID,
         text="📬 شما یک پیام ناشناس جدید دارید!\n\nجهت دریافت کلیک کنید 👇",
         reply_markup=keyboard
)

    context.bot_data[f"message_id_{ADMIN_ID}"] = sent.message_id


async def btn_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query

    if query is None:
        return

    await query.answer()

    data = query.data

    if data == "newmsg":

        user_id = query.from_user.id

        # دریافت پیام و حذف آن از حافظه
        message = context.bot_data.pop(
            f"last_message_{user_id}", None
        )

        sender_id = context.bot_data.pop(
            f"sender_{user_id}", None
        )

        origin_id = context.bot_data.pop(
            f"origin_message_id_{user_id}", None
        )

        # اگر قبلاً مشاهده شده باشد
        if message is None:

            await query.message.reply_text(
                "این پیام قبلاً مشاهده شده است. 🚫"
            )
            return

        # حذف دکمه مشاهده
        await query.message.edit_reply_markup(
            reply_markup=None
        )

        if user_id == ADMIN_ID:

            btn1 = InlineKeyboardButton(
                "پاسخ",
                callback_data=f"reply:{sender_id}"
            )

            btn2 = InlineKeyboardButton(
                "بلاک 🚫",
                callback_data=f"block:{sender_id}"
            )

            btn3 = InlineKeyboardButton(
                "مشاهده پروفایل 👤",
                url=f"tg://user?id={sender_id}"
            )

            keyboard = InlineKeyboardMarkup([
                [btn1, btn2],
                [btn3]
            ])

        else:

            btn1 = InlineKeyboardButton(
                "پاسخ ✍️",
                callback_data=f"reply:{ADMIN_ID}"
            )

            keyboard = InlineKeyboardMarkup([[btn1]])

        await query.message.reply_text(
            message,
            reply_markup=keyboard
        )

        if sender_id is not None and origin_id is not None:

            await context.bot.send_message(
                chat_id=sender_id,
                text="این پیامت رو دید! ☝️",
                reply_to_message_id=origin_id
            )

        return

    action, user_id = data.split(":")

    user_id = int(user_id)

    if action == "reply":

        context.user_data["reply_to"] = user_id

        await query.message.reply_text(
            "در حال پاسخ دادن هستی... ✍️"
        )

    elif action == "block":

        if query.from_user.id != ADMIN_ID:
            return

        block_user(user_id)

        btn = InlineKeyboardButton(
            "رفع مسدودی 🔓",
            callback_data=f"unblock:{user_id}"
        )

        keyboard = InlineKeyboardMarkup([[btn]])

        await query.message.reply_text(
            "🚫 کاربر مسدود شد.",
            reply_markup=keyboard
        )
    elif action == "unblock":

          if query.from_user.id != ADMIN_ID:
            return

          unblock_user(user_id)

          await query.message.reply_text(
            "✅ مسدودی کاربر برداشته شد."
        )



init_db()

app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))

app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, recive_message)
)

app.add_handler(CallbackQueryHandler(btn_handler))

app.run_polling()