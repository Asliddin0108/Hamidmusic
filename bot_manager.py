# bot_manager.py - Centralized bot management utilities (Railway-safe)

import logging
import sys
import traceback
from typing import Optional

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from config import BOT_TOKEN, ADMIN_IDS

logger = logging.getLogger(__name__)

# 🔥 Force log ANY fatal exception
def log_bot_manager_crash(exc_type, exc_value, exc_tb):
    logger.critical("BOT_MANAGER FATAL ERROR", exc_info=(exc_type, exc_value, exc_tb))

sys.excepthook = log_bot_manager_crash


class BotManager:
    _instance: Optional["BotManager"] = None
    _bot: Optional[Bot] = None

    def __new__(cls) -> "BotManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_bot(cls) -> Bot:
        if not BOT_TOKEN:
            raise RuntimeError("BOT_TOKEN is not set! Check Railway ENV variables.")

        # Agar bot yo‘q yoki session yopilgan bo‘lsa → qayta yaratamiz
        if cls._bot is None or cls._bot.session.closed:
            logger.info("Creating new Bot instance")
            cls._bot = Bot(token=BOT_TOKEN)

        return cls._bot

    @classmethod
    async def close_bot(cls) -> None:
        if cls._bot:
            try:
                await cls._bot.session.close()
                logger.info("Bot session closed")
            except Exception as e:
                logger.warning(f"Error closing bot session: {e}")
            finally:
                cls._bot = None

    @classmethod
    async def send_to_admins(cls, message: str, exclude_admin_id: int = None) -> None:
        try:
            bot = cls.get_bot()
        except Exception as e:
            logger.critical(f"Cannot get bot instance: {e}", exc_info=True)
            return

        for admin_id in ADMIN_IDS:
            if exclude_admin_id and admin_id == exclude_admin_id:
                continue

            try:
                await bot.send_message(admin_id, message)
                logger.info(f"Message sent to admin {admin_id}")
            except TelegramAPIError as e:
                logger.warning(f"Telegram error sending to admin {admin_id}: {e}")
            except Exception as e:
                logger.critical(f"FATAL sending to admin {admin_id}: {e}", exc_info=True)

    @classmethod
    async def send_admin_notification(cls, message: str, admin_id: int) -> bool:
        if admin_id not in ADMIN_IDS:
            logger.warning(f"Attempted to send admin notification to non-admin: {admin_id}")
            return False

        try:
            bot = cls.get_bot()
        except Exception as e:
            logger.critical(f"Cannot get bot instance: {e}", exc_info=True)
            return False

        try:
            await bot.send_message(admin_id, message)
            logger.info(f"Admin notification sent to {admin_id}")
            return True
        except TelegramAPIError as e:
            logger.warning(f"Telegram error sending to admin {admin_id}: {e}")
            return False
        except Exception as e:
            logger.critical(f"FATAL sending to admin {admin_id}: {e}", exc_info=True)
            return False
