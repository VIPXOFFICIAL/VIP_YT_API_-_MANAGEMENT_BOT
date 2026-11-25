# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import time
import logging
import json
import secrets
import string
from pathlib import Path
from pyrogram import Client, filters
from pyrogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)
from database.user_db import get_user, update_user_tier
from database.key_db import save_key_mapping, get_user_keys, update_key_tier
from database.payment_db import (
    create_transaction, get_transaction, update_transaction_status,
    get_latest_pending_transaction, get_user_transactions,
    get_transaction_by_ref, auto_approve_transaction  # <-- FIXED
)
from database.log_db import add_audit_log
from utils.upi_qr import generate_upi_qr_bytes
import config

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.plans")

# Pricing Plan Catalog
PLANS = config.PLANS

SUPPORT_FOOTER = f"\n\n💬 <b>Need help?</b> Contact Support: {config.SUPPORT_GROUP_LINK}"

def get_plans_keyboard() -> InlineKeyboardMarkup:
    """Generate pricing plans list keyboard."""
    buttons = []
    for plan, details in PLANS.items():
        if plan == "Free":
            continue
        price = details['price']
        limit = details['limit']
        days = details['validity_days']
        buttons.append([
            InlineKeyboardButton(
                f"{plan} Plan - ₹{price:.0f} ({limit // 1000}k/day, {days}d)",
                callback_data=f"select_plan_{plan.lower()}"
            )
        ])
    buttons.append([InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)

async def generate_premium_key(user_id: int, plan_name: str) -> str:
    """Generate a premium key manually."""
    random_str = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(28))
    api_key = f"{config.BRAND_PREFIX}{random_str}"
    
    plan = PLANS[plan_name]
    daily_limit = plan["limit"]
    validity_days = plan["validity_days"]
    
    from datetime import datetime, timedelta
    created_at = datetime.now().isoformat()
    expires_at = (datetime.now() + timedelta(days=validity_days)).isoformat()
    
    # Save to database
    saved = await save_key_mapping(user_id, api_key, plan_name, daily_limit)
    
    if saved:
        await update_user_tier(user_id, plan_name)
        
        # Save to keys.json
        keys_file = Path("keys.json")
        if keys_file.exists():
            with open(keys_file, 'r') as f:
                data = json.load(f)
        else:
            data = {"keys": []}
        
        data["keys"].append({
            "api_key": api_key,
            "user_id": str(user_id),
            "tier": plan_name,
            "daily_limit": daily_limit,
            "created_at": created_at,
            "expires_at": expires_at,
            "status": "active",
            "label": f"{plan_name} Key",
            "usage": {"today": {"requests": 0, "audio": 0, "video": 0}, "total": {"requests": 0, "audio": 0, "video": 0}}
        })
        
        with open(keys_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        return api_key
    
    return None

@Client.on_callback_query(filters.regex("^buy_plans_menu$"))
async def buy_plans_callback(client: Client, callback_query: CallbackQuery):
    plans_text = (
        f"💎 <b>{config.BRAND_NAME} Premium Pricing Plans:</b>\n\n"
        "💳 <b>Starter</b>: ₹39/month | 1,000 reqs/day\n"
        "💳 <b>Basic</b>: ₹99/month | 5,000 reqs/day\n"
        "💳 <b>Pro ⭐</b>: ₹249/month | 15,000 reqs/day\n"
        "💳 <b>Business</b>: ₹499/month | 40,000 reqs/day\n"
        "💳 <b>Enterprise</b>: ₹999/month | 100,000 reqs/day\n\n"
        "• All paid plans are valid for <b>30 days</b>.\n"
        "• ⚡ Manual verification by Admin.\n\n"
        "👇 Select a plan to purchase:"
    )
    await callback_query.message.edit_text(text=plans_text, reply_markup=get_plans_keyboard())

@Client.on_callback_query(filters.regex("^select_plan_(starter|basic|pro|business|enterprise)$"))
async def select_plan_callback(client: Client, callback_query: CallbackQuery):
    plan_name = callback_query.data.split("_")[2].capitalize()
    details = PLANS[plan_name]
    
    confirm_text = (
        f"💎 <b>Confirm Subscription Plan Selection:</b>\n\n"
        f"• <b>Plan</b>: {plan_name}\n"
        f"• <b>Price</b>: ₹{details['price']:.2f} INR\n"
        f"• <b>Limits</b>: <code>{details['limit']:,} requests/day</code>\n"
        f"• <b>Validity</b>: <code>{details['validity_days']} Days</code>\n\n"
        "👇 Choose your payment method below:"
    )
    
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🇮🇳 Pay via UPI QR", callback_data=f"pay_upi_{plan_name.lower()}"),
        ],
        [InlineKeyboardButton("🔙 Back to Plans", callback_data="buy_plans_menu")]
    ])
    
    await callback_query.message.edit_text(text=confirm_text, reply_markup=keyboard)

