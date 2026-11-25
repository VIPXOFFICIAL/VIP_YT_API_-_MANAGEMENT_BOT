# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import asyncio
import logging
from bot import VIPXBot
from database.connection import init_db
import config

# Configure logger
LOGGER = logging.getLogger(f"{config.BRAND_NAME}.main")

async def main():
    LOGGER.info(f"Starting {config.BRAND_NAME} Bot...")
    LOGGER.info("Initializing database...")
    
    try:
        await init_db()
        LOGGER.info("Database initialized successfully.")
    except Exception as e:
        LOGGER.critical(f"Failed to initialize database: {e}")
        return

    # Instantiate the bot
    bot = VIPXBot()
    
    LOGGER.info(f"Starting {config.BRAND_NAME} Bot client...")
    await bot.start()
    
    # Block and wait for termination signal
    from pyrogram import idle
    LOGGER.info(f"{config.BRAND_NAME} Bot is now idle and listening for updates.")
    await idle()
    
    # Perform clean shutdown
    LOGGER.info("Shutdown signal received, stopping bot client...")
    await bot.stop()
    LOGGER.info("Clean shutdown complete.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        LOGGER.info("Bot execution terminated by keyboard interrupt.")
    except Exception as e:
        LOGGER.critical(f"Bot crashed: {e}", exc_info=True)