# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import json
import logging
import secrets
import string
from pathlib import Path
from datetime import datetime, timedelta
from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.user_db import is_admin_or_owner, is_owner, get_user, ban_user, unban_user, update_user_tier
from database.key_db import get_user_keys, get_key_tier, save_key_mapping, update_key_limit
from database.payment_db import get_pending_transactions
from database.log_db import add_audit_log
import config

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.admin")

KEYS_FILE = Path("keys.json")

async def send_log_group_message(client: Client, text: str):
    """Forward administrative audit alerts strictly to the Log Channel."""
    if config.LOG_CHANNEL_ID:
        try:
            await client.send_message(chat_id=config.LOG_CHANNEL_ID, text=text)
        except Exception as e:
            LOGGER.error(f"Failed to post to log channel: {e}")

def load_keys():
    if KEYS_FILE.exists():
        with open(KEYS_FILE, 'r') as f:
            return json.load(f)
    return {"keys": []}

def save_keys(data):
    with open(KEYS_FILE, 'w') as f:
        json.dump(data, f, indent=2, default=str)

@Client.on_callback_query(filters.regex("^admin_panel_main$"))
async def admin_panel_main_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if not await is_admin_or_owner(user_id):
        await callback_query.answer("❌ Access denied.", show_alert=True)
        return
        
    await callback_query.answer("Loading Admin Panel...")
    
    pending_txs = await get_pending_transactions()
    
    panel_text = (
        f"👮 <b>{config.BRAND_NAME} Admin Control Center</b>\n\n"
        f"• <b>Pending Payments</b>: <code>{len(pending_txs)}</code>\n\n"
        "⚡ <b>Quick Admin Commands (Private Chat):</b>\n"
        "• <b>Generate Key</b>:\n"
        "  <code>/genkey [telegram_id] [daily_limit] [expires_days] [label]</code>\n"
        "• <b>Suspend API Key</b>:\n"
        "  <code>/suspend [api_key]</code>\n"
        "• <b>Unsuspend API Key</b>:\n"
        "  <code>/unsuspend [api_key]</code>\n"
        "• <b>Ban Telegram User</b>:\n"
        "  <code>/ban [telegram_id]</code>\n"
        "• <b>Unban Telegram User</b>:\n"
        "  <code>/unban [telegram_id]</code>\n"
        "• <b>Set Key Limit</b>:\n"
        "  <code>/setlimit [api_key] [new_limit]</code>\n"
        "• <b>Set Key Expiry</b>:\n"
        "  <code>/setexpiry [api_key] [days]</code>"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"📥 Pending Payments ({len(pending_txs)})", callback_data="admin_pending_payments")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]
    ])
    
    await callback_query.message.edit_text(text=panel_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^admin_pending_payments$"))
async def admin_pending_payments_callback(client: Client, callback_query: CallbackQuery):
    admin_id = callback_query.from_user.id
    if not await is_admin_or_owner(admin_id):
        await callback_query.answer("❌ Access denied.", show_alert=True)
        return
        
    pending = await get_pending_transactions()
    if not pending:
        await callback_query.answer("No pending payments found.", show_alert=True)
        return
        
    await callback_query.answer("Loading pending payments...")
    
    text_lines = ["📥 <b>Pending Payments List:</b>\n"]
    for idx, tx in enumerate(pending[:15], 1):
        plan_limit = config.PLANS.get(tx['plan_name'], {}).get('limit', 1000)
        plan_days = config.PLANS.get(tx['plan_name'], {}).get('validity_days', 30)
        text_lines.append(
            f"<b>{idx}.</b> ID: <code>{tx['id']}</code> | User: <code>{tx['telegram_id']}</code>\n"
            f"   <b>Plan</b>: {tx['plan_name']} (₹{tx['amount']:.2f})\n"
            f"   <b>Method</b>: {tx['method']} | <b>Ref</b>: <code>{tx['ref_id']}</code>\n"
            f"   <b>Command to generate key</b>:\n"
            f"   <code>/genkey {tx['telegram_id']} {plan_limit} {plan_days} {tx['plan_name']}</code>"
        )
        text_lines.append("─" * 20)
        
    text = "\n".join(text_lines)
    if text.endswith("─" * 20):
        text = text[:-21]
        
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back to Admin Control", callback_data="admin_panel_main")]
    ])
    
    await callback_query.message.edit_text(text=text, reply_markup=keyboard)

# ─── COMMAND HANDLERS ─────────────────────────────────────────────────────────

