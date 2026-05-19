"""
Achievement system.
Tracks player milestones and awards badges with notifications.
"""
from telebot.types import InlineKeyboardMarkup
from bot.bot import bot, safe_edit
from db.database import execute_write, execute_read, execute_read_one
from db.queries import get_or_create_user
from utils.emoji import Emoji, e, btn
from utils.i18n import t
from utils.logger import get_logger

logger = get_logger(__name__)

# Achievement definitions: key -> (icon_emoji_id, name_ru, name_en, description_ru, description_en)
ACHIEVEMENTS = {
    "first_bet": (Emoji.DICE, "Первая ставка", "First Bet",
                  "Сделать первую ставку", "Place your first bet"),
    "first_win": (Emoji.CHECK, "Первый выигрыш", "First Win",
                  "Выиграть впервые", "Win for the first time"),
    "high_roller": (Emoji.MONEY, "Хай-роллер", "High Roller",
                    "Сделать ставку 10+ TON", "Bet 10+ TON"),
    "streak_master": (Emoji.FIRE, "Серийный", "Streak Master",
                      "Собрать серию из 2+ шестёрок", "Get a streak of 2+ sixes"),
    "jackpot": (Emoji.GIFT, "Джекпот!", "Jackpot!",
                "Выбить джекпот x7", "Hit the x7 jackpot"),
    "bets_10": (Emoji.CHART, "10 ставок", "10 Bets",
                "Сделать 10 ставок", "Place 10 bets"),
    "bets_50": (Emoji.CHART, "50 ставок", "50 Bets",
                "Сделать 50 ставок", "Place 50 bets"),
    "bets_100": (Emoji.TROPHY, "100 ставок", "100 Bets",
                 "Сделать 100 ставок", "Place 100 bets"),
    "profit_10": (Emoji.WALLET, "Профит 10 TON", "10 TON Profit",
                  "Чистая прибыль 10+ TON", "Net profit 10+ TON"),
    "referrer_5": (Emoji.PEOPLE, "Амбассадор", "Ambassador",
                   "Пригласить 5 друзей", "Invite 5 friends"),
    "daily_7": (Emoji.FIRE, "Неделя подряд", "Week Streak",
                "Забирать бонус 7 дней подряд", "Claim daily bonus 7 days in a row"),
    "duel_win": (Emoji.TROPHY, "Дуэлянт", "Duelist",
                 "Выиграть первую дуэль", "Win your first duel"),
}


def unlock_achievement(user_id: int, key: str, lang: str = "ru") -> bool:
    """Try to unlock an achievement. Returns True if newly unlocked."""
    if key not in ACHIEVEMENTS:
        return False

    # Check if already unlocked
    existing = execute_read_one(
        "SELECT 1 FROM achievements WHERE user_id = ? AND achievement_key = ?",
        (user_id, key)
    )
    if existing:
        return False

    # Unlock
    try:
        execute_write(
            "INSERT INTO achievements (user_id, achievement_key) VALUES (?, ?)",
            (user_id, key)
        )
    except Exception:
        return False

    ach = ACHIEVEMENTS[key]
    icon_id = ach[0]
    name = ach[1] if lang == "ru" else ach[2]
    desc = ach[3] if lang == "ru" else ach[4]

    logger.info(f"Achievement unlocked: {user_id} -> {key}")

    # Notify user
    try:
        text = (
            f"{e(icon_id, '🏅')} <b>{t('ach_unlocked', lang)}</b>\n\n"
            f"<b>{name}</b>\n"
            f"<i>{desc}</i>"
        )
        bot.send_message(user_id, text)
    except:
        pass

    return True


def check_achievements_after_bet(user_id: int, user_stats: dict, bet_amount: float,
                                  multiplier: float, streak: int, lang: str = "ru"):
    """Check and unlock relevant achievements after a bet."""
    total_bets = user_stats.get("total_bets", 0)
    net_profit = user_stats.get("net_profit", 0)

    # First bet
    if total_bets == 1:
        unlock_achievement(user_id, "first_bet", lang)

    # First win
    if multiplier > 0 and total_bets <= 10:
        unlock_achievement(user_id, "first_win", lang)

    # High roller
    if bet_amount >= 10.0:
        unlock_achievement(user_id, "high_roller", lang)

    # Streak master
    if streak >= 2:
        unlock_achievement(user_id, "streak_master", lang)

    # Jackpot
    if multiplier >= 7.0:
        unlock_achievement(user_id, "jackpot", lang)

    # Bet milestones
    if total_bets >= 10:
        unlock_achievement(user_id, "bets_10", lang)
    if total_bets >= 50:
        unlock_achievement(user_id, "bets_50", lang)
    if total_bets >= 100:
        unlock_achievement(user_id, "bets_100", lang)

    # Profit milestone
    if net_profit >= 10.0:
        unlock_achievement(user_id, "profit_10", lang)


def get_user_achievements(user_id: int) -> list:
    """Get list of unlocked achievement keys for a user."""
    rows = execute_read(
        "SELECT achievement_key, unlocked_at FROM achievements WHERE user_id = ? ORDER BY unlocked_at",
        (user_id,)
    )
    return [dict(r) for r in rows]


def show_achievements(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")

    unlocked = get_user_achievements(user_id)
    total = len(ACHIEVEMENTS)
    unlocked_count = len(unlocked)

    if not unlocked:
        text = (
            f"{e(Emoji.TROPHY, '🏅')} <b>{t('ach_title', lang)}</b>\n\n"
            f"<i>{t('ach_none', lang)}</i>\n\n"
            f"Открыто: 0/{total}"
        )
    else:
        text = f"{e(Emoji.TROPHY, '🏅')} <b>{t('ach_title', lang)}</b> ({unlocked_count}/{total})\n\n"
        for ach in unlocked:
            key = ach['achievement_key']
            if key in ACHIEVEMENTS:
                a = ACHIEVEMENTS[key]
                icon_id = a[0]
                name = a[1] if lang == "ru" else a[2]
                text += f"{e(icon_id, '•')} <b>{name}</b>\n"

        # Show locked
        locked_keys = set(ACHIEVEMENTS.keys()) - {a['achievement_key'] for a in unlocked}
        if locked_keys:
            text += "\n<i>Заблокировано:</i>\n"
            for key in list(locked_keys)[:5]:
                a = ACHIEVEMENTS[key]
                name = a[1] if lang == "ru" else a[2]
                text += f"🔒 {name}\n"
            if len(locked_keys) > 5:
                text += f"<i>...и ещё {len(locked_keys) - 5}</i>\n"

    markup = InlineKeyboardMarkup()
    markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))

    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)
