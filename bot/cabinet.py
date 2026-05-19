from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.bot import bot, safe_edit
from db.queries import (
    get_or_create_user, get_last_bets, get_transactions, get_user_stats
)
from utils.logger import get_logger
from utils.emoji import Emoji, e, btn

logger = get_logger(__name__)


def get_cabinet_keyboard():
    markup = InlineKeyboardMarkup()
    markup.row(
        btn("Баланс", callback_data="cab_balance", icon=Emoji.WALLET),
        btn("Статистика", callback_data="cab_stats", icon=Emoji.CHART),
    )
    markup.row(
        btn("История ставок", callback_data="cab_history", icon=Emoji.CALENDAR),
        btn("Транзакции", callback_data="cab_transactions", icon=Emoji.MONEY),
    )
    markup.row(
        btn("Пополнить", callback_data="cab_deposit", icon=Emoji.DEPOSIT),
        btn("Кошелёк TON", callback_data="nav_ton_wallet", icon=Emoji.WALLET),
    )
    markup.row(
        btn("Назад в меню", callback_data="nav_main", icon=Emoji.HOME),
    )
    return markup


@bot.callback_query_handler(func=lambda call: call.data.startswith("cab_"))
def handle_cabinet_callback(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)

    try:
        if call.data == "cab_balance":
            text = (
                f"{e(Emoji.WALLET, '📊')} <b>Ваш баланс</b>\n\n"
                f"{e(Emoji.MONEY, '💎')} <b>{user['balance_ton']:.2f}</b> TON\n"
                f"{e(Emoji.SEND_MONEY, '⭐️')} <b>{user['balance_stars']}</b> Stars\n\n"
                f"<i>ID: {user_id}</i>"
            )
            safe_edit(call, text, get_cabinet_keyboard())

        elif call.data == "cab_stats":
            stats = get_user_stats(user_id)
            if not stats or stats.get("total_bets", 0) == 0:
                text = f"{e(Emoji.CHART, '📈')} <b>Статистика</b>\n\n<i>Вы ещё не сделали ни одной ставки.</i>"
            else:
                net = stats["net_profit"]
                trend = Emoji.CHECK if net >= 0 else Emoji.CROSS
                text = (
                    f"{e(Emoji.CHART, '📈')} <b>Ваша статистика</b>\n\n"
                    f"{e(Emoji.DICE, '🎲')} Всего ставок: <b>{stats['total_bets']}</b>\n"
                    f"{e(Emoji.CHECK, '✅')} Выиграно: <b>{stats['total_won']:.2f}</b>\n"
                    f"{e(Emoji.CROSS, '❌')} Проиграно: <b>{stats['total_lost']:.2f}</b>\n"
                    f"{e(trend, '💹')} Чистая прибыль: <b>{net:+.2f}</b>"
                )
            safe_edit(call, text, get_cabinet_keyboard())

        elif call.data == "cab_history":
            bets = get_last_bets(user_id, limit=10)
            if not bets:
                text = f"{e(Emoji.CALENDAR, '📜')} <b>История ставок</b>\n\n<i>У вас пока нет ставок.</i>"
            else:
                text = f"{e(Emoji.CALENDAR, '📜')} <b>Последние 10 ставок:</b>\n\n"
                for b in bets:
                    sym = "TON" if b['currency'] == "TON" else "Stars"
                    if b['payout'] > 0:
                        result_text = f"{e(Emoji.CHECK, '✅')} +{b['profit']:.2f} {sym} (x{b['multiplier']})"
                    else:
                        result_text = f"{e(Emoji.CROSS, '❌')} -{b['amount']:.2f} {sym}"
                    text += f"🎲{b['result']} | {result_text}\n"
            safe_edit(call, text, get_cabinet_keyboard())

        elif call.data == "cab_transactions":
            txs = get_transactions(user_id, limit=10)
            if not txs:
                text = f"{e(Emoji.MONEY, '💳')} <b>Транзакции</b>\n\n<i>Нет транзакций.</i>"
            else:
                text = f"{e(Emoji.MONEY, '💳')} <b>Последние транзакции:</b>\n\n"
                type_icons = {
                    "deposit": Emoji.DEPOSIT,
                    "withdrawal": Emoji.SEND_MONEY,
                    "bonus": Emoji.GIFT,
                }
                for tx in txs:
                    icon_id = type_icons.get(tx['type'], Emoji.MONEY)
                    sym = "TON" if tx['currency'] == "TON" else "Stars"
                    desc = f" — {tx['description']}" if tx.get('description') else ""
                    text += f"{e(icon_id, '•')} {tx['amount']:.2f} {sym}{desc}\n"
            safe_edit(call, text, get_cabinet_keyboard())

        elif call.data == "cab_deposit":
            markup = InlineKeyboardMarkup()
            markup.row(
                btn("Пополнить TON", callback_data="dep_ton", icon=Emoji.MONEY),
                btn("Пополнить Stars", callback_data="dep_stars", icon=Emoji.SEND_MONEY),
            )
            markup.row(btn("Назад", callback_data="nav_cabinet", icon=Emoji.BACK))
            text = (
                f"{e(Emoji.DEPOSIT, '💰')} <b>Пополнение баланса</b>\n\n"
                f"Выберите способ пополнения:"
            )
            safe_edit(call, text, markup)

    except Exception as ex:
        logger.warning(f"Cabinet callback error: {ex}")

    bot.answer_callback_query(call.id)
