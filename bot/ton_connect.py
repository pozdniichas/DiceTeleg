"""
TON wallet linking and withdrawal system.
Users link their TON wallet address and can request withdrawals.
"""
import re
from telebot.types import InlineKeyboardMarkup, ForceReply
from bot.bot import bot, safe_edit
from db.database import execute_write, execute_read, execute_read_one
from db.queries import get_or_create_user, update_balance, record_transaction
from utils.emoji import Emoji, e, btn
from utils.i18n import t
from utils.logger import get_logger

logger = get_logger(__name__)

# TON config
MIN_WITHDRAWAL_TON = 1.0
WITHDRAWAL_FEE = 0.05  # 5% fee

# TON address regex (raw or user-friendly)
TON_ADDRESS_REGEX = re.compile(r'^(UQ|EQ|0:|kQ)[A-Za-z0-9_\-]{46,48}$')


def is_valid_ton_address(address: str) -> bool:
    """Basic validation of TON wallet address."""
    address = address.strip()
    if len(address) < 48:
        return False
    if TON_ADDRESS_REGEX.match(address):
        return True
    # Also accept raw format
    if len(address) == 48 and address.replace('-', '').replace('_', '').isalnum():
        return True
    return False


def show_ton_wallet(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    wallet = user.get("ton_wallet")

    if wallet:
        text = (
            f"{e(Emoji.WALLET, '👛')} <b>{t('ton_wallet_title', lang)}</b>\n\n"
            f"{t('ton_wallet_set', lang, addr=wallet)}\n\n"
            f"{e(Emoji.MONEY, '💎')} Баланс: <b>{user['balance_ton']:.2f}</b> TON"
        )
        markup = InlineKeyboardMarkup()
        markup.row(btn(t("btn_withdraw", lang), callback_data="ton_withdraw", icon=Emoji.SEND_MONEY))
        markup.row(btn("Изменить кошелёк", callback_data="ton_set_wallet", icon=Emoji.SETTINGS))
        markup.row(btn(t("btn_back", lang), callback_data="nav_cabinet", icon=Emoji.BACK))
    else:
        text = (
            f"{e(Emoji.WALLET, '👛')} <b>{t('ton_wallet_title', lang)}</b>\n\n"
            f"{t('ton_wallet_not_set', lang)}"
        )
        markup = InlineKeyboardMarkup()
        markup.row(btn("Привязать кошелёк", callback_data="ton_set_wallet", icon=Emoji.WALLET))
        markup.row(btn(t("btn_back", lang), callback_data="nav_cabinet", icon=Emoji.BACK))

    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "ton_set_wallet")
def ton_set_wallet_prompt(call):
    user = get_or_create_user(call.from_user.id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    text = (
        f"{e(Emoji.WALLET, '👛')} Отправьте адрес вашего TON-кошелька\n\n"
        f"<i>Поддерживаются: Tonkeeper, TON Space, MyTonWallet</i>\n"
        f"<i>Формат: UQ... или EQ...</i>"
    )
    bot.send_message(
        call.message.chat.id, text,
        reply_markup=ForceReply(selective=True, input_field_placeholder="UQ...")
    )
    bot.register_next_step_handler_by_chat_id(call.message.chat.id, _save_wallet)
    bot.answer_callback_query(call.id)


def _save_wallet(message):
    """Save the TON wallet address."""
    user_id = message.from_user.id
    address = message.text.strip() if message.text else ""

    if not is_valid_ton_address(address):
        bot.reply_to(message, f"{e(Emoji.CROSS, '❌')} {t('ton_wallet_invalid', 'ru')}")
        return

    execute_write("UPDATE users SET ton_wallet = ? WHERE id = ?", (address, user_id))
    logger.info(f"User {user_id} set TON wallet: {address}")

    markup = InlineKeyboardMarkup()
    markup.row(btn("Кошелёк", callback_data="nav_ton_wallet", icon=Emoji.WALLET))
    markup.row(btn("Меню", callback_data="nav_main", icon=Emoji.HOME))
    bot.reply_to(message, f"{e(Emoji.CHECK, '✅')} {t('ton_wallet_saved', 'ru')}", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == "ton_withdraw")
def ton_withdraw_prompt(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    if not user.get("ton_wallet"):
        bot.answer_callback_query(call.id, "Сначала привяжите кошелёк!", show_alert=True)
        return

    if user['balance_ton'] < MIN_WITHDRAWAL_TON:
        bot.answer_callback_query(
            call.id,
            t("ton_withdraw_min", lang, min=MIN_WITHDRAWAL_TON),
            show_alert=True
        )
        return

    text = (
        f"{e(Emoji.SEND_MONEY, '💸')} <b>{t('ton_withdraw_title', lang)}</b>\n\n"
        f"Доступно: <b>{user['balance_ton']:.2f}</b> TON\n"
        f"Комиссия: <b>{int(WITHDRAWAL_FEE * 100)}%</b>\n"
        f"Минимум: <b>{MIN_WITHDRAWAL_TON}</b> TON\n\n"
        f"Отправьте сумму для вывода:"
    )
    bot.send_message(
        call.message.chat.id, text,
        reply_markup=ForceReply(selective=True, input_field_placeholder=f"{MIN_WITHDRAWAL_TON}")
    )
    bot.register_next_step_handler_by_chat_id(call.message.chat.id, _process_withdrawal)
    bot.answer_callback_query(call.id)


def _process_withdrawal(message):
    """Process withdrawal amount."""
    user_id = message.from_user.id
    user = get_or_create_user(user_id)

    try:
        amount = float(message.text.strip())
    except (ValueError, TypeError, AttributeError):
        bot.reply_to(message, f"{e(Emoji.CROSS, '❌')} Введите число.")
        return

    if amount < MIN_WITHDRAWAL_TON:
        bot.reply_to(message, f"{e(Emoji.CROSS, '❌')} Минимум: {MIN_WITHDRAWAL_TON} TON")
        return

    if amount > user['balance_ton']:
        bot.reply_to(message, f"{e(Emoji.CROSS, '❌')} Недостаточно средств.")
        return

    wallet = user.get("ton_wallet")
    if not wallet:
        bot.reply_to(message, f"{e(Emoji.CROSS, '❌')} Кошелёк не привязан.")
        return

    # Deduct from balance
    update_balance(user_id, "TON", -amount)

    # Create withdrawal request
    fee = amount * WITHDRAWAL_FEE
    net_amount = amount - fee

    execute_write(
        "INSERT INTO withdrawals (user_id, amount, currency, wallet_address, status) VALUES (?, ?, 'TON', ?, 'pending')",
        (user_id, net_amount, wallet)
    )
    record_transaction(user_id, "withdrawal", amount, "TON", f"Withdrawal to {wallet[:8]}...{wallet[-4:]}")

    logger.info(f"Withdrawal request: user={user_id}, amount={net_amount} TON, wallet={wallet}")

    markup = InlineKeyboardMarkup()
    markup.row(btn("Меню", callback_data="nav_main", icon=Emoji.HOME))
    bot.reply_to(
        message,
        f"{e(Emoji.CHECK, '✅')} {t('ton_withdraw_sent', 'ru', amount=f'{net_amount:.2f}')}\n\n"
        f"Кошелёк: <code>{wallet}</code>\n"
        f"Комиссия: {fee:.2f} TON",
        reply_markup=markup
    )
