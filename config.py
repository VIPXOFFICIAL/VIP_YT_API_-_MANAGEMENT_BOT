# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import os
from dotenv import load_dotenv

load_dotenv()

# ============ BRANDING ============
BRAND_NAME = os.getenv("BRAND_NAME", "VIP_X_OFFICIAL")
BRAND_PREFIX = "vipx"

# ============ TELEGRAM BOT ============
# 🔥 IMPORTANT: Set these in .env file (never hardcode real values)
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

# ============ DATABASE ============
DB_PATH = os.getenv("DB_PATH", "bot.db")

# ============ SERVER ============
PORT = int(os.getenv("PORT", "7773"))

# ============ ADMIN ============
ADMIN_KEYS = [k.strip() for k in os.getenv("ADMIN_KEYS", "vipx_admin_change_me").split(",") if k.strip()]

# ============ PLANS ============
PLANS = {
    "Free": {"limit": 1000, "validity_days": 28, "price": 0},
    "Starter": {"limit": 1000, "validity_days": 30, "price": 39},
    "Basic": {"limit": 5000, "validity_days": 30, "price": 99},
    "Pro": {"limit": 15000, "validity_days": 30, "price": 249},
    "Business": {"limit": 40000, "validity_days": 30, "price": 499},
    "Enterprise": {"limit": 100000, "validity_days": 30, "price": 999},
}

# ============ UPI PAYMENT ============
UPI_ID = os.getenv("UPI_ID", "your@upi")
UPI_NAME = os.getenv("UPI_NAME", "Your Name")

# ============ LOG CHANNEL ============
_log = os.getenv("LOG_CHANNEL_ID", "")
LOG_CHANNEL_ID = int(_log) if _log and _log.lstrip("-").isdigit() else None

# ============ SUPPORT LINKS ============
SUPPORT_GROUP_LINK = os.getenv("SUPPORT_GROUP_LINK", "https://t.me/VIP_X_MUSIC")
UPDATES_CHANNEL_LINK = os.getenv("UPDATES_CHANNEL_LINK", "https://t.me/VIP_X_OFFICIAL_BIO")

# ============ TIMEZONE ============
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
