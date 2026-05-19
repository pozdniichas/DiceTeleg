import os
import threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.bot import bot, safe_edit
from bot.middleware import check_rate_limit, check_banned, validate_bet_input
from bot.cabinet import get_cabinet_keyboard
from db.queries import get_or_create_user, update_balance, record_bet, get_leaderboard
from utils.dice import calculate_payout
from utils.logger import get_logger
from utils.emoji import Emoji, e, btn
from config import (
    STREAK_REQUIRED, STREAK_TARGET, STREAK_MULTIPLIER, DEBUG,
    MIN_BET_TON, MAX_BET_TON, MIN_BET_STARS, MAX_BET_STARS, MULTIPLIERS
)

# Path to welcome image (banner)
WELCOME_IMAGE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "welcome.png"
)
# Cache the file_id after first upload to avoid re-uploading every time
_welcome_file_id = None

logger = get_logger(__name__)


# ─── Keyboards ───────────────────────────────────────────────────────────────

def get_main_keyboard():
    markup = InlineKeyboardMarkup()
    markup.row(
        btn("Играть", callback_data="nav_play", icon=Emoji.DICE),
        btn("Дуэль", callback_data="nav_duel", icon=Emoji.TROPHY),
    )
    markup.row(
        btn("Кабинет", callback_data="nav_cabinet", icon=Emoji.PROFILE),
        btn("Бонус", callback_data="nav_daily", icon=Emoji.GIFT),
    )
    markup.row(
        btn("Топ", callback_data="nav_top", icon=Emoji.CHART),
        btn("Друзья", callback_data="nav_referral", icon=Emoji.PEOPLE),
    )
    markup.row(
        btn("Достижения", callback_data="nav_achievements", icon=Emoji.TROPHY),
        btn("Правила", callback_data="nav_help", icon=Emoji.INFO),
    )
    return markup


def get_play_keyboard():
    """Quick-bet buttons for fast gameplay."""
    markup = InlineKeyboardMarkup()
    markup.row(
        btn("0.1 TON", callback_data="qbet_0.1_TON", icon=Emoji.MONEY),
        btn("0.5 TON", callback_data="qbet_0.5_TON", icon=Emoji.MONEY),
        btn("1 TON", callback_data="qbet_1.0_TON", icon=Emoji.MONEY),
    )
    markup.row(
        btn("10 Stars", callback_data="qbet_10_STARS", icon=Emoji.SEND_MONEY),
        btn("50 Stars", callback_data="qbet_50_STARS", icon=Emoji.SEND_MONEY),
        btn("100 Stars", callback_data="qbet_100_STARS", icon=Emoji.SEND_MONEY),
    )
    markup.row(
        btn("Своя ставка", callback_data="nav_custom_bet", icon=Emoji.TAG),
        btn("Меню", callback_data="nav_main", icon=Emoji.HOME),
    )
    return markup


def get_after_bet_keyboard(amount: float, currency: str):
    """Keyboard shown after a bet with 'Play Again' and 'Double' options."""
    markup = InlineKeyboardMarkup()
    double = min(amount * 2, MAX_BET_TON if currency == "TON" else MAX_BET_STARS)
    markup.row(
        btn("Повторить", callback_data=f"qbet_{amount}_{currency}", icon=Emoji.FIRE),
        btn("x2", callback_data=f"qbet_{double}_{currency}", icon=Emoji.CHART),
    )
    markup.row(
        btn("Играть", callback_data="nav_play", icon=Emoji.DICE),
        btn("Меню", callback_data="nav_main", icon=Emoji.HOME),
    )
    return markup


# ─── Text builders ───────────────────────────────────────────────────────────

