import sqlite3
import threading
from config import DB_PATH
from utils.logger import get_logger

logger = get_logger(__name__)

# Thread-local storage for connections + a global lock for write operations
_local = threading.local()
_write_lock = threading.Lock()


def get_conn() -> sqlite3.Connection:
    """Get a thread-local SQLite connection."""
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = sqlite3.connect(DB_PATH, timeout=30)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA busy_timeout=5000")
    return _local.conn


def execute_write(query: str, params: tuple = ()) -> sqlite3.Cursor:
    """Execute a write query with thread-safe locking."""
    with _write_lock:
        conn = get_conn()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        return cursor


def execute_write_many(queries: list[tuple[str, tuple]]) -> None:
    """Execute multiple write queries atomically."""
    with _write_lock:
        conn = get_conn()
        cursor = conn.cursor()
        try:
            for query, params in queries:
                cursor.execute(query, params)
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def execute_read(query: str, params: tuple = ()) -> list:
    """Execute a read query and return all results."""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(query, params)
    return cursor.fetchall()


def execute_read_one(query: str, params: tuple = ()):
    """Execute a read query and return one result."""
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(query, params)
    return cursor.fetchone()


def init_db():
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            balance_ton REAL DEFAULT 0.0,
            balance_stars INTEGER DEFAULT 0,
            current_streak_bet REAL DEFAULT 0.0,
            current_streak_currency TEXT DEFAULT '',
            streak_count INTEGER DEFAULT 0,
            total_bets INTEGER DEFAULT 0,
            total_won REAL DEFAULT 0.0,
            total_lost REAL DEFAULT 0.0,
            is_banned INTEGER DEFAULT 0,
            last_bet_at TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            result INTEGER NOT NULL,
            multiplier REAL NOT NULL,
            payout REAL NOT NULL,
            profit REAL NOT NULL DEFAULT 0.0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            description TEXT DEFAULT '',
            tx_id TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # ─── Referrals ────────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER NOT NULL,
            referee_id INTEGER NOT NULL UNIQUE,
            bonus_paid INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(referrer_id) REFERENCES users(id),
            FOREIGN KEY(referee_id) REFERENCES users(id)
        )
    """)

    # ─── Achievements ─────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            achievement_key TEXT NOT NULL,
            unlocked_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id),
            UNIQUE(user_id, achievement_key)
        )
    """)

    # ─── Duels ────────────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS duels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER NOT NULL,
            opponent_id INTEGER,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            status TEXT DEFAULT 'waiting',
            creator_roll INTEGER,
            opponent_roll INTEGER,
            winner_id INTEGER,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(creator_id) REFERENCES users(id),
            FOREIGN KEY(opponent_id) REFERENCES users(id)
        )
    """)

    # ─── Withdrawals ──────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS withdrawals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            wallet_address TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Indexes for performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bets_user ON bets(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user ON transactions(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_referrals_referrer ON referrals(referrer_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_achievements_user ON achievements(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_duels_status ON duels(status)")

    conn.commit()

    # Run migrations for existing databases
    _migrate(conn)
    logger.info("Database initialized successfully.")


def _migrate(conn: sqlite3.Connection):
    """Apply schema migrations for existing databases."""
    cursor = conn.cursor()

    # Get existing columns in users table
    cursor.execute("PRAGMA table_info(users)")
    existing_cols = {row[1] for row in cursor.fetchall()}

    migrations = {
        "total_bets": "ALTER TABLE users ADD COLUMN total_bets INTEGER DEFAULT 0",
        "total_won": "ALTER TABLE users ADD COLUMN total_won REAL DEFAULT 0.0",
        "total_lost": "ALTER TABLE users ADD COLUMN total_lost REAL DEFAULT 0.0",
        "is_banned": "ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0",
        "referred_by": "ALTER TABLE users ADD COLUMN referred_by INTEGER",
        "daily_streak": "ALTER TABLE users ADD COLUMN daily_streak INTEGER DEFAULT 0",
        "last_daily": "ALTER TABLE users ADD COLUMN last_daily TEXT",
        "language": "ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'ru'",
        "ton_wallet": "ALTER TABLE users ADD COLUMN ton_wallet TEXT",
    }

    for col, sql in migrations.items():
        if col not in existing_cols:
            try:
                cursor.execute(sql)
                logger.info(f"Migration: added column '{col}' to users.")
            except sqlite3.OperationalError:
                pass

    # Get existing columns in bets table
    cursor.execute("PRAGMA table_info(bets)")
    bets_cols = {row[1] for row in cursor.fetchall()}

    if "profit" not in bets_cols:
        try:
            cursor.execute("ALTER TABLE bets ADD COLUMN profit REAL DEFAULT 0.0")
            logger.info("Migration: added column 'profit' to bets.")
        except sqlite3.OperationalError:
            pass

    if "description" not in {r[1] for r in cursor.execute("PRAGMA table_info(transactions)").fetchall()}:
        try:
            cursor.execute("ALTER TABLE transactions ADD COLUMN description TEXT DEFAULT ''")
            logger.info("Migration: added column 'description' to transactions.")
        except sqlite3.OperationalError:
            pass

    conn.commit()