@Client.on_message(filters.command("genkey") & filters.private)
async def genkey_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        await message.reply_text("❌ <b>Access Denied:</b> Admin only.")
        return
        
    args = message.command
    if len(args) < 3:
        usage = (
            "⚠️ <b>Usage:</b>\n"
            "<code>/genkey [telegram_id] [daily_limit] [expires_days] [label]</code>\n\n"
            "Example: <code>/genkey 6502237398 5000 30 PremiumUser</code>\n"
            "Or from pending payments: <code>/genkey 6502237398 5000 30 Pro</code>"
        )
        await message.reply_text(usage)
        return
        
    try:
        tg_id = int(args[1])
        daily_limit = int(args[2])
        expires_days = int(args[3]) if len(args) > 3 else 30
        label = args[4] if len(args) > 4 else f"Custom Key for {tg_id}"
    except ValueError:
        await message.reply_text("❌ <b>Error:</b> ID and limit must be numeric integers.")
        return
    
    # Check if target user exists
    user = await get_user(tg_id)
    if not user:
        await message.reply_text(f"❌ <b>Error:</b> User <code>{tg_id}</code> is not registered.")
        return
    
    await message.reply_text("⏳ Generating key...")
    
    # Generate key
    random_str = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(28))
    api_key = f"{config.BRAND_PREFIX}{random_str}"
    created_at = datetime.now().isoformat()
    expires_at = (datetime.now() + timedelta(days=expires_days)).isoformat()
    
    # Save to database
    saved = await save_key_mapping(tg_id, api_key, label, daily_limit)
    
    if saved:
        # 🟢 FIX: Update user tier in database
        await update_user_tier(tg_id, label)
        
        # Save to keys.json
        keys_data = load_keys()
        if "keys" not in keys_data:
            keys_data["keys"] = []
        
        keys_data["keys"].append({
            "api_key": api_key,
            "user_id": str(tg_id),
            "tier": label,
            "daily_limit": daily_limit,
            "created_at": created_at,
            "expires_at": expires_at,
            "status": "active",
            "label": label,
            "usage": {"today": {"requests": 0, "audio": 0, "video": 0}, "total": {"requests": 0, "audio": 0, "video": 0}}
        })
        save_keys(keys_data)
        
        await update_key_limit(api_key, daily_limit)
        await add_audit_log(admin_id, "GEN_KEY", f"Generated key {api_key} for User {tg_id}")
        
        # Notify log group
        log_msg = (
            f"📢 <b>[Audit] Key Generated</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>User ID</b>: <code>{tg_id}</code>\n"
            f"• <b>Key</b>: <code>{api_key}</code>\n"
            f"• <b>Limit</b>: <code>{daily_limit:,} reqs/day</code>\n"
            f"• <b>Validity</b>: <code>{expires_days} Days</code>\n"
            f"• <b>Tier</b>: <code>{label}</code>"
        )
        await send_log_group_message(client, log_msg)
        
        success_text = (
            f"🎉 <b>Key Generated Successfully!</b>\n\n"
            f"• <b>User ID</b>: <code>{tg_id}</code>\n"
            f"• <b>API Key</b>: <code>{api_key}</code>\n"
            f"• <b>Daily Limit</b>: <code>{daily_limit:,} requests/day</code>\n"
            f"• <b>Validity</b>: <code>{expires_days} Days</code>\n"
            f"• <b>Plan/Tier</b>: <code>{label}</code>\n"
            f"• <b>Status</b>: 🟢 Active"
        )
        await message.reply_text(success_text)
        
        # Notify user
        try:
            user_msg = (
                f"🔔 <b>Admin Generated an API Key for you!</b>\n\n"
                f"Your API key is active:\n\n"
                f"🔑 <code>{api_key}</code>\n\n"
                f"• <b>Daily Limit</b>: <code>{daily_limit:,} requests/day</code>\n"
                f"• <b>Validity</b>: <code>{expires_days} Days</code>\n"
                f"• <b>Plan</b>: <code>{label}</code>"
            )
            await client.send_message(chat_id=tg_id, text=user_msg)
        except Exception:
            pass
    else:
        await message.reply_text("❌ <b>Error:</b> Failed to save key in database.")