def get_welcome_text(user):
    return (
        f"{e(Emoji.DICE, '🎲')} <b>DiceRoom — Кости на TON & Stars</b>\n\n"
        f"Никакого 5-го уровня. Никакого Telegram Premium.\n"
        f"Здесь играют <b>все</b> — без ограничений и условий.\n\n"
        f"Бросай кубик, выигрывай крипту — честно,\n"
        f"прозрачно и моментально.\n\n"
        f"{e(Emoji.WALLET, '💎')} <b>{user['balance_ton']:.2f}</b> TON  |  "
        f"{e(Emoji.SEND_MONEY, '⭐')} <b>{user['balance_stars']}</b> Stars\n\n"
        f"{e(Emoji.CHECK, '✅')} <b>Множители:</b> от x0 до x2\n"
        f"{e(Emoji.GIFT, '🔥')} <b>Джекпот:</b> три 🎲6 подряд = x7!\n"
        f"{e(Emoji.DEPOSIT, '💰')} <b>Депозит:</b> TON и Telegram Stars\n\n"
        f"Жми <b>Играть</b> и испытай удачу {e(Emoji.DICE, '🎲')}"
    )


def get_help_text():
    lines = [f"{e(Emoji.INFO, 'ℹ️')} <b>Правила игры</b>\n"]
    lines.append("Сделайте ставку → бросьте кубик → получите выигрыш!\n")
    lines.append("<b>Множители:</b>")
    for face, mult in MULTIPLIERS.items():
        lines.append(f"  🎲 {face} → x{mult}")
    lines.append(
        f"\n{e(Emoji.GIFT, '🔥')} <b>Серия из {STREAK_REQUIRED} 🎲{STREAK_TARGET} подряд = x{STREAK_MULTIPLIER}!</b>"
    )
    lines.append(f"\n<b>Лимиты ставок:</b>")
    lines.append(f"  {e(Emoji.MONEY, '💎')} TON: {MIN_BET_TON} – {MAX_BET_TON}")
    lines.append(f"  {e(Emoji.SEND_MONEY, '⭐️')} Stars: {MIN_BET_STARS} – {MAX_BET_STARS}")
    lines.append(f"\n<b>Команды:</b>")
    lines.append("  /bet &lt;сумма&gt; [TON/STARS] — ставка")
    lines.append("  /cabinet — личный кабинет")
    lines.append("  /top — рейтинг игроков")
    return "\n".join(lines)


# ─── Handlers ────────────────────────────────────────────────────────────────

@bot.message_handler(commands=['start'])
def send_welcome(message):
    global _welcome_file_id
    user_id = message.from_user.id
    user = get_or_create_user(user_id, message.from_user.username, message.from_user.first_name)

    # Detect & save language
    lang_code = getattr(message.from_user, 'language_code', None) or 'ru'
    detected_lang = "en" if lang_code.startswith("en") else "ru"
    from db.database import execute_write
    execute_write("UPDATE users SET language = ? WHERE id = ?", (detected_lang, user_id))

    # Process referral deep-link: /start ref_123456
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            referrer_id = int(args[1][4:])
            from bot.referral import process_referral
            process_referral(user_id, referrer_id, message.from_user.first_name or "")
        except (ValueError, Exception) as ex:
            logger.warning(f"Referral parse error: {ex}")

    text = get_welcome_text(user)
    markup = get_main_keyboard()

    # Try to send welcome image with caption
    try:
        if _welcome_file_id:
            bot.send_photo(
                message.chat.id, _welcome_file_id,
                caption=text, reply_markup=markup
            )
        elif os.path.isfile(WELCOME_IMAGE):
            with open(WELCOME_IMAGE, "rb") as photo:
                sent = bot.send_photo(
                    message.chat.id, photo,
                    caption=text, reply_markup=markup
                )
            _welcome_file_id = sent.photo[-1].file_id
            logger.info(f"Welcome image cached: {_welcome_file_id}")
        else:
            logger.warning(f"Welcome image not found: {WELCOME_IMAGE}")
            bot.send_message(message.chat.id, text, reply_markup=markup)
    except Exception as ex:
        logger.error(f"Failed to send welcome photo: {ex}")
        bot.send_message(message.chat.id, text, reply_markup=markup)


@bot.message_handler(commands=['help'])
def send_help(message):
    bot.send_message(message.chat.id, get_help_text(), reply_markup=get_main_keyboard())


