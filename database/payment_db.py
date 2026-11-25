# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

from database.connection import get_db, now_ist_iso
from typing import Optional

async def create_transaction(
    telegram_id: int,
    amount: float,
    method: str,
    ref_id: str,
    plan_name: str
) -> Optional[dict]:
    """Create a new transaction record in 'pending' status."""
    created_at = now_ist_iso()
    async with get_db() as db:
        try:
            await db.execute("""
                INSERT INTO transactions (telegram_id, amount, method, ref_id, status, plan_name, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?, ?)
            """, (telegram_id, amount, method, ref_id, plan_name, created_at))
            await db.commit()
            
            async with db.execute("SELECT * FROM transactions WHERE ref_id = ?", (ref_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None
        except Exception:
            return None

async def get_transaction_by_ref(ref_id: str) -> Optional[dict]:
    """Retrieve transaction details by reference."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM transactions WHERE ref_id = ?", (ref_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def get_transaction(tx_id: int) -> Optional[dict]:
    """Retrieve transaction details by database internal ID."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def update_transaction_status(tx_id: int, status: str, processed_by: int) -> bool:
    """Approve or reject a transaction."""
    if status not in ("approved", "rejected"):
        return False
    processed_at = now_ist_iso()
    async with get_db() as db:
        cursor = await db.execute("""
            UPDATE transactions
            SET status = ?, processed_at = ?, processed_by = ?
            WHERE id = ?
        """, (status, processed_at, processed_by, tx_id))
        await db.commit()
        return cursor.rowcount > 0

async def get_pending_transactions() -> list[dict]:
    """Get all pending transactions (for admin dashboard)."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM transactions WHERE status = 'pending' ORDER BY id DESC") as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def get_user_transactions(telegram_id: int) -> list[dict]:
    """Get transaction history of a user."""
    async with get_db() as db:
        async with db.execute("SELECT * FROM transactions WHERE telegram_id = ? ORDER BY id DESC", (telegram_id,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def get_financial_stats() -> dict:
    """Calculate billing stats."""
    async with get_db() as db:
        stats = {
            "total_sales": 0.0,
            "approved_count": 0,
            "pending_count": 0,
            "rejected_count": 0,
        }
        async with db.execute("SELECT SUM(amount), COUNT(id) FROM transactions WHERE status = 'approved'") as cursor:
            row = await cursor.fetchone()
            if row and row[0] is not None:
                stats["total_sales"] = float(row[0])
                stats["approved_count"] = int(row[1])
        
        async with db.execute("SELECT COUNT(id) FROM transactions WHERE status = 'pending'") as cursor:
            row = await cursor.fetchone()
            if row:
                stats["pending_count"] = int(row[0])

        async with db.execute("SELECT COUNT(id) FROM transactions WHERE status = 'rejected'") as cursor:
            row = await cursor.fetchone()
            if row:
                stats["rejected_count"] = int(row[0])

        return stats

async def get_latest_pending_transaction(telegram_id: int) -> Optional[dict]:
    """Retrieve the user's latest pending transaction."""
    async with get_db() as db:
        async with db.execute("""
            SELECT * FROM transactions 
            WHERE telegram_id = ? AND status = 'pending'
            ORDER BY id DESC LIMIT 1
        """, (telegram_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def auto_approve_transaction(tx_id: int, ref_id: str) -> bool:
    """Auto approve a transaction."""
    processed_at = now_ist_iso()
    async with get_db() as db:
        cursor = await db.execute("""
            UPDATE transactions
            SET status = 'approved', ref_id = ?, processed_at = ?, processed_by = 0
            WHERE id = ?
        """, (ref_id, processed_at, tx_id))
        await db.commit()
        return cursor.rowcount > 0