from telebot.types import LabeledPrice, InlineKeyboardMarkup, InlineKeyboardButton
from bot.bot import bot
from db.queries import update_balance, record_transaction, get_or_create_user
from config import DEBUG
from utils.logger import get_logger
from utils.emoji import Emoji, e, btn

logger = get_logger(__name__)

# Stars deposit options
STARS_OPTIONS = [
    (50, "50 Stars"),
    (100, "100 Stars"),
    (500, "500 Stars"),
]


@bot.callback_query_handler(func=lambda call: call.data.startswith("dep_"))
def handle_deposit(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    if call.data == "dep_ton":
        text = (
            f"{e(Emoji.MONEY, '💎')} <b>Пополнение TON</b>\n\n"
            f"Для пополнения переведите TON на кошелёк:\n"
            f"<code>UQD...ваш_адрес_кошелька...</code>\n\n"
            f"В комментарии укажите ваш ID: <code>{call.from_user.id}</code>\n\n"
            f"<i>Средства зачислятся автоматически в течение 1-5 минут.</i>"
        )
        if DEBUG:
            text += f"\n\n{e(Emoji.SETTINGS, '🛠')} <b>DEBUG:</b> /debug_deposit_ton — начислить 10 TON."

        markup = InlineKeyboardMarkup()
        markup.row(btn("Назад", callback_data="cab_deposit", icon=Emoji.BACK))
        bot.send_message(chat_id, text, reply_markup=markup)

    elif call.data == "dep_stars":
        markup = InlineKeyboardMarkup()
        for amount, label in STARS_OPTIONS:
            markup.row(btn(
                label, callback_data=f"pay_stars_{amount}", icon=Emoji.SEND_MONEY
            ))
        markup.row(btn("Назад", callback_data="cab_deposit", icon=Emoji.BACK))
        bot.send_message(
            chat_id,
            f"{e(Emoji.SEND_MONEY, '⭐️')} <b>Пополнение Stars</b>\n\nВыберите сумму:",
            reply_markup=markup
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_stars_"))
def handle_stars_payment(call):
    """Send invoice for Stars payment."""
    bot.answer_callback_query(call.id)

    try:
        amount = int(call.data.split("_")[-1])
    except (ValueError, IndexError):
        return

    chat_id = call.message.chat.id
    prices = [LabeledPrice(label=f"{amount} Stars", amount=amount)]

    try:
        bot.send_invoice(
            chat_id,
            title="Пополнение Stars",
            description=f"Пополнение баланса на {amount} Stars",
            invoice_payload=f"deposit_stars_{amount}_{call.from_user.id}",
            provider_token="",
            currency="XTR",
            prices=prices
        )
    except Exception as ex:
        logger.error(f"Invoice send error: {ex}")
        bot.send_message(chat_id, f"{e(Emoji.CROSS, '❌')} Ошибка при создании платежа. Попробуйте позже.")


@bot.pre_checkout_query_handler(func=lambda query: True)
def checkout(pre_checkout_query):
    """Validate pre-checkout query."""
    try:
        bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)
    except Exception as ex:
        logger.error(f"Pre-checkout error: {ex}")
        bot.answer_pre_checkout_query(
            pre_checkout_query.id, ok=False,
            error_message="Произошла ошибка. Попробуйте ещё раз."
        )


@bot.message_handler(content_types=['successful_payment'])
def got_payment(message):
    """Handle successful payment and credit balance."""
    user_id = message.from_user.id
    payment = message.successful_payment
    amount = payment.total_amount
    currency = payment.currency

    if currency == "XTR":
        # Credit Stars to user balance
        update_balance(user_id, "STARS", amount)
        record_transaction(
            user_id, "deposit", amount, "STARS",
            description=f"Telegram Stars deposit",
            tx_id=payment.telegram_payment_charge_id if hasattr(payment, 'telegram_payment_charge_id') else None
        )
        logger.info(f"User {user_id} deposited {amount} Stars")

        # Get updated balance
        user = get_or_create_user(user_id)
        bot.send_message(
            message.chat.id,
            f"{e(Emoji.CHECK, '✅')} <b>Баланс пополнен!</b>\n\n"
            f"Зачислено: <b>{amount}</b> Stars\n"
            f"Текущий баланс: <b>{user['balance_stars']}</b> Stars"
        )
