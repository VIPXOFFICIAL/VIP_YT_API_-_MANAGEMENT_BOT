# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

from database.connection import get_db, now_ist_iso
from typing import Optional

async def save_key_mapping(telegram_id: int, api_key: str, tier: str, daily_limit: int = 200) -> bool:
    """Save an API key mapping to a Telegram ID with its daily limit."""
    async with get_db() as db:
        try:
            await db.execute("""
                INSERT INTO user_keys (telegram_id, api_key, tier, daily_limit, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (telegram_id, api_key, tier, daily_limit, now_ist_iso()))
            await db.commit()
            return True
        except Exception:
            return False

async def get_user_keys(telegram_id: int) -> list[dict]:
    """Retrieve all keys generated for this Telegram user."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM user_keys WHERE telegram_id = ? ORDER BY id DESC", (telegram_id,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def get_key_owner(api_key: str) -> Optional[int]:
    """Get the Telegram ID of the user who owns the key."""
    async with get_db() as db:
        async with db.execute("SELECT telegram_id FROM user_keys WHERE api_key = ?", (api_key,)) as cursor:
            row = await cursor.fetchone()
            return row["telegram_id"] if row else None

async def delete_key_mapping(api_key: str) -> bool:
    """Delete key association mapping."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM user_keys WHERE api_key = ?", (api_key,))
        await db.commit()
        return cursor.rowcount > 0

async def has_free_key(telegram_id: int) -> bool:
    """Check if the user already has a Free key."""
    async with get_db() as db:
        async with db.execute(
            "SELECT id FROM user_keys WHERE telegram_id = ? AND tier = 'Free'", (telegram_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row is not None

async def update_key_tier(api_key: str, tier: str) -> bool:
    """Update the tier of a key mapping."""
    async with get_db() as db:
        cursor = await db.execute("UPDATE user_keys SET tier = ? WHERE api_key = ?", (tier, api_key))
        await db.commit()
        return cursor.rowcount > 0

async def update_key_limit(api_key: str, new_limit: int) -> bool:
    """Update the daily_limit of a key mapping."""
    async with get_db() as db:
        try:
            cursor = await db.execute("UPDATE user_keys SET daily_limit = ? WHERE api_key = ?", (new_limit, api_key))
            await db.commit()
            return cursor.rowcount > 0
        except Exception:
            return False

async def get_key_tier(api_key: str) -> Optional[str]:
    """Retrieve the tier of a key."""
    async with get_db() as db:
        async with db.execute("SELECT tier FROM user_keys WHERE api_key = ?", (api_key,)) as cursor:
            row = await cursor.fetchone()
            return row["tier"] if row else None

async def get_key_by_api(api_key: str) -> Optional[dict]:
    """Retrieve full key details by api_key."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM user_keys WHERE api_key = ?", (api_key,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def get_all_keys() -> list[dict]:
    """Retrieve all keys from database."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM user_keys ORDER BY id DESC") as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]