@bot.message_handler(commands=['top'])
def send_leaderboard(message):
    _show_leaderboard(message.chat.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("nav_"))
def handle_navigation(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)

    try:
        if call.data == "nav_main":
            safe_edit(call, get_welcome_text(user), get_main_keyboard())
        elif call.data == "nav_help":
            safe_edit(call, get_help_text(), get_main_keyboard())
        elif call.data == "nav_play":
            text = (
                f"{e(Emoji.DICE, '🎲')} <b>Выберите ставку</b>\n\n"
                f"{e(Emoji.WALLET, '💎')} {user['balance_ton']:.2f} TON  |  "
                f"{e(Emoji.SEND_MONEY, '⭐️')} {user['balance_stars']} Stars\n\n"
                f"Нажмите кнопку быстрой ставки или отправьте:\n"
                f"<code>/bet 1.5 TON</code>"
            )
            safe_edit(call, text, get_play_keyboard())
        elif call.data == "nav_cabinet":
            logger.info(f"Handling nav_cabinet for user {user_id}")
            text = (
                f"{e(Emoji.PROFILE, '👤')} <b>Личный кабинет</b>\n\n"
                f"{e(Emoji.WALLET, '💰')} {user['balance_ton']:.2f} TON\n"
                f"{e(Emoji.SEND_MONEY, '⭐️')} {user['balance_stars']} Stars"
            )
            logger.info(f"nav_cabinet text prepared, calling safe_edit")
            safe_edit(call, text, get_cabinet_keyboard())
            logger.info(f"nav_cabinet safe_edit done")
        elif call.data == "nav_top":
            text = _build_leaderboard_text()
            safe_edit(call, text, get_main_keyboard())
        elif call.data == "nav_custom_bet":
            safe_edit(
                call,
                f"{e(Emoji.TAG, '✏️')} Отправьте ставку командой:\n"
                f"<code>/bet &lt;сумма&gt; [TON/STARS]</code>\n\n"
                f"Пример: <code>/bet 1.5 TON</code> или <code>/bet 50 STARS</code>",
                get_main_keyboard()
            )
        # ─── New feature navigation ─────────────────────────────────
        elif call.data == "nav_daily":
            from bot.daily import show_daily
            show_daily(call)
            return
        elif call.data == "nav_duel":
            from bot.duels import show_duel_menu
            show_duel_menu(call)
            return
        elif call.data == "nav_referral":
            from bot.referral import show_referral
            show_referral(call)
            return
        elif call.data == "nav_achievements":
            from bot.achievements import show_achievements
            show_achievements(call)
            return
        elif call.data == "nav_ton_wallet":
            from bot.ton_connect import show_ton_wallet
            show_ton_wallet(call)
            return
    except Exception as ex:
        logger.warning(f"Navigation error: {ex}")

    bot.answer_callback_query(call.id)


# ─── Quick-bet callback handler ─────────────────────────────────────────────

@bot.callback_query_handler(func=lambda call: call.data.startswith("qbet_"))
def handle_quick_bet(call):
    """Handle quick-bet buttons like qbet_0.5_TON."""
    bot.answer_callback_query(call.id)

    parts = call.data.split("_")
    if len(parts) != 3:
        return

    try:
        amount = float(parts[1])
        currency = parts[2].upper()
    except (ValueError, IndexError):
        return

    _process_bet(call.message.chat.id, call.from_user, amount, currency)


# ─── /bet command ────────────────────────────────────────────────────────────

@bot.message_handler(commands=['cabinet', 'balance'])
def open_cabinet(message):
    user = get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    text = (
        f"{e(Emoji.PROFILE, '�')} <b>Личный кабинет</b>\n\n"
        f"{e(Emoji.WALLET, '�')} {user['balance_ton']:.2f} TON\n"
        f"{e(Emoji.SEND_MONEY, '⭐️')} {user['balance_stars']} Stars"
    )
    bot.send_message(message.chat.id, text, reply_markup=get_cabinet_keyboard())