@Client.on_message(filters.command("suspend") & filters.private)
async def suspend_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        return
        
    args = message.command
    if len(args) < 2:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/suspend [api_key]</code>")
        return
        
    api_key = args[1].strip()
    
    keys_data = load_keys()
    found = False
    for k in keys_data.get("keys", []):
        if k.get("api_key") == api_key:
            k["status"] = "suspended"
            found = True
            break
    
    if found:
        save_keys(keys_data)
        
        from database.key_db import update_key_tier
        await update_key_tier(api_key, "suspended")
        
        await add_audit_log(admin_id, "SUSPEND_KEY", f"Suspended key {api_key}")
        
        log_msg = (
            f"📢 <b>[Audit] Key Suspended</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>Key</b>: <code>{api_key}</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"🔴 <b>Key suspended successfully.</b>\n<code>{api_key}</code>")
    else:
        await message.reply_text("❌ <b>Error:</b> Key not found.")

@Client.on_message(filters.command("unsuspend") & filters.private)
async def unsuspend_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        return
        
    args = message.command
    if len(args) < 2:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/unsuspend [api_key]</code>")
        return
        
    api_key = args[1].strip()
    
    keys_data = load_keys()
    found = False
    for k in keys_data.get("keys", []):
        if k.get("api_key") == api_key:
            k["status"] = "active"
            found = True
            break
    
    if found:
        save_keys(keys_data)
        
        from database.key_db import update_key_tier
        await update_key_tier(api_key, "active")
        
        await add_audit_log(admin_id, "UNSUSPEND_KEY", f"Unsuspended key {api_key}")
        
        log_msg = (
            f"📢 <b>[Audit] Key Unsuspended</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>Key</b>: <code>{api_key}</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"🟢 <b>Key unsuspended successfully.</b>\n<code>{api_key}</code>")
    else:
        await message.reply_text("❌ <b>Error:</b> Key not found.")

@Client.on_message(filters.command("ban") & filters.private)
async def ban_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        return
        
    args = message.command
    if len(args) < 2:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/ban [telegram_id]</code>")
        return
        
    try:
        tg_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid Telegram ID.")
        return
        
    user = await get_user(tg_id)
    if not user:
        await message.reply_text("❌ User not found.")
        return
        
    if user["role"] == "owner":
        await message.reply_text("❌ Cannot ban the owner.")
        return
        
    banned = await ban_user(tg_id)
    if banned:
        await add_audit_log(admin_id, "BAN_USER", f"Banned User {tg_id}")
        
        log_msg = (
            f"📢 <b>[Audit] User Banned</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>User ID</b>: <code>{tg_id}</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"🔒 <b>User {tg_id} has been banned.</b>")
    else:
        await message.reply_text("❌ Failed to ban user.")

@Client.on_message(filters.command("unban") & filters.private)
async def unban_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        return
        
    args = message.command
    if len(args) < 2:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/unban [telegram_id]</code>")
        return
        
    try:
        tg_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Invalid Telegram ID.")
        return
        
    unbanned = await unban_user(tg_id)
    if unbanned:
        await add_audit_log(admin_id, "UNBAN_USER", f"Unbanned User {tg_id}")
        
        log_msg = (
            f"📢 <b>[Audit] User Unbanned</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>User ID</b>: <code>{tg_id}</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"🔓 <b>User {tg_id} has been unbanned.</b>")
    else:
        await message.reply_text("❌ Failed to unban user.")

@Client.on_message(filters.command("setexpiry") & filters.private)
async def setexpiry_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        return
        
    args = message.command
    if len(args) < 3:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/setexpiry [api_key] [new_expiry_days]</code>")
        return
        
    api_key = args[1].strip()
    try:
        days = int(args[2])
    except ValueError:
        await message.reply_text("❌ Expiry days must be numeric.")
        return
    
    new_expiry = (datetime.now() + timedelta(days=days)).isoformat()
    
    keys_data = load_keys()
    found = False
    for k in keys_data.get("keys", []):
        if k.get("api_key") == api_key:
            k["expires_at"] = new_expiry
            k["status"] = "active"
            found = True
            break
    
    if found:
        save_keys(keys_data)
        await add_audit_log(admin_id, "SET_EXPIRY", f"Set expiry of key {api_key} to {days} days")
        
        log_msg = (
            f"📢 <b>[Audit] Key Expiry Updated</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>Key</b>: <code>{api_key}</code>\n"
            f"• <b>New Expiry</b>: <code>{days} Days</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"✅ <b>Expiry Updated:</b> Key expiry set to {days} days.")
    else:
        await message.reply_text("❌ Key not found.")

@Client.on_message(filters.command("setlimit") & filters.private)
async def setlimit_command(client: Client, message: Message):
    admin_id = message.from_user.id
    if not await is_admin_or_owner(admin_id):
        return
        
    args = message.command
    if len(args) < 3:
        await message.reply_text("⚠️ <b>Usage:</b> <code>/setlimit [api_key] [new_daily_limit]</code>")
        return
        
    api_key = args[1].strip()
    try:
        new_limit = int(args[2])
    except ValueError:
        await message.reply_text("❌ Limit must be numeric.")
        return
    
    keys_data = load_keys()
    found = False
    for k in keys_data.get("keys", []):
        if k.get("api_key") == api_key:
            k["daily_limit"] = new_limit
            found = True
            break
    
    if found:
        save_keys(keys_data)
        
        await update_key_limit(api_key, new_limit)
        
        await add_audit_log(admin_id, "SET_LIMIT", f"Set limit of key {api_key} to {new_limit}")
        
        log_msg = (
            f"📢 <b>[Audit] Key Limit Updated</b>\n\n"
            f"• <b>Admin</b>: @{message.from_user.username or 'None'} (ID: <code>{admin_id}</code>)\n"
            f"• <b>Key</b>: <code>{api_key}</code>\n"
            f"• <b>New Limit</b>: <code>{new_limit:,} reqs/day</code>"
        )
        await send_log_group_message(client, log_msg)
        await message.reply_text(f"✅ <b>Limit Updated:</b> Daily limit set to {new_limit:,} requests/day.")
    else:
        await message.reply_text("❌ Key not found.")