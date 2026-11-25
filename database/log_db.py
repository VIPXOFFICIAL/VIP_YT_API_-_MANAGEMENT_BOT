# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

from database.connection import get_db, now_ist_iso

async def add_audit_log(actor_id: int, action: str, details: str) -> bool:
    """Add a new audit log record."""
    timestamp = now_ist_iso()
    async with get_db() as db:
        try:
            await db.execute("""
                INSERT INTO audit_logs (actor_id, action, details, timestamp)
                VALUES (?, ?, ?, ?)
            """, (actor_id, action, details, timestamp))
            await db.commit()
            return True
        except Exception:
            return False

async def get_recent_audit_logs(limit: int = 50) -> list[dict]:
    """Retrieve recent admin actions log."""
    async with get_db() as db:
        async with db.execute(
            "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]