# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

from database.connection import get_db, now_ist_iso
from typing import Optional

async def get_user(telegram_id: int) -> Optional[dict]:
    """Fetch user by telegram_id."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def add_or_update_user(telegram_id: int, username: Optional[str]) -> dict:
    """Register a user if not exists, otherwise update username."""
    user = await get_user(telegram_id)
    async with get_db() as db:
        if not user:
            created_at = now_ist_iso()
            await db.execute("""
                INSERT INTO users (telegram_id, username, role, wallet_balance, tier, created_at, is_banned)
                VALUES (?, ?, 'user', 0.0, 'Free', ?, 0)
            """, (telegram_id, username, created_at))
            await db.commit()
            return {
                "telegram_id": telegram_id,
                "username": username,
                "role": "user",
                "wallet_balance": 0.0,
                "tier": "Free",
                "created_at": created_at,
                "is_banned": 0
            }
        else:
            if user["username"] != username:
                await db.execute("UPDATE users SET username = ? WHERE telegram_id = ?", (username, telegram_id))
                await db.commit()
                user["username"] = username
            return user

async def is_admin_or_owner(telegram_id: int) -> bool:
    """Check if the user is admin or owner."""
    user = await get_user(telegram_id)
    return user is not None and user["role"] in ("admin", "owner")

async def is_owner(telegram_id: int) -> bool:
    """Check if the user is the owner."""
    user = await get_user(telegram_id)
    return user is not None and user["role"] == "owner"

async def is_user_banned(telegram_id: int) -> bool:
    """Check if the user is banned."""
    user = await get_user(telegram_id)
    return user is not None and user["is_banned"] == 1

async def ban_user(telegram_id: int) -> bool:
    """Ban a user."""
    async with get_db() as db:
        cursor = await db.execute("UPDATE users SET is_banned = 1 WHERE telegram_id = ?", (telegram_id,))
        await db.commit()
        return cursor.rowcount > 0

async def unban_user(telegram_id: int) -> bool:
    """Unban a user."""
    async with get_db() as db:
        cursor = await db.execute("UPDATE users SET is_banned = 0 WHERE telegram_id = ?", (telegram_id,))
        await db.commit()
        return cursor.rowcount > 0

async def update_user_role(telegram_id: int, role: str) -> bool:
    """Update user role ('admin', 'user')."""
    if role not in ("admin", "user"):
        return False
    async with get_db() as db:
        user = await get_user(telegram_id)
        if not user:
            return False
        if user["role"] == "owner":
            return False
        cursor = await db.execute("UPDATE users SET role = ? WHERE telegram_id = ?", (role, telegram_id))
        await db.commit()
        return cursor.rowcount > 0

async def list_users_by_role(role: str) -> list[dict]:
    """Get list of users matching a specific role."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM users WHERE role = ? ORDER BY telegram_id", (role,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def update_wallet_balance(telegram_id: int, amount: float) -> bool:
    """Increment/decrement a user's wallet balance."""
    async with get_db() as db:
        cursor = await db.execute(
            "UPDATE users SET wallet_balance = wallet_balance + ? WHERE telegram_id = ?", (amount, telegram_id)
        )
        await db.commit()
        return cursor.rowcount > 0

async def update_user_tier(telegram_id: int, tier: str) -> bool:
    """Update user subscription tier."""
    async with get_db() as db:
        cursor = await db.execute("UPDATE users SET tier = ? WHERE telegram_id = ?", (tier, telegram_id))
        await db.commit()
        return cursor.rowcount > 0