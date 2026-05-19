from datetime import datetime, timezone
from config import (
    RATE_LIMIT_SECONDS, ADMIN_IDS,
    MIN_BET_TON, MAX_BET_TON, MIN_BET_STARS, MAX_BET_STARS
)


def is_admin(user_id: int) -> bool:
    """Check if user is an admin."""
    return user_id in ADMIN_IDS


def check_banned(user: dict) -> tuple[bool, str]:
    """Check if user is banned. Returns (is_banned, message)."""
    if user.get("is_banned"):
        return True, "🚫 Ваш аккаунт заблокирован. Обратитесь к администратору."
    return False, ""


def check_rate_limit(user: dict) -> tuple[bool, str]:
    """Check if the user is allowed to bet based on RATE_LIMIT_SECONDS."""
    last_bet_str = user.get("last_bet_at")
    if not last_bet_str:
        return True, ""

    try:
        last_bet = datetime.strptime(last_bet_str, "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return True, ""

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    diff = (now - last_bet).total_seconds()

    if diff < RATE_LIMIT_SECONDS:
        remaining = int(RATE_LIMIT_SECONDS - diff)
        return False, f"⏳ Подождите {remaining} сек. перед следующей ставкой."
    return True, ""


def validate_bet_input(text: str) -> tuple[float, str, str]:
    """
    Parses `/bet <amount> <currency>`.
    Returns (amount, currency, error_msg).
    If only amount given, defaults to TON.
    """
    parts = text.split()

    if len(parts) == 2:
        # Default currency is TON
        amount_str = parts[1]
        currency = "TON"
    elif len(parts) == 3:
        amount_str = parts[1]
        currency = parts[2].upper()
    else:
        return 0, "", "⚠️ Использование: <code>/bet &lt;сумма&gt; [TON/STARS]</code>"

    try:
        amount = float(amount_str)
    except ValueError:
        return 0, "", "⚠️ Сумма должна быть числом."

    if amount <= 0:
        return 0, "", "⚠️ Сумма должна быть больше нуля."

    if currency not in ("TON", "STARS"):
        return 0, "", "⚠️ Неизвестная валюта. Используйте TON или STARS."

    # Stars must be integer
    if currency == "STARS" and not amount.is_integer():
        return 0, "", "⚠️ Ставки в STARS должны быть целым числом."

    # Check limits
    if currency == "TON":
        if amount < MIN_BET_TON:
            return 0, "", f"⚠️ Минимальная ставка: {MIN_BET_TON} TON."
        if amount > MAX_BET_TON:
            return 0, "", f"⚠️ Максимальная ставка: {MAX_BET_TON} TON."
    else:
        amount = int(amount)
        if amount < MIN_BET_STARS:
            return 0, "", f"⚠️ Минимальная ставка: {MIN_BET_STARS} STARS."
        if amount > MAX_BET_STARS:
            return 0, "", f"⚠️ Максимальная ставка: {MAX_BET_STARS} STARS."

    return amount, currency, ""
