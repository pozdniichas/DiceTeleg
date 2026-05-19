"""
PvP Duel system.
Two players bet the same amount, both roll dice, highest wins the pot.
"""
import threading
from telebot.types import InlineKeyboardMarkup
from bot.bot import bot, safe_edit
from db.database import execute_write, execute_read, execute_read_one
from db.queries import get_or_create_user, update_balance, record_transaction
from utils.emoji import Emoji, e, btn
from utils.i18n import t
from utils.logger import get_logger

logger = get_logger(__name__)

# Duel config
DUEL_AMOUNTS_TON = [0.5, 1.0, 5.0]
DUEL_AMOUNTS_STARS = [50, 100, 500]
DUEL_EXPIRE_MINUTES = 30


def get_duel_menu_keyboard(lang: str = "ru"):
    markup = InlineKeyboardMarkup()
    markup.row(
        btn(t("btn_duel_create", lang), callback_data="duel_create", icon=Emoji.DICE),
        btn(t("btn_duel_list", lang), callback_data="duel_list", icon=Emoji.CHART),
    )
    markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))
    return markup


def show_duel_menu(call):
    user = get_or_create_user(call.from_user.id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    # Count open duels
    row = execute_read_one("SELECT COUNT(*) as cnt FROM duels WHERE status = 'waiting'")
    open_count = row['cnt'] if row else 0

    text = (
        f"{e(Emoji.DICE, '⚔️')} <b>{t('duel_title', lang)}</b>\n\n"
        f"Два игрока ставят одинаковую сумму.\n"
        f"Оба бросают кубик — кто выше, забирает банк!\n\n"
        f"Открытых дуэлей: <b>{open_count}</b>"
    )
    safe_edit(call, text, get_duel_menu_keyboard(lang))
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "duel_create")
def duel_create(call):
    user = get_or_create_user(call.from_user.id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    markup = InlineKeyboardMarkup()
    for amt in DUEL_AMOUNTS_TON:
        markup.row(btn(f"{amt} TON", callback_data=f"duel_new_{amt}_TON", icon=Emoji.MONEY))
    for amt in DUEL_AMOUNTS_STARS:
        markup.row(btn(f"{amt} Stars", callback_data=f"duel_new_{amt}_STARS", icon=Emoji.SEND_MONEY))
    markup.row(btn(t("btn_back", lang), callback_data="nav_duel", icon=Emoji.BACK))

    text = f"{e(Emoji.DICE, '⚔️')} <b>{t('duel_create_title', lang)}</b>\n\nВыберите сумму дуэли:"
    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("duel_new_"))
def duel_new(call):
    """Create a new duel: duel_new_<amount>_<currency>"""
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")
    chat_id = call.message.chat.id

    parts = call.data.split("_")
    try:
        amount = float(parts[2])
        currency = parts[3].upper()
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "Error", show_alert=True)
        return

    # Balance check
    col = "balance_ton" if currency == "TON" else "balance_stars"
    if user[col] < amount:
        bot.answer_callback_query(call.id, t("insufficient_funds", lang), show_alert=True)
        return

    # Deduct amount
    update_balance(user_id, currency, -amount)

    # Create duel
    execute_write(
        "INSERT INTO duels (creator_id, amount, currency, status) VALUES (?, ?, ?, 'waiting')",
        (user_id, amount, currency)
    )
    duel = execute_read_one(
        "SELECT id FROM duels WHERE creator_id = ? AND status = 'waiting' ORDER BY id DESC LIMIT 1",
        (user_id,)
    )
    duel_id = duel['id'] if duel else 0

    logger.info(f"Duel #{duel_id} created by {user_id}: {amount} {currency}")

    sym = "TON" if currency == "TON" else "Stars"
    text = (
        f"{e(Emoji.DICE, '⚔️')} <b>Дуэль #{duel_id}</b>\n\n"
        f"Ставка: <b>{amount} {sym}</b>\n"
        f"{e(Emoji.CLOCK, '⏳')} {t('duel_waiting', lang)}\n\n"
        f"<i>Поделитесь ссылкой на дуэль или ждите соперника.</i>"
    )
    markup = InlineKeyboardMarkup()
    markup.row(btn("Отменить дуэль", callback_data=f"duel_cancel_{duel_id}", icon=Emoji.CROSS))
    markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))

    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "duel_list")
def duel_list(call):
    user = get_or_create_user(call.from_user.id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    duels = execute_read(
        "SELECT d.id, d.amount, d.currency, d.creator_id, u.first_name "
        "FROM duels d JOIN users u ON d.creator_id = u.id "
        "WHERE d.status = 'waiting' ORDER BY d.id DESC LIMIT 10"
    )

    if not duels:
        text = f"{e(Emoji.DICE, '⚔️')} <b>{t('duel_title', lang)}</b>\n\n<i>{t('duel_no_open', lang)}</i>"
        markup = InlineKeyboardMarkup()
        markup.row(btn(t("btn_duel_create", lang), callback_data="duel_create", icon=Emoji.DICE))
        markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))
    else:
        text = f"{e(Emoji.DICE, '⚔️')} <b>Открытые дуэли:</b>\n\n"
        markup = InlineKeyboardMarkup()
        for d in duels:
            d = dict(d)
            sym = "TON" if d['currency'] == "TON" else "Stars"
            name = d.get('first_name', '???')
            label = f"{d['amount']} {sym} — {name}"
            markup.row(btn(label, callback_data=f"duel_join_{d['id']}", icon=Emoji.DICE))
        markup.row(btn(t("btn_back", lang), callback_data="nav_duel", icon=Emoji.BACK))

    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("duel_join_"))
