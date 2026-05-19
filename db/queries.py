from db.database import execute_read, execute_read_one, execute_write, execute_write_many
from config import WELCOME_BONUS_TON, WELCOME_BONUS_STARS


def get_or_create_user(user_id: int, username: str = None, first_name: str = None) -> dict:
    """Get existing user or create a new one with welcome bonus."""
    row = execute_read_one("SELECT * FROM users WHERE id = ?", (user_id,))
    if row:
        # Update username/first_name if changed
        if username or first_name:
            execute_write(
                "UPDATE users SET username = ?, first_name = ? WHERE id = ?",
                (username or "", first_name or "", user_id)
            )
            row = execute_read_one("SELECT * FROM users WHERE id = ?", (user_id,))
        return dict(row)

    # Create new user with welcome bonus
    execute_write(
        """INSERT INTO users (id, username, first_name, balance_ton, balance_stars)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, username or "", first_name or "", WELCOME_BONUS_TON, WELCOME_BONUS_STARS)
    )
    # Record welcome bonus as transaction
    if WELCOME_BONUS_TON > 0:
        record_transaction(user_id, "bonus", WELCOME_BONUS_TON, "TON", "Welcome bonus")
    if WELCOME_BONUS_STARS > 0:
        record_transaction(user_id, "bonus", WELCOME_BONUS_STARS, "STARS", "Welcome bonus")

    row = execute_read_one("SELECT * FROM users WHERE id = ?", (user_id,))
    return dict(row)


def get_user_by_id(user_id: int) -> dict | None:
    """Get user without creating. Returns None if not found."""
    row = execute_read_one("SELECT * FROM users WHERE id = ?", (user_id,))
    return dict(row) if row else None


def update_balance(user_id: int, currency: str, delta: float):
    """Update user balance. Prevents negative balance via MAX(0, ...)."""
    col = "balance_ton" if currency.upper() == "TON" else "balance_stars"
    execute_write(
        f"UPDATE users SET {col} = MAX(0, {col} + ?) WHERE id = ?",
        (delta, user_id)
    )


def record_bet(user_id: int, amount: float, currency: str, result: int,
               multiplier: float, payout: float, new_streak: int):
    """Record a bet and update user stats atomically."""
    profit = payout - amount
    queries = [
        (
            """INSERT INTO bets (user_id, amount, currency, result, multiplier, payout, profit)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, amount, currency, result, multiplier, payout, profit)
        ),
        (
            """UPDATE users SET
                current_streak_bet = ?,
                current_streak_currency = ?,
                streak_count = ?,
                total_bets = total_bets + 1,
                total_won = total_won + ?,
                total_lost = total_lost + ?,
                last_bet_at = datetime('now')
               WHERE id = ?""",
            (amount, currency, new_streak,
             payout if payout > 0 else 0.0,
             amount if payout == 0 else 0.0,
             user_id)
        ),
    ]
    execute_write_many(queries)


def record_transaction(user_id: int, tx_type: str, amount: float,
                       currency: str, description: str = "", tx_id: str = None):
    """Record a financial transaction."""
    execute_write(
        """INSERT INTO transactions (user_id, type, amount, currency, description, tx_id)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, tx_type, amount, currency, description, tx_id)
    )


def get_last_bets(user_id: int, limit: int = 10) -> list[dict]:
    rows = execute_read(
        """SELECT amount, currency, result, multiplier, payout, profit
           FROM bets WHERE user_id = ? ORDER BY id DESC LIMIT ?""",
        (user_id, limit)
    )
    return [dict(r) for r in rows]


def get_transactions(user_id: int, limit: int = 10) -> list[dict]:
    rows = execute_read(
        """SELECT type, amount, currency, description
           FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT ?""",
        (user_id, limit)
    )
    return [dict(r) for r in rows]


def get_user_stats(user_id: int) -> dict:
    """Get aggregated stats for a user."""
    row = execute_read_one(
        """SELECT total_bets, total_won, total_lost,
                  (total_won - total_lost) as net_profit
           FROM users WHERE id = ?""",
        (user_id,)
    )
    return dict(row) if row else {}


def get_leaderboard(limit: int = 10) -> list[dict]:
    """Get top players by net profit."""
    rows = execute_read(
        """SELECT id, username, first_name, total_bets,
                  (total_won - total_lost) as net_profit
           FROM users WHERE total_bets > 0
           ORDER BY net_profit DESC LIMIT ?""",
        (limit,)
    )
    return [dict(r) for r in rows]


def ban_user(user_id: int):
    execute_write("UPDATE users SET is_banned = 1 WHERE id = ?", (user_id,))


def unban_user(user_id: int):
    execute_write("UPDATE users SET is_banned = 0 WHERE id = ?", (user_id,))


def get_total_users() -> int:
    row = execute_read_one("SELECT COUNT(*) as cnt FROM users")
    return row["cnt"] if row else 0


def get_total_bets() -> int:
    row = execute_read_one("SELECT COUNT(*) as cnt FROM bets")
    return row["cnt"] if row else 0
