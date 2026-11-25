# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import httpx
import logging
import secrets
import string
from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.key_db import has_free_key, save_key_mapping, update_key_tier, get_user_keys
from database.user_db import update_user_tier
import config

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.free_key")

@Client.on_callback_query(filters.regex("^get_free_trial$"))
async def get_free_trial_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    
    # Check if user already has a free key
    if await has_free_key(user_id):
        already_has_msg = (
            "⚠️ <b>Quota Limit Reached!</b>\n\n"
            "You have already generated your 1 allowed Free Trial API Key.\n\n"
            "• Free trial keys expire in 28 days and <b>cannot</b> be renewed until expired.\n"
            "• Check your existing key in the <b>🔑 My Keys</b> menu.\n"
            "• Upgrade your tier in the <b>💎 Buy Paid Plan</b> menu to continue."
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔑 My Keys", callback_data="view_my_keys")],
            [InlineKeyboardButton("💎 Buy Paid Plan", callback_data="buy_plans_menu")],
            [InlineKeyboardButton("🔙 Back", callback_data="main_menu")]
        ])
        await callback_query.message.edit_text(text=already_has_msg, reply_markup=keyboard)
        return
    
    await callback_query.answer("Generating your Free API Key... Please wait.")
    await callback_query.message.edit_text(
        "⏳ <b>Generating your free API Key...</b>",
        reply_markup=None
    )
    
    # Generate Free Key
    random_str = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(28))
    api_key = f"{config.BRAND_PREFIX}{random_str}"
    
    from datetime import datetime, timedelta
    created_at = datetime.now().isoformat()
    expires_at = (datetime.now() + timedelta(days=28)).isoformat()
    
    # Save locally
    saved = await save_key_mapping(user_id, api_key, "Free", daily_limit=1000)
    
    if saved:
        await update_user_tier(user_id, "Free")
        
        # Also save to keys.json for API validation
        import json
        from pathlib import Path
        
        keys_file = Path("keys.json")
        if keys_file.exists():
            with open(keys_file, 'r') as f:
                data = json.load(f)
        else:
            data = {"keys": []}
        
        data["keys"].append({
            "api_key": api_key,
            "user_id": str(user_id),
            "tier": "Free",
            "daily_limit": 1000,
            "created_at": created_at,
            "expires_at": expires_at,
            "status": "active",
            "label": "Free Trial Key",
            "usage": {"today": {"requests": 0, "audio": 0, "video": 0}, "total": {"requests": 0, "audio": 0, "video": 0}}
        })
        
        with open(keys_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        success_text = (
            "🎉 <b>Free API Key Generated Successfully!</b>\n\n"
            "Your 28-day Free Trial is active. Tap the key to copy it:\n\n"
            f"🔑 <code>{api_key}</code>\n\n"
            f"• <b>Daily Limit</b>: <code>1,000 requests/day</code>\n"
            f"• <b>Validity</b>: <code>28 Days</code>\n"
            f"• <b>Status</b>: 🟢 Active\n\n"
            "⚠️ <b>How to Use:</b>\n"
            "Add the parameter <code>&api_key=YOUR_KEY</code> to your API requests."
        )
        
        # Log to channel
        try:
            log_msg = (
                f"📢 <b>[Free Key Generated]</b>\n\n"
                f"• <b>User</b>: @{callback_query.from_user.username or 'None'} (ID: <code>{user_id}</code>)\n"
                f"• <b>Plan</b>: Free Trial (28 Days)\n"
                f"• <b>Key Generated</b>: <code>{api_key}</code>\n"
                f"• <b>Status</b>: 🟢 Activated"
            )
            if config.LOG_CHANNEL_ID:
                await client.send_message(chat_id=config.LOG_CHANNEL_ID, text=log_msg)
        except Exception as e:
            LOGGER.error(f"Failed to send log: {e}")
    else:
        success_text = "❌ <b>Database Error:</b> Failed to save key. Contact Admin."
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔑 My Keys", callback_data="view_my_keys")],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]
    ])
    
    await callback_query.message.edit_text(text=success_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^renew_free_trial_key$"))
async def renew_free_trial_key_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    await callback_query.answer("Checking your Free Key eligibility...")
    
    local_keys = await get_user_keys(user_id)
    free_key_item = None
    for k in local_keys:
        if k["tier"] == "Free":
            free_key_item = k
            break
            
    if not free_key_item:
        await callback_query.answer("❌ You don't have an expired Free Trial key.", show_alert=True)
        return
        
    api_key = free_key_item["api_key"]
    
    # Check eligibility
    from datetime import datetime, timedelta
    created_at_str = free_key_item.get("created_at")
    is_expired = False
    
    try:
        if created_at_str:
            created_dt = datetime.fromisoformat(created_at_str)
            if (datetime.now() - created_dt).total_seconds() >= (28 * 86400):
                is_expired = True
    except Exception:
        is_expired = True
        
    if not is_expired:
        await callback_query.answer("⚠️ Your Free Key is still active!", show_alert=True)
        return
    
    await callback_query.message.edit_text("⏳ <b>Renewing your Free API Key...</b>", reply_markup=None)
    
    new_created_at = datetime.now().isoformat()
    new_expires_at = (datetime.now() + timedelta(days=28)).isoformat()
    
    # Update in database
    from database.connection import get_db
    async with get_db() as db:
        await db.execute(
            "UPDATE user_keys SET created_at = ?, daily_limit = 1000 WHERE api_key = ?",
            (new_created_at, api_key)
        )
        await db.commit()
    
    # Update in keys.json
    import json
    from pathlib import Path
    keys_file = Path("keys.json")
    if keys_file.exists():
        with open(keys_file, 'r') as f:
            data = json.load(f)
        for k in data.get("keys", []):
            if k.get("api_key") == api_key:
                k["created_at"] = new_created_at
                k["expires_at"] = new_expires_at
                k["status"] = "active"
                break
        with open(keys_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    await update_user_tier(user_id, "Free")
    
    renewed_text = (
        "🎉 <b>Free API Key Renewed Successfully!</b>\n\n"
        "Your 28-day Free Trial is active again:\n\n"
        f"🔑 <code>{api_key}</code>\n\n"
        f"• <b>Daily Limit</b>: <code>1,000 requests/day</code>\n"
        f"• <b>Validity</b>: <code>28 Days</code>\n"
        f"• <b>Status</b>: 🟢 Active"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔑 My Keys", callback_data="view_my_keys")],
        [InlineKeyboardButton("💎 Upgrade to Paid Plan", callback_data="buy_plans_menu")],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]
    ])
    
    await callback_query.message.edit_text(text=renewed_text, reply_markup=keyboard)