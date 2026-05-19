from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.bot import bot
from bot.middleware import is_admin
from db.queries import (
    get_or_create_user, get_user_by_id, update_balance,
    ban_user, unban_user, record_transaction,
    get_total_users, get_total_bets
)
from utils.logger import get_logger

logger = get_logger(__name__)


def admin_only(func):
    """Decorator to restrict commands to admins only."""
    def wrapper(message):
        if not is_admin(message.from_user.id):
            return
        return func(message)
    wrapper.__name__ = func.__name__
    return wrapper


@bot.message_handler(commands=['admin'])
@admin_only
def admin_panel(message):
    """Show admin panel."""
    total_users = get_total_users()
    total_bets_count = get_total_bets()

    text = (
        "🛡 <b>Админ-панель</b>\n\n"
        f"👥 Пользователей: <b>{total_users}</b>\n"
        f"🎲 Всего ставок: <b>{total_bets_count}</b>\n\n"
        "<b>Команды:</b>\n"
        "/admin — эта панель\n"
        "/auser &lt;id&gt; — информация о пользователе\n"
        "/agive &lt;id&gt; &lt;сумма&gt; &lt;валюта&gt; — начислить\n"
        "/aban &lt;id&gt; — заблокировать\n"
        "/aunban &lt;id&gt; — разблокировать\n"
        "/abroadcast &lt;текст&gt; — рассылка (WIP)"
    )
    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=['auser'])
@admin_only
def admin_user_info(message):
    """Show info about a specific user."""
    parts = message.text.split()
    if len(parts) < 2:
        bot.reply_to(message, "⚠️ Использование: /auser &lt;user_id&gt;")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        bot.reply_to(message, "⚠️ ID должен быть числом.")
        return

    user = get_user_by_id(target_id)
    if not user:
        bot.reply_to(message, "❌ Пользователь не найден.")
        return

    banned_text = "🚫 ЗАБЛОКИРОВАН" if user.get('is_banned') else "✅ Активен"
    text = (
        f"👤 <b>Пользователь #{user['id']}</b>\n\n"
        f"Имя: {user.get('first_name', '—')}\n"
        f"Username: @{user.get('username', '—')}\n"
        f"Статус: {banned_text}\n\n"
        f"💎 TON: <b>{user['balance_ton']:.2f}</b>\n"
        f"⭐️ Stars: <b>{user['balance_stars']}</b>\n\n"
        f"🎲 Ставок: {user.get('total_bets', 0)}\n"
        f"📅 Регистрация: {user.get('created_at', '—')}"
    )
    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=['agive'])
@admin_only
def admin_give(message):
    """Give balance to a user: /agive <id> <amount> <currency>"""
    parts = message.text.split()
    if len(parts) < 4:
        bot.reply_to(message, "⚠️ Использование: /agive &lt;id&gt; &lt;сумма&gt; &lt;TON/STARS&gt;")
        return

    try:
        target_id = int(parts[1])
        amount = float(parts[2])
        currency = parts[3].upper()
    except (ValueError, IndexError):
        bot.reply_to(message, "⚠️ Неверные параметры.")
        return

    if currency not in ("TON", "STARS"):
        bot.reply_to(message, "⚠️ Валюта: TON или STARS.")
        return

    if amount <= 0:
        bot.reply_to(message, "⚠️ Сумма должна быть > 0.")
        return

    user = get_user_by_id(target_id)
    if not user:
        bot.reply_to(message, "❌ Пользователь не найден.")
        return

    update_balance(target_id, currency, amount)
    record_transaction(target_id, "bonus", amount, currency,
                       description=f"Admin grant by {message.from_user.id}")

    logger.info(f"Admin {message.from_user.id} gave {amount} {currency} to user {target_id}")
    bot.reply_to(message, f"✅ Начислено {amount} {currency} пользователю #{target_id}.")


@bot.message_handler(commands=['aban'])
@admin_only
def admin_ban(message):
    """Ban a user: /aban <id>"""
    parts = message.text.split()
    if len(parts) < 2:
        bot.reply_to(message, "⚠️ Использование: /aban &lt;user_id&gt;")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        bot.reply_to(message, "⚠️ ID должен быть числом.")
        return

    user = get_user_by_id(target_id)
    if not user:
        bot.reply_to(message, "❌ Пользователь не найден.")
        return

    ban_user(target_id)
    logger.info(f"Admin {message.from_user.id} banned user {target_id}")
    bot.reply_to(message, f"🚫 Пользователь #{target_id} заблокирован.")


@bot.message_handler(commands=['aunban'])
@admin_only
def admin_unban(message):
    """Unban a user: /aunban <id>"""
    parts = message.text.split()
    if len(parts) < 2:
        bot.reply_to(message, "⚠️ Использование: /aunban &lt;user_id&gt;")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        bot.reply_to(message, "⚠️ ID должен быть числом.")
        return

    unban_user(target_id)
    logger.info(f"Admin {message.from_user.id} unbanned user {target_id}")
    bot.reply_to(message, f"✅ Пользователь #{target_id} разблокирован.")