@bot.message_handler(commands=['bet'])
def place_bet(message):
    _process_bet_command(message)


@bot.message_handler(commands=['getemoji'])
def get_emoji_ids(message):
    """Extract custom_emoji_id from any message containing premium emojis.
    Usage: send a message with premium emojis, then reply to it with /getemoji.
    Or just send /getemoji <emojis> directly with premium emojis in caption."""
    target = message.reply_to_message or message
    entities = (target.entities or []) + (target.caption_entities or [])
    custom_emojis = [ent for ent in entities if ent.type == 'custom_emoji']

    if not custom_emojis:
        bot.reply_to(
            message,
            "❌ В сообщении нет премиум-эмоджи.\n\n"
            "Использование:\n"
            "1. Отправьте сообщение с премиум-эмоджи\n"
            "2. Ответьте на него командой <code>/getemoji</code>"
        )
        return

    text_src = target.text or target.caption or ""
    lines = [f"{e(em.custom_emoji_id, '?')} <code>{em.custom_emoji_id}</code>" for em in custom_emojis]

    reply = (
        f"<b>Найдено {len(custom_emojis)} премиум-эмоджи:</b>\n\n"
        + "\n".join(lines)
    )
    bot.reply_to(message, reply)


# ─── Core bet logic (reused by /bet and quick-bet buttons) ───────────────────

def _process_bet_command(message):
    """Entry point for /bet <amount> [currency]."""
    amount, currency, err = validate_bet_input(message.text)
    if err:
        bot.reply_to(message, err)
        return
    _process_bet(message.chat.id, message.from_user, amount, currency)


def _process_bet(chat_id: int, from_user, amount: float, currency: str):
    """Core bet processing logic shared by command and inline buttons."""
    user_id = from_user.id
    user = get_or_create_user(user_id, from_user.username, from_user.first_name)

    # Ban check
    banned, ban_msg = check_banned(user)
    if banned:
        bot.send_message(chat_id, ban_msg)
        return

    # Validate amount bounds (in case called from quick-bet)
    if currency == "TON" and (amount < MIN_BET_TON or amount > MAX_BET_TON):
        bot.send_message(chat_id, f"{e(Emoji.CROSS, '⚠️')} Ставка TON: {MIN_BET_TON} – {MAX_BET_TON}")
        return
    if currency == "STARS":
        amount = int(amount)
        if amount < MIN_BET_STARS or amount > MAX_BET_STARS:
            bot.send_message(chat_id, f"{e(Emoji.CROSS, '⚠️')} Ставка Stars: {MIN_BET_STARS} – {MAX_BET_STARS}")
            return

    # Balance check
    col = "balance_ton" if currency == "TON" else "balance_stars"
    if user[col] < amount:
        bot.send_message(
            chat_id,
            f"{e(Emoji.CROSS, '⚠️')} <b>Недостаточно средств</b>\n\n"
            f"Баланс: <b>{user[col]:.2f if currency == 'TON' else user[col]}</b> {currency}\n"
            f"Ставка: <b>{amount}</b> {currency}"
        )
        return

    # Rate limit
    allowed, limit_msg = check_rate_limit(user)
    if not allowed:
        bot.send_message(chat_id, f"{e(Emoji.CLOCK, '⏳')} {limit_msg}")
        return

    # Streak logic
    current_streak = user['streak_count']
    if current_streak > 0:
        if user['current_streak_bet'] != amount or user['current_streak_currency'] != currency:
            current_streak = 0

    # Deduct bet
    update_balance(user_id, currency, -amount)
    sym = "TON" if currency == "TON" else "Stars"

    # Send dice
    dice_msg = bot.send_dice(chat_id)
    result = dice_msg.dice.value

    # Calculate payout
    payout, multiplier, new_streak = calculate_payout(amount, result, current_streak)

    # Record bet
    record_bet(user_id, amount, currency, result, multiplier, payout, new_streak)

    # Credit winnings
    if payout > 0:
        update_balance(user_id, currency, payout)

    # Check achievements (async, non-blocking)
    def _check_ach():
        try:
            from bot.achievements import check_achievements_after_bet
            from db.queries import get_user_stats
            stats = get_user_stats(user_id)
            if stats:
                lang = user.get("language", "ru")
                check_achievements_after_bet(user_id, stats, amount, multiplier, new_streak, lang)
        except Exception:
            pass
    threading.Thread(target=_check_ach, daemon=True).start()

    # Wait for dice animation, then send result
    def _send_result():
        import time
        time.sleep(4)

        # Refresh balance
        updated_user = get_or_create_user(user_id)
        bal_ton = updated_user['balance_ton']
        bal_stars = updated_user['balance_stars']

        if payout > 0:
            profit = payout - amount
            if multiplier == STREAK_MULTIPLIER:
                reply = (
                    f"{e(Emoji.GIFT, '�')} <b>ДЖЕКПОТ! Серия из {STREAK_REQUIRED} шестёрок!</b>\n\n"
                    f"{e(Emoji.CHECK, '💰')} Выигрыш: <b>{payout:.2f} {sym}</b> (x{multiplier})\n"
                    f"Профит: <b>+{profit:.2f} {sym}</b>"
                )
            else:
                reply = (
                    f"{e(Emoji.CHECK, '🎉')} <b>Выигрыш: {payout:.2f} {sym}</b> (x{multiplier})\n"
                    f"Профит: <b>+{profit:.2f} {sym}</b>"
                )
            if new_streak > 0:
                reply += f"\n\n{e(Emoji.FIRE, '🔥')} Серия: <b>{new_streak}/{STREAK_REQUIRED}</b> 🎲"
        else:
            reply = f"{e(Emoji.CROSS, '😢')} <b>Не повезло.</b> -{amount:.2f} {sym}"

        reply += (
            f"\n\n{e(Emoji.WALLET, '💰')} "
            f"<b>{bal_ton:.2f}</b> TON | <b>{bal_stars}</b> Stars"
        )

        try:
            bot.send_message(
                chat_id, reply,
                reply_to_message_id=dice_msg.message_id,
                reply_markup=get_after_bet_keyboard(amount, currency)
            )
        except Exception as ex:
            logger.error(f"Failed to send bet result: {ex}")

    threading.Thread(target=_send_result, daemon=True).start()


