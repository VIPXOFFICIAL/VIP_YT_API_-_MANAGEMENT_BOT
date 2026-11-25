# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import aiosqlite
import asyncio
import os
from datetime import datetime
import pytz
import config

DB_PATH = config.DB_PATH

IST = pytz.timezone(config.TIMEZONE)

def now_ist_iso() -> str:
    """Get current timestamp in ISO format in IST."""
    return datetime.now(IST).isoformat()

_GLOBAL_CONN = None
_LOCK = asyncio.Lock()

async def get_global_conn() -> aiosqlite.Connection:
    global _GLOBAL_CONN
    if _GLOBAL_CONN is None or not getattr(_GLOBAL_CONN, "_running", True):
        async with _LOCK:
            if _GLOBAL_CONN is None or not getattr(_GLOBAL_CONN, "_running", True):
                dir_name = os.path.dirname(DB_PATH)
                if dir_name and not os.path.exists(dir_name):
                    os.makedirs(dir_name, exist_ok=True)
                _GLOBAL_CONN = await aiosqlite.connect(DB_PATH, timeout=60.0)
                await _GLOBAL_CONN.execute("PRAGMA journal_mode=WAL;")
                await _GLOBAL_CONN.execute("PRAGMA busy_timeout=60000;")
                await _GLOBAL_CONN.execute("PRAGMA synchronous=NORMAL;")
                _GLOBAL_CONN.row_factory = aiosqlite.Row
    return _GLOBAL_CONN

class ConnectionContext:
    """Custom async context manager for persistent SQLite connection."""
    def __init__(self, db_path: str = None):
        self.conn = None

    async def __aenter__(self) -> aiosqlite.Connection:
        try:
            self.conn = await get_global_conn()
        except Exception:
            global _GLOBAL_CONN
            _GLOBAL_CONN = None
            self.conn = await get_global_conn()
        return self.conn

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

def get_db() -> ConnectionContext:
    """Return a configured connection context manager."""
    return ConnectionContext(DB_PATH)

async def init_db():
    """Create all bot tables and seed the owner's account."""
    dir_name = os.path.dirname(DB_PATH)
    if dir_name and not os.path.exists(dir_name):
        os.makedirs(dir_name, exist_ok=True)

    async with get_db() as db:
        # Users Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id    INTEGER PRIMARY KEY,
                username       TEXT,
                role           TEXT    DEFAULT 'user',
                wallet_balance REAL    DEFAULT 0.0,
                tier           TEXT    DEFAULT 'Free',
                created_at     TEXT    NOT NULL,
                is_banned      INTEGER DEFAULT 0
            )
        """)

        # User Keys Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_keys (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id    INTEGER NOT NULL,
                api_key        TEXT    UNIQUE NOT NULL,
                tier           TEXT    NOT NULL,
                daily_limit    INTEGER DEFAULT 200,
                created_at     TEXT    NOT NULL,
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            )
        """)

        # Transactions Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id    INTEGER NOT NULL,
                amount         REAL    NOT NULL,
                method         TEXT    NOT NULL,
                ref_id         TEXT    UNIQUE NOT NULL,
                status         TEXT    DEFAULT 'pending',
                plan_name      TEXT    NOT NULL,
                created_at     TEXT    NOT NULL,
                processed_at   TEXT,
                processed_by   INTEGER,
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            )
        """)

        # Audit Logs Table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id       INTEGER NOT NULL,
                action         TEXT    NOT NULL,
                details        TEXT    NOT NULL,
                timestamp      TEXT    NOT NULL
            )
        """)

        # Indexes for speed
        await db.execute("CREATE INDEX IF NOT EXISTS idx_user_keys_tg ON user_keys (telegram_id);")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_transactions_tg ON transactions (telegram_id);")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions (status);")

        await db.commit()

        # Seed owner account
        async with db.execute("SELECT role FROM users WHERE telegram_id = ?", (config.OWNER_ID,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                created_at = now_ist_iso()
                await db.execute("""
                    INSERT INTO users (telegram_id, username, role, wallet_balance, tier, created_at, is_banned)
                    VALUES (?, ?, 'owner', 0.0, 'Enterprise', ?, 0)
                """, (config.OWNER_ID, "Owner", created_at))
                await db.commit()
            elif row["role"] != "owner":
                await db.execute("UPDATE users SET role = 'owner' WHERE telegram_id = ?", (config.OWNER_ID,))
                await db.commit()