def duel_join(call):
    """Join an existing duel."""
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")
    chat_id = call.message.chat.id

    try:
        duel_id = int(call.data.split("_")[2])
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "Error", show_alert=True)
        return

    # Get duel
    duel = execute_read_one(
        "SELECT * FROM duels WHERE id = ? AND status = 'waiting'", (duel_id,)
    )
    if not duel:
        bot.answer_callback_query(call.id, "Дуэль не найдена или уже завершена.", show_alert=True)
        return

    duel = dict(duel)

    # Can't duel yourself
    if duel['creator_id'] == user_id:
        bot.answer_callback_query(call.id, t("duel_own", lang), show_alert=True)
        return

    # Balance check
    col = "balance_ton" if duel['currency'] == "TON" else "balance_stars"
    if user[col] < duel['amount']:
        bot.answer_callback_query(call.id, t("insufficient_funds", lang), show_alert=True)
        return

    # Deduct from opponent
    update_balance(user_id, duel['currency'], -duel['amount'])

    # Update duel
    execute_write(
        "UPDATE duels SET opponent_id = ?, status = 'rolling' WHERE id = ? AND status = 'waiting'",
        (user_id, duel_id)
    )

    bot.answer_callback_query(call.id, t("duel_accepted", lang))

    # Both players roll dice
    sym = "TON" if duel['currency'] == "TON" else "Stars"
    text = (
        f"{e(Emoji.DICE, '⚔️')} <b>Дуэль #{duel_id}</b>\n\n"
        f"Ставка: <b>{duel['amount']} {sym}</b>\n"
        f"Бросаем кости..."
    )
    try:
        bot.edit_message_text(text, chat_id, call.message.message_id)
    except:
        pass

    # Roll dice for both
    dice1 = bot.send_dice(chat_id)
    dice2 = bot.send_dice(chat_id)

    creator_roll = dice1.dice.value
    opponent_roll = dice2.dice.value

    # Determine winner after animation
    def _resolve():
        import time
        time.sleep(4)

        pot = duel['amount'] * 2
        if creator_roll > opponent_roll:
            winner_id = duel['creator_id']
            loser_id = user_id
        elif opponent_roll > creator_roll:
            winner_id = user_id
            loser_id = duel['creator_id']
        else:
            winner_id = None  # Draw

        # Update duel record
        execute_write(
            "UPDATE duels SET creator_roll = ?, opponent_roll = ?, winner_id = ?, status = 'done' WHERE id = ?",
            (creator_roll, opponent_roll, winner_id, duel_id)
        )

        if winner_id:
            update_balance(winner_id, duel['currency'], pot)
            record_transaction(winner_id, "bonus", pot, duel['currency'], f"Duel #{duel_id} win")

            result_text = (
                f"{e(Emoji.TROPHY, '🏆')} <b>Дуэль #{duel_id} — Результат</b>\n\n"
                f"🎲 Создатель: <b>{creator_roll}</b>\n"
                f"🎲 Соперник: <b>{opponent_roll}</b>\n\n"
                f"Банк <b>{pot} {sym}</b> → "
                f"{'Создатель' if winner_id == duel['creator_id'] else 'Соперник'} побеждает!"
            )
        else:
            # Draw — return bets
            update_balance(duel['creator_id'], duel['currency'], duel['amount'])
            update_balance(user_id, duel['currency'], duel['amount'])
            result_text = (
                f"{e(Emoji.DICE, '🤝')} <b>Дуэль #{duel_id} — Ничья!</b>\n\n"
                f"🎲 Создатель: <b>{creator_roll}</b>\n"
                f"🎲 Соперник: <b>{opponent_roll}</b>\n\n"
                f"Ставки возвращены."
            )

        markup = InlineKeyboardMarkup()
        markup.row(
            btn(t("btn_duel", lang), callback_data="nav_duel", icon=Emoji.DICE),
            btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME),
        )

        try:
            bot.send_message(chat_id, result_text, reply_markup=markup)
        except Exception as ex:
            logger.error(f"Duel result send error: {ex}")

        # Also notify creator if they're in a different chat
        if duel['creator_id'] != user_id:
            try:
                bot.send_message(duel['creator_id'], result_text, reply_markup=markup)
            except:
                pass

        # Achievement check
        if winner_id:
            from bot.achievements import unlock_achievement
            unlock_achievement(winner_id, "duel_win", lang)

    threading.Thread(target=_resolve, daemon=True).start()


@bot.callback_query_handler(func=lambda call: call.data.startswith("duel_cancel_"))
def duel_cancel(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    try:
        duel_id = int(call.data.split("_")[2])
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "Error", show_alert=True)
        return

    duel = execute_read_one(
        "SELECT * FROM duels WHERE id = ? AND creator_id = ? AND status = 'waiting'",
        (duel_id, user_id)
    )
    if not duel:
        bot.answer_callback_query(call.id, "Дуэль не найдена.", show_alert=True)
        return

    duel = dict(duel)
    # Return bet
    update_balance(user_id, duel['currency'], duel['amount'])
    execute_write("UPDATE duels SET status = 'cancelled' WHERE id = ?", (duel_id,))

    text = f"{e(Emoji.CHECK, '✅')} {t('duel_cancelled', lang)}"
    markup = InlineKeyboardMarkup()
    markup.row(btn(t("btn_duel", lang), callback_data="nav_duel", icon=Emoji.DICE))
    markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))

    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)
