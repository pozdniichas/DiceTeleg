"""
Referral system.
/start ref_<ID> — gives bonus to referrer and referee.
"""
from telebot.types import InlineKeyboardMarkup
from bot.bot import bot, safe_edit
from bot.antifraud import check_self_referral, check_referral_burst
from db.database import execute_write, execute_read_one, execute_read
from db.queries import get_or_create_user, update_balance, record_transaction
from utils.emoji import Emoji, e, btn
from utils.i18n import t
from utils.logger import get_logger

logger = get_logger(__name__)

# Referral config
REF_BONUS_REFERRER_TON = 1.0
REF_BONUS_REFEREE_TON = 0.5
REF_BONUS_REFERRER_STARS = 50
REF_BONUS_REFEREE_STARS = 25


def process_referral(referee_id: int, referrer_id: int, referee_name: str = "") -> bool:
    """Process a referral when new user starts with ref link. Returns True if bonus paid."""
    if referee_id == referrer_id:
        return False

    # Check if already referred
    existing = execute_read_one(
        "SELECT 1 FROM referrals WHERE referee_id = ?", (referee_id,)
    )
    if existing:
        return False

    # Antifraud checks
    if check_self_referral(referrer_id, referee_id):
        return False
    if check_referral_burst(referrer_id):
        return False

    # Verify referrer exists
    referrer = execute_read_one("SELECT id FROM users WHERE id = ?", (referrer_id,))
    if not referrer:
        return False

    # Record referral
    execute_write(
        "INSERT INTO referrals (referrer_id, referee_id, bonus_paid) VALUES (?, ?, 1)",
        (referrer_id, referee_id)
    )
    execute_write(
        "UPDATE users SET referred_by = ? WHERE id = ?",
        (referrer_id, referee_id)
    )

    # Pay bonuses
    update_balance(referrer_id, "TON", REF_BONUS_REFERRER_TON)
    update_balance(referrer_id, "STARS", REF_BONUS_REFERRER_STARS)
    record_transaction(referrer_id, "bonus", REF_BONUS_REFERRER_TON, "TON",
                       f"Referral bonus from {referee_name or referee_id}")
    record_transaction(referrer_id, "bonus", REF_BONUS_REFERRER_STARS, "STARS",
                       f"Referral bonus from {referee_name or referee_id}")

    update_balance(referee_id, "TON", REF_BONUS_REFEREE_TON)
    update_balance(referee_id, "STARS", REF_BONUS_REFEREE_STARS)
    record_transaction(referee_id, "bonus", REF_BONUS_REFEREE_TON, "TON", "Referral welcome bonus")
    record_transaction(referee_id, "bonus", REF_BONUS_REFEREE_STARS, "STARS", "Referral welcome bonus")

    logger.info(f"Referral: {referrer_id} -> {referee_id} (bonus paid)")

    # Notify referrer
    try:
        bot.send_message(
            referrer_id,
            f"{e(Emoji.GIFT, '🎉')} {t('ref_referrer_bonus', 'ru', name=referee_name or str(referee_id), amount=str(REF_BONUS_REFERRER_TON), currency='TON')}"
        )
    except:
        pass

    return True


def get_referral_stats(user_id: int) -> dict:
    """Get referral statistics for a user."""
    row = execute_read_one(
        "SELECT COUNT(*) as count FROM referrals WHERE referrer_id = ?",
        (user_id,)
    )
    count = row['count'] if row else 0
    earned = count * REF_BONUS_REFERRER_TON
    return {"count": count, "earned": earned}


def get_referral_keyboard(lang: str = "ru"):
    markup = InlineKeyboardMarkup()
    markup.row(btn(t("btn_menu", lang), callback_data="nav_main", icon=Emoji.HOME))
    return markup


def show_referral(call):
    user_id = call.from_user.id
    user = get_or_create_user(user_id, call.from_user.username, call.from_user.first_name)
    lang = user.get("language", "ru")
    stats = get_referral_stats(user_id)

    bot_info = bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"

    text = (
        f"{e(Emoji.PEOPLE, '👥')} <b>{t('ref_title', lang)}</b>\n\n"
        f"{t('ref_link', lang)}\n<code>{ref_link}</code>\n\n"
        f"{t('ref_stats', lang, count=stats['count'])}\n"
        f"{t('ref_earned', lang, amount=str(round(stats['earned'], 1)))}\n\n"
        f"<i>За каждого друга: +{REF_BONUS_REFERRER_TON} TON / +{REF_BONUS_REFERRER_STARS} Stars\n"
        f"Друг получит: +{REF_BONUS_REFEREE_TON} TON / +{REF_BONUS_REFEREE_STARS} Stars</i>"
    )
    safe_edit(call, text, get_referral_keyboard(lang))
    bot.answer_callback_query(call.id)
