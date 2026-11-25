# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import logging
import json
from pathlib import Path
from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.user_db import is_owner, update_user_role, list_users_by_role, get_user
from database.payment_db import get_financial_stats
from database.log_db import get_recent_audit_logs, add_audit_log
import config

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.owner")

KEYS_FILE = Path("keys.json")

async def send_log_group_message(client: Client, text: str):
    if config.LOG_CHANNEL_ID:
        try:
            await client.send_message(chat_id=config.LOG_CHANNEL_ID, text=text)
        except Exception as e:
            LOGGER.error(f"Failed to post to log group: {e}")

def load_keys():
    if KEYS_FILE.exists():
        with open(KEYS_FILE, 'r') as f:
            return json.load(f)
    return {"keys": []}

def save_keys(data):
    with open(KEYS_FILE, 'w') as f:
        json.dump(data, f, indent=2, default=str)

@Client.on_callback_query(filters.regex("^owner_panel_main$"))
async def owner_panel_main_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if not await is_owner(user_id):
        await callback_query.answer("❌ Access denied. Super Admin only.", show_alert=True)
        return
        
    await callback_query.answer("Loading Owner Controls...")
    
    owner_text = (
        f"👑 <b>{config.BRAND_NAME} Owner Control Board</b>\n\n"
        "Welcome Owner. You have full administrative control:\n\n"
        "⚡ <b>Commands (Private Chat):</b>\n"
        "• <b>Add Sub-Admin</b>:\n"
        "  <code>/addadmin [telegram_id]</code>\n"
        "• <b>Remove Sub-Admin</b>:\n"
        "  <code>/removeadmin [telegram_id]</code>\n"
        "• <b>List All Admins</b>:\n"
        "  <code>/listadmins</code>\n"
        "• <b>Show Financial Stats</b>:\n"
        "  <code>/stats</code>\n"
        "• <b>Query Audit Logs</b>:\n"
        "  <code>/logs</code>\n"
        "• <b>Generate Custom Key</b>:\n"
        "  <code>/genkey [tg_id] [limit] [days] [label]</code>\n"
        "• <b>Broadcast Message</b>:\n"
        "  Reply to a message with <code>/broadcast</code>"
    )
    
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Financials", callback_data="owner_view_stats"),
            InlineKeyboardButton("📜 Recent Logs", callback_data="owner_view_logs")
        ],
        [
            InlineKeyboardButton("👮 List Admins", callback_data="owner_view_admins")
        ],
        [
            InlineKeyboardButton("📢 Broadcast", callback_data="owner_broadcast_btn")
        ],
        [
            InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")
        ]
    ])
    
    await callback_query.message.edit_text(text=owner_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^owner_view_stats$"))
async def owner_view_stats_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if not await is_owner(user_id):
        await callback_query.answer("❌ Access denied.", show_alert=True)
        return
        
    await callback_query.answer("Calculating stats...")
    stats = await get_financial_stats()
    
    keys_data = load_keys()
    total_keys = len(keys_data.get("keys", []))
    active_keys = len([k for k in keys_data.get("keys", []) if k.get("status") == "active"])
    suspended_keys = len([k for k in keys_data.get("keys", []) if k.get("status") == "suspended"])
    
    stats_text = (
        f"📊 <b>{config.BRAND_NAME} Overview</b>\n\n"
        "💰 <b>Financial Stats:</b>\n"
        f"• <b>Total Sales</b>: <code>₹{stats['total_sales']:.2f}</code>\n"
        f"• <b>Approved</b>: <code>{stats['approved_count']}</code>\n"
        f"• <b>Pending</b>: <code>{stats['pending_count']}</code>\n"
        f"• <b>Rejected</b>: <code>{stats['rejected_count']}</code>\n\n"
        "🔑 <b>Key Stats:</b>\n"
        f"• <b>Total Keys</b>: <code>{total_keys}</code>\n"
        f"• <b>Active Keys</b>: <code>{active_keys}</code>\n"
        f"• <b>Suspended Keys</b>: <code>{suspended_keys}</code>"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back to Owner Board", callback_data="owner_panel_main")]
    ])
    await callback_query.message.edit_text(text=stats_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^owner_view_logs$"))
async def owner_view_logs_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if not await is_owner(user_id):
        await callback_query.answer("❌ Access denied.", show_alert=True)
        return
        
    await callback_query.answer("Fetching audit trail...")
    logs = await get_recent_audit_logs(15)
    
    if not logs:
        log_text = "📜 <b>Audit Trail is empty.</b>"
    else:
        log_lines = ["📜 <b>Recent Audit Logs (Last 15):</b>\n"]
        for l in logs:
            clean_time = l["timestamp"].replace("T", " ").split(".")[0]
            log_lines.append(
                f"• <code>[{clean_time}]</code> Admin <code>{l['actor_id']}</code>: "
                f"<b>{l['action']}</b> - <i>{l['details']}</i>"
            )
        log_text = "\n\n".join(log_lines)
        
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back to Owner Board", callback_data="owner_panel_main")]
    ])
    
    await callback_query.message.edit_text(text=log_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^owner_view_admins$"))
async def owner_view_admins_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if not await is_owner(user_id):
        await callback_query.answer("❌ Access denied.", show_alert=True)
        return
        
    await callback_query.answer("Fetching admin list...")
    admins = await list_users_by_role("admin")
    
    if not admins:
        admin_text = "👮 <b>No sub-admins configured yet.</b>\nUse <code>/addadmin [telegram_id]</code> to add one."
    else:
        admin_lines = ["👮 <b>Active Sub-Admins List:</b>\n"]
        for idx, adm in enumerate(admins, 1):
            admin_lines.append(f"{idx}. ID: <code>{adm['telegram_id']}</code> | @{adm['username'] or 'None'}")
        admin_text = "\n".join(admin_lines)
        
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back to Owner Board", callback_data="owner_panel_main")]
    ])
    await callback_query.message.edit_text(text=admin_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^owner_broadcast_btn$"))
async def owner_broadcast_btn_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if not await is_owner(user_id):
        await callback_query.answer("❌ Access denied.", show_alert=True)
        return
    await callback_query.answer()
    await client.send_message(
        chat_id=user_id,
        text="📢 <b>Broadcast</b>\n\nReply to this message with the content you want to broadcast to all users.\n\n<code>/broadcast</code>",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Back", callback_data="owner_panel_main")]
        ])
    )

