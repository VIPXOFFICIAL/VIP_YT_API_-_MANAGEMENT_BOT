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
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from database.user_db import add_or_update_user, get_user, is_user_banned, is_admin_or_owner
import config

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.start")

# File to store welcome image
WELCOME_IMAGE_FILE = "welcome_image.json"

def load_welcome_image():
    """Load welcome image file_id from JSON"""
    if Path(WELCOME_IMAGE_FILE).exists():
        with open(WELCOME_IMAGE_FILE, 'r') as f:
            data = json.load(f)
            return data.get("file_id")
    return None

def save_welcome_image(file_id):
    """Save welcome image file_id to JSON"""
    with open(WELCOME_IMAGE_FILE, 'w') as f:
        json.dump({"file_id": file_id}, f)

def get_main_menu_keyboard(role: str) -> InlineKeyboardMarkup:
    """Generate main menu buttons based on user role."""
    buttons = [
        [
            InlineKeyboardButton("🔑 My Keys", callback_data="view_my_keys"),
            InlineKeyboardButton("🆓 Free Trial", callback_data="get_free_trial")
        ],
        [
            InlineKeyboardButton("💎 Buy Paid Plan", callback_data="buy_plans_menu"),
            InlineKeyboardButton("👤 My Profile", callback_data="view_profile")
        ],
        [
            InlineKeyboardButton("📚 API Docs", callback_data="api_docs"),  # <-- NEW BUTTON
            InlineKeyboardButton("💬 Support", url=config.SUPPORT_GROUP_LINK)
        ],
        [
            InlineKeyboardButton("📢 Updates", url=config.UPDATES_CHANNEL_LINK)
        ]
    ]
    
    if role in ("admin", "owner"):
        buttons.append([InlineKeyboardButton("👮 Admin Panel ⚙️", callback_data="admin_panel_main")])
    if role == "owner":
        buttons.append([InlineKeyboardButton("👑 Owner Control ⚙️", callback_data="owner_panel_main")])
        
    return InlineKeyboardMarkup(buttons)

async def check_ban(client: Client, user_id: int, interaction) -> bool:
    """Helper to check if a user is banned."""
    if await is_user_banned(user_id):
        banned_msg = "❌ <b>You are banned from using this bot.</b>\nContact support for review."
        if isinstance(interaction, Message):
            await interaction.reply_text(banned_msg)
        elif isinstance(interaction, CallbackQuery):
            await interaction.answer("❌ You are banned.", show_alert=True)
            await interaction.message.edit_text(banned_msg)
        return True
    return False

# ─── START COMMAND ────────────────────────────────────────────────────────────

@Client.on_message(filters.command("start") & filters.private)
async def start_handler(client: Client, message: Message):
    user_id = message.from_user.id
    username = message.from_user.username
    
    if await check_ban(client, user_id, message):
        return

    user_data = await add_or_update_user(user_id, username)
    role = user_data["role"]
    
    welcome_text = (
        f"🤖 <b>{config.BRAND_NAME} Dashboard</b>\n\n"
        "Manage your API keys, check balances, upgrade subscription tiers, "
        "and monitor key usage progress bars.\n\n"
        f"• <b>Your ID</b>: <code>{user_id}</code>\n"
        f"• <b>Tier</b>: <code>{user_data['tier']}</code>\n"
        f"• <b>Balance</b>: <code>₹{user_data['wallet_balance']:.2f}</code>\n\n"
        "👇 Select an option:"
    )
    
    # Check if welcome image exists
    welcome_image = load_welcome_image()
    
    if welcome_image:
        try:
            await message.reply_photo(
                photo=welcome_image,
                caption=welcome_text,
                reply_markup=get_main_menu_keyboard(role)
            )
            return
        except Exception as e:
            LOGGER.error(f"Failed to send welcome image: {e}")
    
    # Fallback: send without image
    await message.reply_text(
        text=welcome_text,
        reply_markup=get_main_menu_keyboard(role)
    )

# ─── MAIN MENU CALLBACK ──────────────────────────────────────────────────────

@Client.on_callback_query(filters.regex("^main_menu$"))
async def main_menu_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if await check_ban(client, user_id, callback_query):
        return
        
    user_data = await get_user(user_id)
    if not user_data:
        user_data = await add_or_update_user(user_id, callback_query.from_user.username)
        
    role = user_data["role"]
    
    welcome_text = (
        f"🤖 <b>{config.BRAND_NAME} Dashboard</b>\n\n"
        "Manage your API keys, check balances, upgrade subscription tiers, "
        "and monitor key usage progress bars.\n\n"
        f"• <b>Your ID</b>: <code>{user_id}</code>\n"
        f"• <b>Tier</b>: <code>{user_data['tier']}</code>\n"
        f"• <b>Balance</b>: <code>₹{user_data['wallet_balance']:.2f}</code>\n\n"
        "👇 Select an option:"
    )
    
    # Check if welcome image exists
    welcome_image = load_welcome_image()
    
    if welcome_image:
        try:
            await callback_query.message.delete()
            await client.send_photo(
                chat_id=user_id,
                photo=welcome_image,
                caption=welcome_text,
                reply_markup=get_main_menu_keyboard(role)
            )
            return
        except Exception as e:
            LOGGER.error(f"Failed to send welcome image: {e}")
    
    await callback_query.message.edit_text(
        text=welcome_text,
        reply_markup=get_main_menu_keyboard(role)
    )