# ─── Leaderboard ─────────────────────────────────────────────────────────────

def _build_leaderboard_text() -> str:
    leaders = get_leaderboard(10)
    if not leaders:
        return f"{e(Emoji.TROPHY, '🏆')} <b>Рейтинг</b>\n\n<i>Пока нет игроков.</i>"

    text = f"{e(Emoji.TROPHY, '🏆')} <b>Топ-10 игроков</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    for i, p in enumerate(leaders):
        prefix = medals[i] if i < 3 else f" {i+1}."
        name = p.get("first_name") or p.get("username") or f"id{p['id']}"
        text += f"{prefix} <b>{name}</b> — {p['net_profit']:.2f} TON ({p['total_bets']} игр)\n"
    return text


def _show_leaderboard(chat_id: int):
    bot.send_message(chat_id, _build_leaderboard_text(), reply_markup=get_main_keyboard())


# ─── Debug commands (only if DEBUG=True) ─────────────────────────────────────

if DEBUG:
    @bot.message_handler(commands=['debug_deposit_ton'])
    def debug_deposit(message):
        from bot.middleware import is_admin
        if not is_admin(message.from_user.id):
            return
        update_balance(message.from_user.id, "TON", 10.0)
        bot.reply_to(message, f"{e(Emoji.CHECK, '✅')} +10 TON (debug)")

    @bot.message_handler(commands=['debug_deposit_stars'])
    def debug_deposit_stars(message):
        from bot.middleware import is_admin
        if not is_admin(message.from_user.id):
            return
        update_balance(message.from_user.id, "STARS", 1000)
        bot.reply_to(message, f"{e(Emoji.CHECK, '✅')} +1000 Stars (debug)")