# ─── OWNER COMMAND HANDLERS ───────────────────────────────────────────────────

@Client.on_message(filters.command("addadmin") & filters.private)
async def addadmin_command(client: Client, message: Message):
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    args = message.command
    if len(args) < 2:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/addadmin [telegram_id]</code>")
        return
        
    try:
        target_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid Telegram User ID.")
        return
        
    updated = await update_user_role(target_id, "admin")
    if updated:
        await add_audit_log(owner_id, "ADD_ADMIN", f"Promoted user {target_id} to Sub-Admin")
        
        log_msg = (
            f"👑 <b>[Audit] New Sub-Admin</b>\n\n"
            f"• <b>Owner</b>: @{message.from_user.username or 'None'} (ID: <code>{owner_id}</code>)\n"
            f"• <b>New Admin</b>: <code>{target_id}</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"🟢 <b>User {target_id} promoted to Sub-Admin.</b>")
        
        try:
            await client.send_message(
                chat_id=target_id,
                text="🎉 <b>Congratulations!</b>\nYou have been promoted to Sub-Admin."
            )
        except Exception:
            pass
    else:
        user = await get_user(target_id)
        if not user:
            await message.reply_text("❌ <b>Error:</b> User must register with this bot first.")
        else:
            await message.reply_text("❌ Failed to promote user.")

@Client.on_message(filters.command("removeadmin") & filters.private)
async def removeadmin_command(client: Client, message: Message):
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    args = message.command
    if len(args) < 2:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/removeadmin [telegram_id]</code>")
        return
        
    try:
        target_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid Telegram User ID.")
        return
        
    updated = await update_user_role(target_id, "user")
    if updated:
        await add_audit_log(owner_id, "REMOVE_ADMIN", f"Demoted user {target_id} to Regular User")
        
        log_msg = (
            f"👑 <b>[Audit] Sub-Admin Demoted</b>\n\n"
            f"• <b>Owner</b>: @{message.from_user.username or 'None'} (ID: <code>{owner_id}</code>)\n"
            f"• <b>User</b>: <code>{target_id}</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"🟢 <b>User {target_id} demoted to Regular User.</b>")
        
        try:
            await client.send_message(
                chat_id=target_id,
                text="⚠️ <b>Role Revoked:</b> Your Sub-Admin privileges have been revoked."
            )
        except Exception:
            pass
    else:
        await message.reply_text("❌ Failed to demote user.")

@Client.on_message(filters.command("listadmins") & filters.private)
async def listadmins_command(client: Client, message: Message):
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    admins = await list_users_by_role("admin")
    if not admins:
        await message.reply_text("👮 <b>No sub-admins found.</b>")
        return
        
    lines = ["👮 <b>Bot Sub-Admins list:</b>\n"]
    for idx, adm in enumerate(admins, 1):
        lines.append(f"{idx}. ID: <code>{adm['telegram_id']}</code> | @{adm['username'] or 'None'}")
        
    await message.reply_text("\n".join(lines))

@Client.on_message(filters.command("stats") & filters.private)
async def stats_command(client: Client, message: Message):
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    stats = await get_financial_stats()
    keys_data = load_keys()
    total_keys = len(keys_data.get("keys", []))
    
    stats_text = (
        f"📊 <b>{config.BRAND_NAME} Stats:</b>\n\n"
        f"• <b>Total Sales</b>: <code>₹{stats['total_sales']:.2f}</code>\n"
        f"• <b>Approved</b>: <code>{stats['approved_count']}</code>\n"
        f"• <b>Pending</b>: <code>{stats['pending_count']}</code>\n"
        f"• <b>Rejected</b>: <code>{stats['rejected_count']}</code>\n"
        f"• <b>Total Keys</b>: <code>{total_keys}</code>"
    )
    await message.reply_text(stats_text)

@Client.on_message(filters.command("logs") & filters.private)
async def logs_command(client: Client, message: Message):
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    logs = await get_recent_audit_logs(20)
    if not logs:
        await message.reply_text("📜 <b>Audit Trail is empty.</b>")
        return
        
    log_lines = ["📜 <b>Recent Audit logs (Last 20):</b>\n"]
    for l in logs:
        clean_time = l["timestamp"].replace("T", " ").split(".")[0]
        log_lines.append(
            f"• <code>[{clean_time}]</code> Admin <code>{l['actor_id']}</code>: "
            f"<b>{l['action']}</b> - <i>{l['details']}</i>"
        )
    await message.reply_text("\n\n".join(log_lines))

@Client.on_message(filters.command("broadcast") & filters.private)
async def broadcast_command(client: Client, message: Message):
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    if not message.reply_to_message:
        await message.reply_text(
            "⚠️ <b>Usage:</b>\n"
            "1. Write/send your broadcast message in this chat.\n"
            "2. Reply to that message with <code>/broadcast</code>."
        )
        return
        
    reply_msg = message.reply_to_message
    await message.reply_text("⏳ <b>Starting broadcast...</b>")
    
    # Fetch all user IDs
    from database.connection import get_db
    import asyncio
    user_ids = []
    async with get_db() as db:
        async with db.execute("SELECT telegram_id FROM users") as cursor:
            rows = await cursor.fetchall()
            user_ids = [row["telegram_id"] for row in rows]
        
    # Include owner and admins
    admins = await list_users_by_role("admin")
    for a in admins:
        if a["telegram_id"] not in user_ids:
            user_ids.append(a["telegram_id"])
    
    success_count = 0
    fail_count = 0
    
    for uid in user_ids:
        try:
            await reply_msg.copy(chat_id=uid)
            success_count += 1
            await asyncio.sleep(0.05)
        except Exception:
            fail_count += 1
            
    await message.reply_text(
        f"✅ <b>Broadcast Completed!</b>\n\n"
        f"• <b>Sent Successfully</b>: <code>{success_count} chats</code>\n"
        f"• <b>Failed/Blocked</b>: <code>{fail_count} chats</code>"
    )

@Client.on_message(filters.command("genkey") & filters.private)
async def genkey_owner_command(client: Client, message: Message):
    """Owner can generate keys for any user"""
    owner_id = message.from_user.id
    if not await is_owner(owner_id):
        return
        
    # Reuse the admin genkey function
    from .admin import genkey_command
    await genkey_command(client, message)