@Client.on_callback_query(filters.regex("^pay_upi_(starter|basic|pro|business|enterprise)$"))
async def pay_upi_callback(client: Client, callback_query: CallbackQuery):
    plan_name = callback_query.data.split("_")[2].capitalize()
    user_id = callback_query.from_user.id
    details = PLANS[plan_name]
    
    await callback_query.answer("Generating UPI QR Code...")
    
    # Create unique reference note
    ref_note = f"VIPX{user_id}{plan_name.lower()}{int(time.time() % 100000)}"
    
    # Create pending transaction entry
    tx = await create_transaction(
        telegram_id=user_id,
        amount=details["price"],
        method="UPI",
        ref_id=f"PENDING_{ref_note}",
        plan_name=plan_name
    )
    
    if not tx:
        await callback_query.message.edit_text(
            "❌ <b>Transaction Error:</b> Could not create transaction record.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="buy_plans_menu")]])
        )
        return
    
    # Generate QR code
    qr_bio = generate_upi_qr_bytes(details["price"], ref_note)
    
    caption = (
        f"🇮🇳 <b>{config.BRAND_NAME} UPI Payment</b>\n\n"
        f"• <b>Plan Selected</b>: {plan_name}\n"
        f"• <b>Amount Due</b>: ₹{details['price']:.2f} INR\n"
        f"• <b>UPI Payee ID</b>: <code>{config.UPI_ID}</code>\n"
        f"• <b>Payee Name</b>: {config.UPI_NAME}\n"
        f"• <b>Reference Note</b>: <code>{ref_note}</code>\n\n"
        "📝 <b>Instructions:</b>\n"
        "1. Scan the QR code using any UPI App.\n"
        "2. Complete the payment of exact amount.\n"
        "3. After payment, send a message to Admin with your payment details.\n"
        "4. Admin will manually approve and generate your key."
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ I've Made Payment", callback_data=f"payment_done_{plan_name.lower()}_{ref_note}")],
        [InlineKeyboardButton("🔙 Back to Plans", callback_data="buy_plans_menu")]
    ])
    
    await callback_query.message.delete()
    await client.send_photo(
        chat_id=user_id,
        photo=qr_bio,
        caption=caption,
        reply_markup=keyboard
    )

@Client.on_callback_query(filters.regex("^payment_done_(starter|basic|pro|business|enterprise)_(.+)$"))
async def payment_done_callback(client: Client, callback_query: CallbackQuery):
    plan_name = callback_query.data.split("_")[2].capitalize()
    ref_note = callback_query.data.split("_")[3]
    user_id = callback_query.from_user.id
    
    await callback_query.answer("Payment status submitted!")
    
    # Get transaction - FIXED: get_transaction_by_ref imported now
    tx = await get_transaction_by_ref(f"PENDING_{ref_note}")
    if not tx:
        await callback_query.message.edit_text(
            "❌ <b>Error:</b> Transaction not found. Please try again."
        )
        return
    
    # Get user info
    user_data = await get_user(user_id)
    username = user_data.get("username", "None") if user_data else "None"
    
    # Notify admin / owner
    admin_msg = (
        f"📢 <b>New Payment Received!</b>\n\n"
        f"• <b>User</b>: @{username} (ID: <code>{user_id}</code>)\n"
        f"• <b>Plan</b>: {plan_name}\n"
        f"• <b>Amount</b>: ₹{tx['amount']:.2f}\n"
        f"• <b>Method</b>: UPI\n"
        f"• <b>Reference</b>: <code>{ref_note}</code>\n\n"
        f"🔑 <b>Action Required:</b>\n"
        f"Send this command to generate key:\n"
        f"<code>/genkey {user_id} {PLANS[plan_name]['limit']} {PLANS[plan_name]['validity_days']} {plan_name}</code>"
    )
    
    try:
        await client.send_message(chat_id=config.OWNER_ID, text=admin_msg)
        
        # Also send to log channel if set
        if config.LOG_CHANNEL_ID:
            await client.send_message(chat_id=config.LOG_CHANNEL_ID, text=admin_msg)
    except Exception as e:
        LOGGER.error(f"Failed to notify admin: {e}")
    
    # Update user's message
    try:
        await callback_query.message.edit_caption(
            caption=callback_query.message.caption + "\n\n✅ <b>Payment submitted!</b>\nAdmin will approve and generate your key shortly."
        )
    except Exception:
        await callback_query.message.edit_text(
            "✅ <b>Payment submitted!</b>\nAdmin will approve and generate your key shortly."
        )
    
    # Send success message to user
    user_msg = (
        "✅ <b>Payment Submitted Successfully!</b>\n\n"
        f"Your payment for <b>{plan_name} Plan</b> has been recorded.\n"
        f"Reference: <code>{ref_note}</code>\n\n"
        "⏳ <b>What happens next?</b>\n"
        "• Admin will verify your payment manually.\n"
        "• Once approved, your API key will be generated.\n"
        "• You'll receive a notification when your key is ready.\n\n"
        "🔔 <b>Expected wait time:</b> Usually within 24 hours."
    )
    await client.send_message(chat_id=user_id, text=user_msg)

@Client.on_message(filters.command("pending") & filters.private)
async def pending_commands(client: Client, message: Message):
    """Admin command to view pending transactions."""
    user_id = message.from_user.id
    
    from database.user_db import is_admin_or_owner
    if not await is_admin_or_owner(user_id):
        await message.reply_text("❌ Access denied.")
        return
    
    pending_txs = await get_pending_transactions()
    
    if not pending_txs:
        await message.reply_text("📭 No pending transactions.")
        return
    
    text = "📥 <b>Pending Transactions:</b>\n\n"
    for tx in pending_txs[:10]:
        text += (
            f"• <b>ID</b>: <code>{tx['id']}</code>\n"
            f"  User: <code>{tx['telegram_id']}</code>\n"
            f"  Plan: {tx['plan_name']} (₹{tx['amount']:.2f})\n"
            f"  Ref: <code>{tx['ref_id']}</code>\n"
            f"  Method: {tx['method']}\n\n"
        )
    
    text += f"Total pending: {len(pending_txs)}"
    await message.reply_text(text)