# ─── API DOCS CALLBACK ──────────────────────────────────────────────────────

@Client.on_callback_query(filters.regex("^api_docs$"))
async def api_docs_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if await check_ban(client, user_id, callback_query):
        return
    
    docs_text = (
        "📚 <b>API Documentation</b>\n\n"
        "<b>Base URL:</b> <code>https://vipytapi.site/</code>\n\n"
        "<b>Endpoint:</b> <code>GET /download</code>\n"
        "<b>Params:</b> url, type (audio/video), api_key\n\n"
        "A ready-to-use Python client <b>(Youtube.py)</b> is available below, "
        "showing exactly how to call the API for audio and video downloads."
    )
    
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🌐 Website", url="https://vipytapi.site"),
            InlineKeyboardButton("📥 Download Youtube.py", callback_data="download_youtube_py")
        ],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]
    ])
    
    await callback_query.message.edit_text(text=docs_text, reply_markup=keyboard)

# ─── DOWNLOAD YOUTUBE.PY ────────────────────────────────────────────────────

@Client.on_callback_query(filters.regex("^download_youtube_py$"))
async def download_youtube_py_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if await check_ban(client, user_id, callback_query):
        return
    
    # Check if Youtube.py exists in downloads folder
    file_path = Path("downloads/Youtube.py")
    
    if file_path.exists():
        try:
            await callback_query.answer("📥 Downloading Youtube.py...")
            await client.send_document(
                chat_id=user_id,
                document=str(file_path),
                caption="📄 <b>Youtube.py</b>\n\nPython client example for VIP X OFFICIAL API."
            )
            # Keep the API Docs message as is
            await callback_query.answer("✅ File sent!", show_alert=True)
        except Exception as e:
            LOGGER.error(f"Failed to send Youtube.py: {e}")
            await callback_query.answer("❌ Failed to send file. Contact admin.", show_alert=True)
    else:
        await callback_query.answer("❌ Youtube.py not found. Contact admin.", show_alert=True)

# ─── VIEW PROFILE CALLBACK ─────────────────────────────────────────────────

@Client.on_callback_query(filters.regex("^view_profile$"))
async def view_profile_callback(client: Client, callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    if await check_ban(client, user_id, callback_query):
        return
        
    user_data = await get_user(user_id)
    
    profile_text = (
        "👤 <b>My Profile</b>\n\n"
        f"• <b>Telegram ID</b>: <code>{user_id}</code>\n"
        f"• <b>Username</b>: @{user_data['username'] or 'None'}\n"
        f"• <b>Subscription Tier</b>: <code>{user_data['tier']}</code>\n"
        f"• <b>Account Role</b>: <code>{user_data['role'].upper()}</code>\n"
        f"• <b>Wallet Balance</b>: <code>₹{user_data['wallet_balance']:.2f}</code>\n"
        f"• <b>Registered On</b>: <code>{user_data['created_at'].split('T')[0]}</code>\n\n"
        "💡 <i>Need to top up your wallet or change plans? Go to the Buy Paid Plan menu.</i>"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 Buy Paid Plan", callback_data="buy_plans_menu")],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")]
    ])
    
    await callback_query.message.edit_text(
        text=profile_text,
        reply_markup=keyboard
    )


# ─── ADMIN COMMAND: SET WELCOME IMAGE ──────────────────────────────────────

@Client.on_message(filters.command("setwelcome") & filters.private)
async def set_welcome_image(client: Client, message: Message):
    """Admin command to set welcome image"""
    user_id = message.from_user.id
    
    # Check if user is admin or owner
    if not await is_admin_or_owner(user_id):
        await message.reply_text("❌ <b>Access Denied:</b> Admin only.")
        return
    
    # Check if message has a photo
    if not message.reply_to_message or not message.reply_to_message.photo:
        usage = (
            "🖼️ <b>Set Welcome Image</b>\n\n"
            "Reply to an image with this command:\n"
            "<code>/setwelcome</code>\n\n"
            "This image will be sent when users start the bot."
        )
        await message.reply_text(usage)
        return
    
    # Get photo file_id
    photo = message.reply_to_message.photo
    file_id = photo.file_id
    
    # Save to JSON
    save_welcome_image(file_id)
    
    await message.reply_text(
        "✅ <b>Welcome Image Updated Successfully!</b>\n\n"
        "The new welcome image will be sent to all users who start the bot."
    )


# ─── OWNER COMMAND: REMOVE WELCOME IMAGE ──────────────────────────────────

@Client.on_message(filters.command("removewelcome") & filters.private)
async def remove_welcome_image(client: Client, message: Message):
    """Owner command to remove welcome image"""
    user_id = message.from_user.id
    
    # Check if user is owner
    from database.user_db import is_owner
    if not await is_owner(user_id):
        await message.reply_text("❌ <b>Access Denied:</b> Owner only.")
        return
    
    # Remove file
    if Path(WELCOME_IMAGE_FILE).exists():
        Path(WELCOME_IMAGE_FILE).unlink()
        await message.reply_text("✅ <b>Welcome Image Removed!</b>\n\nThe welcome image will no longer be sent.")
    else:
        await message.reply_text("ℹ️ No welcome image is currently set.")