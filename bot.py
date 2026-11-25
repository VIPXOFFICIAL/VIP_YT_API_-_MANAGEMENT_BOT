# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import logging
import asyncio
import json
from pathlib import Path
from pyrogram import Client
from pyrogram.enums import ParseMode
import config
from database.key_db import get_key_owner

LOGGER = logging.getLogger(f"{config.BRAND_NAME}.bot")

KEYS_FILE = Path("keys.json")

class VIPXBot(Client):
    def __init__(self):
        LOGGER.info(f"Initializing {config.BRAND_NAME} Bot...")
        super().__init__(
            name="VIPXBot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=config.BOT_TOKEN,
            in_memory=False,
            parse_mode=ParseMode.HTML,
            plugins=dict(root="plugins")
        )

    async def start(self):
        await super().start()
        self.me = await self.get_me()
        self.id = self.me.id
        self.name = self.me.first_name
        self.username = self.me.username
        self.mention = self.me.mention
        LOGGER.info(f"{config.BRAND_NAME} Bot Started as @{self.username}")

        # Send startup notification to Owner
        try:
            await self.send_message(
                chat_id=config.OWNER_ID,
                text=f"🤖 <b>{config.BRAND_NAME} Bot is Online!</b>\n\n• <b>Bot ID</b>: <code>{self.id}</code>\n• <b>Bot Username</b>: @{self.username}"
            )
        except Exception as e:
            LOGGER.warning(f"Could not send startup message to owner: {e}")

        # Log channel notification
        if config.LOG_CHANNEL_ID:
            try:
                await self.send_message(
                    chat_id=config.LOG_CHANNEL_ID,
                    text=f"📢 <b>{config.BRAND_NAME} Bot is Online!</b>\n\n• <b>Bot ID</b>: <code>{self.id}</code>\n• <b>Bot Username</b>: @{self.username}"
                )
            except Exception as e:
                LOGGER.warning(f"Could not send startup message to log channel: {e}")

        # Start background tasks
        self.expiry_task = asyncio.create_task(self.expiry_notifier_loop())

    async def stop(self):
        LOGGER.info(f"Stopping {config.BRAND_NAME} Bot...")
        if hasattr(self, "expiry_task"):
            self.expiry_task.cancel()
            try:
                await self.expiry_task
            except asyncio.CancelledError:
                pass
        await super().stop()
        LOGGER.info(f"{config.BRAND_NAME} Bot stopped.")

    async def expiry_notifier_loop(self):
        """Loop that checks for expiring keys once every 24 hours."""
        LOGGER.info("Starting key expiry notifier background loop...")
        await asyncio.sleep(60)
        
        while True:
            try:
                LOGGER.info("Running daily key expiry check...")
                await self.check_and_notify_expiring_keys()
            except asyncio.CancelledError:
                break
            except Exception as e:
                LOGGER.error(f"Error in expiry notifier loop: {e}")
            await asyncio.sleep(86400)

    async def check_and_notify_expiring_keys(self):
        """Check keys.json and notify users whose keys expire in 3 days."""
        if not KEYS_FILE.exists():
            return
            
        with open(KEYS_FILE, 'r') as f:
            data = json.load(f)
            
        keys_list = data.get("keys", [])
        
        from datetime import datetime, timedelta
        now = datetime.now()
        
        for k in keys_list:
            key_str = k.get("api_key")
            expires_at = k.get("expires_at")
            user_id = k.get("user_id")
            
            if not expires_at or not user_id:
                continue
                
            try:
                exp_date = datetime.fromisoformat(expires_at)
                days_left = (exp_date - now).days
                
                if days_left == 3:
                    # Check if user has paid tier (don't spam free users)
                    tier = k.get("tier", "Free")
                    if tier != "Free":
                        notify_msg = (
                            "⚠️ <b>API Key Expiry Warning!</b>\n\n"
                            "Your API key is expiring in <b>3 days</b>!\n"
                            f"🔑 <code>{key_str}</code>\n\n"
                            "Please renew your subscription to continue uninterrupted service."
                        )
                        try:
                            await self.send_message(chat_id=int(user_id), text=notify_msg)
                            LOGGER.info(f"Sent expiry warning to User {user_id}")
                        except Exception as e:
                            LOGGER.warning(f"Failed to send expiry warning: {e}")
            except Exception as e:
                LOGGER.error(f"Error checking expiry for key {key_str}: {e}")