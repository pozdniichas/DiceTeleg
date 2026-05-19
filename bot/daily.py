"""
Daily bonus system with streak rewards.
Users get a bonus once per day. Consecutive days increase the reward.
"""
from datetime import datetime, timedelta
from telebot.types import InlineKeyboardMarkup
from bot.bot import bot, safe_edit
from db.database import execute_write, execute_read_one
from db.queries import get_or_create_user, update_balance, record_transaction
from utils.emoji import Emoji, e, btn
from utils.i18n import t, get_user_lang
from utils.logger import get_logger

logger = get_logger(__name__)

# Daily bonus config
BASE_DAILY_TON = 0.5
STREAK_BONUS_PER_DAY = 0.1  # extra per streak day
MAX_STREAK_BONUS = 2.0
STARS_DAILY = 20


def get_daily_keyboard(lang: str = "ru"):
    markup = InlineKeyboardMarkup()
    markup.row(btn(t("btn_daily", lang), callback_data="daily_claim", icon=Emoji.GIFT))
    markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))
    return markup


def show_daily(call):
    user = get_or_create_user(call.from_user.id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    now = datetime.utcnow()
    last_daily = user.get("last_daily")

    if last_daily:
        try:
            last_dt = datetime.strptime(last_daily, '%Y-%m-%d %H:%M:%S')
            next_available = last_dt + timedelta(hours=24)
            if now < next_available:
                remaining = next_available - now
                hours = remaining.seconds // 3600
                mins = (remaining.seconds % 3600) // 60
                text = (
                    f"{e(Emoji.CLOCK, '⏰')} <b>{t('daily_title', lang)}</b>\n\n"
                    f"{t('daily_claimed', lang, hours=hours, mins=mins)}\n\n"
                    f"{e(Emoji.FIRE, '🔥')} {t('daily_streak_msg', lang, days=user.get('daily_streak', 0))}"
                )
                markup = InlineKeyboardMarkup()
                markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))
                safe_edit(call, text, markup)
                bot.answer_callback_query(call.id)
                return
        except (ValueError, TypeError):
            pass

    # Can claim — show claim button
    streak = user.get("daily_streak", 0)
    bonus = min(BASE_DAILY_TON + streak * STREAK_BONUS_PER_DAY, BASE_DAILY_TON + MAX_STREAK_BONUS)
    text = (
        f"{e(Emoji.GIFT, '🎁')} <b>{t('daily_title', lang)}</b>\n\n"
        f"Доступен бонус:\n"
        f"{e(Emoji.MONEY, '💎')} <b>{bonus:.1f}</b> TON + {e(Emoji.SEND_MONEY, '⭐')} <b>{STARS_DAILY}</b> Stars\n\n"
        f"{e(Emoji.FIRE, '🔥')} {t('daily_streak_msg', lang, days=streak)}"
    )
    safe_edit(call, text, get_daily_keyboard(lang))
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "daily_claim")
def claim_daily(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    now = datetime.utcnow()
    last_daily = user.get("last_daily")

    # Check if already claimed
    if last_daily:
        try:
            last_dt = datetime.strptime(last_daily, '%Y-%m-%d %H:%M:%S')
            if now < last_dt + timedelta(hours=24):
                bot.answer_callback_query(call.id, "Уже забрано сегодня!", show_alert=True)
                return
            # Check if streak continues (within 48h)
            if now < last_dt + timedelta(hours=48):
                new_streak = user.get("daily_streak", 0) + 1
            else:
                new_streak = 1
        except (ValueError, TypeError):
            new_streak = 1
    else:
        new_streak = 1

    # Calculate reward
    bonus_ton = min(BASE_DAILY_TON + (new_streak - 1) * STREAK_BONUS_PER_DAY,
                    BASE_DAILY_TON + MAX_STREAK_BONUS)
    bonus_stars = STARS_DAILY

    # Credit bonuses
    update_balance(user_id, "TON", bonus_ton)
    update_balance(user_id, "STARS", bonus_stars)
    record_transaction(user_id, "bonus", bonus_ton, "TON", f"Daily bonus day {new_streak}")
    record_transaction(user_id, "bonus", bonus_stars, "STARS", f"Daily bonus day {new_streak}")

    # Update streak
    now_str = now.strftime('%Y-%m-%d %H:%M:%S')
    execute_write(
        "UPDATE users SET daily_streak = ?, last_daily = ? WHERE id = ?",
        (new_streak, now_str, user_id)
    )

    logger.info(f"User {user_id} claimed daily bonus (day {new_streak}): {bonus_ton} TON + {bonus_stars} Stars")

    # Show result
    text = (
        f"{e(Emoji.CHECK, '✅')} <b>{t('daily_title', lang)}</b>\n\n"
        f"{t('daily_reward', lang, amount=f'{bonus_ton:.1f}', currency='TON')}\n"
        f"{t('daily_reward', lang, amount=str(bonus_stars), currency='Stars')}\n\n"
        f"{e(Emoji.FIRE, '🔥')} {t('daily_streak_msg', lang, days=new_streak)}"
    )
    if new_streak >= 7:
        text += f"\n{e(Emoji.GIFT, '🏆')} {t('daily_streak_bonus', lang, bonus=f'{MAX_STREAK_BONUS:.1f} TON')}"

    markup = InlineKeyboardMarkup()
    markup.row(
        btn(t("btn_play", lang), callback_data="nav_play", icon=Emoji.DICE),
        btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME),
    )
    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)
