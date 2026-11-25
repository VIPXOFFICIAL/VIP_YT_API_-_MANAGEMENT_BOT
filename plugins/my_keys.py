# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import json
import logging
from pathlib import Path
from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.key_db import get_user_keys
from database.connection import get_db
from utils.formatters import draw_progress_bar, format_time_left, clean_date_str
import config

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.my_keys")

KEYS_FILE = Path("keys.json")

def load_keys():
    if KEYS_FILE.exists():
        with open(KEYS_FILE, 'r') as f:
            return json.load(f)
    return {"keys": []}

def save_keys(data):
    with open(KEYS_FILE, 'w') as f:
        json.dump(data, f, indent=2, default=str)

@Client.on_callback_query(filters.regex("^view_my_keys$"))
async def view_my_keys_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    
    await callback_query.answer("Loading keys...")
    
    # Fetch keys from database
    local_keys = await get_user_keys(user_id)
    
    if not local_keys:
        no_keys_text = (
            "🔑 <b>My API Keys</b>\n\n"
            "You do not have any API keys registered yet.\n\n"
            "• Tap <b>Free Trial</b> to get a free 28-day API key.\n"
            "• Tap <b>Buy Plan</b> to purchase a premium tier key."
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🆓 Free Trial", callback_data="get_free_trial")],
            [InlineKeyboardButton("💎 Buy Paid Plan", callback_data="buy_plans_menu")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]
        ])
        await callback_query.message.edit_text(text=no_keys_text, reply_markup=keyboard)
        return
    
    # Load keys from keys.json for status
    keys_data = load_keys()
    all_keys = keys_data.get("keys", [])
    
    response_blocks = []
    
    for idx, local_k in enumerate(local_keys, 1):
        api_key = local_k["api_key"]
        tier = local_k["tier"]
        daily_limit = local_k.get("daily_limit", 1000)
        
        # Get full info from keys.json
        key_info = None
        for k in all_keys:
            if k.get("api_key") == api_key:
                key_info = k
                break
        
        status_str = "Active"
        today_req = 0
        today_audio = 0
        today_video = 0
        alltime_req = 0
        alltime_audio = 0
        alltime_video = 0
        expires_at = "N/A"
        
        if key_info:
            status_str = key_info.get("status", "Active").capitalize()
            expires_at = key_info.get("expires_at", "N/A")
            
            usage = key_info.get("usage", {})
            today_usage = usage.get("today", {})
            total_usage = usage.get("total", {})
            
            today_req = today_usage.get("requests", 0)
            today_audio = today_usage.get("audio", 0)
            today_video = today_usage.get("video", 0)
            alltime_req = total_usage.get("requests", 0)
            alltime_audio = total_usage.get("audio", 0)
            alltime_video = total_usage.get("video", 0)
        
        # Check expiry
        from datetime import datetime
        if expires_at != "N/A":
            try:
                exp_date = datetime.fromisoformat(expires_at)
                if datetime.now() > exp_date:
                    status_str = "Expired"
            except:
                pass
        
        remaining = max(0, daily_limit - today_req)
        
        block = (
            f"🔑 <b>API Key #{idx}</b>\n\n"
            f"<b>Key:</b> <code>{api_key}</code>\n"
            f"<b>Tier:</b> {tier}\n"
            f"<b>Status:</b> {status_str}\n"
            f"<b>Daily Limit:</b> {daily_limit:,}\n\n"
            "<b>📊 Today's Usage:</b>\n"
            f"• Requests: {today_req:,}\n"
            f"• Audio: {today_audio:,}\n"
            f"• Video: {today_video:,}\n"
            f"• Remaining: {remaining:,}\n"
            f"{draw_progress_bar(today_req, daily_limit)}\n\n"
            "<b>📈 All-Time Usage:</b>\n"
            f"• Total Requests: {alltime_req:,}\n"
            f"• Total Audio: {alltime_audio:,}\n"
            f"• Total Video: {alltime_video:,}\n\n"
            f"<b>⏳ Expires:</b> {format_time_left(expires_at) if expires_at != 'N/A' else 'Never'}"
        )
        response_blocks.append(block)
    
    dashboard_text = "\n\n────────────────────────\n\n".join(response_blocks)
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 Buy Paid Plan", callback_data="buy_plans_menu")],
        [InlineKeyboardButton("🔄 Refresh", callback_data="view_my_keys")],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]
    ])
    
    from pyrogram.errors import MessageNotModified
    try:
        await callback_query.message.edit_text(text=dashboard_text, reply_markup=keyboard)
    except MessageNotModified:
        await callback_query.answer("Updated.")