"""
Anti-fraud detection system.
Detects self-referrals, burst account creation, rapid identical bets.
"""
from datetime import datetime, timedelta
from db.database import execute_read, execute_read_one
from utils.logger import get_logger

logger = get_logger(__name__)


def check_self_referral(referrer_id: int, referee_id: int) -> bool:
    """Detect if referee referred the referrer (circular referral)."""
    row = execute_read_one(
        "SELECT 1 FROM referrals WHERE referrer_id = ? AND referee_id = ?",
        (referee_id, referrer_id)
    )
    if row:
        logger.warning(f"Antifraud: circular referral detected {referrer_id} <-> {referee_id}")
        return True
    return False


def check_referral_burst(referrer_id: int, window_minutes: int = 5, max_refs: int = 5) -> bool:
    """Detect burst referral creation (many referrals in short time)."""
    since = (datetime.utcnow() - timedelta(minutes=window_minutes)).strftime('%Y-%m-%d %H:%M:%S')
    row = execute_read_one(
        "SELECT COUNT(*) as cnt FROM referrals WHERE referrer_id = ? AND created_at > ?",
        (referrer_id, since)
    )
    count = row['cnt'] if row else 0
    if count >= max_refs:
        logger.warning(f"Antifraud: referral burst by {referrer_id} ({count} in {window_minutes}min)")
        return True
    return False


def check_rapid_bets(user_id: int, window_seconds: int = 10, max_bets: int = 5) -> bool:
    """Detect rapid identical bets (bot-like behavior)."""
    since = (datetime.utcnow() - timedelta(seconds=window_seconds)).strftime('%Y-%m-%d %H:%M:%S')
    row = execute_read_one(
        """SELECT COUNT(*) as cnt FROM bets
           WHERE user_id = ? AND (timestamp > ? OR created_at > ?)""",
        (user_id, since, since)
    )
    count = row['cnt'] if row else 0
    if count >= max_bets:
        logger.warning(f"Antifraud: rapid bets by {user_id} ({count} in {window_seconds}s)")
        return True
    return False


def check_new_account_burst(window_minutes: int = 2, max_accounts: int = 10) -> bool:
    """Detect mass account creation (possible bot farm)."""
    since = (datetime.utcnow() - timedelta(minutes=window_minutes)).strftime('%Y-%m-%d %H:%M:%S')
    row = execute_read_one(
        "SELECT COUNT(*) as cnt FROM users WHERE created_at > ?",
        (since,)
    )
    count = row['cnt'] if row else 0
    if count >= max_accounts:
        logger.warning(f"Antifraud: account creation burst ({count} in {window_minutes}min)")
        return True
    return False


def is_suspicious_user(user_id: int) -> bool:
    """Combined check if user seems suspicious."""
    return check_rapid_bets(user_id)
