# common_utils.py - Common utilities and decorators (Railway-safe)

import logging
import sys
import traceback
from functools import wraps
from typing import Callable

from aiogram.types import Message
from aiogram import Bot

from user_management import is_admin, get_user, create_user, update_user

logger = logging.getLogger(__name__)

# 🔥 Force log ANY fatal exception
def log_common_utils_crash(exc_type, exc_value, exc_tb):
    logger.critical("COMMON_UTILS FATAL ERROR", exc_info=(exc_type, exc_value, exc_tb))

sys.excepthook = log_common_utils_crash


def admin_required(func: Callable) -> Callable:
    @wraps(func)
    async def wrapper(message: Message, *args, **kwargs):
        try:
            if not message or not message.from_user:
                logger.warning("admin_required: message.from_user is None")
                return

            if not is_admin(message.from_user.id):
                await message.answer("⛔ No access")
                return

            return await func(message, *args, **kwargs)

        except Exception as e:
            logger.critical(f"admin_required FATAL: {e}", exc_info=True)
            await message.answer("❌ Internal admin error")

    return wrapper


def handle_errors(error_message: str = "Error\nTry again"):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(message: Message, *args, **kwargs):
            try:
                return await func(message, *args, **kwargs)
            except Exception as e:
                logger.critical(f"Error in {func.__name__}: {e}", exc_info=True)
                try:
                    await message.answer(error_message, parse_mode="Markdown")
                except Exception:
                    pass
        return wrapper
    return decorator


async def safe_edit_message(progress_msg, new_text: str):
    if not progress_msg:
        return

    try:
        if hasattr(progress_msg, "text") and progress_msg.text == new_text:
            return
        await progress_msg.edit_text(new_text)
    except Exception as e:
        logger.debug(f"Message edit failed: {e}")


def get_user_info_from_message(message: Message) -> dict:
    try:
        if not message or not message.from_user:
            return {}

        return {
            "user_id": message.from_user.id,
            "username": message.from_user.username,
            "language_code": message.from_user.language_code,
        }
    except Exception as e:
        logger.error(f"get_user_info_from_message error: {e}", exc_info=True)
        return {}


async def ensure_user_exists(message: Message) -> dict | None:
    try:
        user_info = get_user_info_from_message(message)
        user_id = user_info.get("user_id")
        username = user_info.get("username")
        language_code = user_info.get("language_code")

        if not user_id:
            logger.warning("ensure_user_exists: user_id is None")
            return None

        user = await get_user(user_id)

        if not user:
            user = await create_user(user_id, username, language_code)
            logger.info(f"Created new user: {user_id}")
        else:
            await update_user(user_id, username, language_code)
            logger.debug(f"Updated existing user: {user_id}")

        return user

    except Exception as e:
        logger.critical(f"ensure_user_exists FATAL: {e}", exc_info=True)
        return None


async def send_message_with_fallback(
    bot: Bot,
    chat_id: int,
    text: str,
    parse_mode: str = None,
    **kwargs,
):
    try:
        if not bot:
            raise RuntimeError("Bot instance is None")

        if not text:
            text = " "

        if len(text) > 4000:
            chunks = [text[i : i + 4000] for i in range(0, len(text), 4000)]
            last_msg = None

            for chunk in chunks:
                last_msg = await bot.send_message(chat_id, chunk, parse_mode=parse_mode, **kwargs)

            return last_msg

        return await bot.send_message(chat_id, text, parse_mode=parse_mode, **kwargs)

    except Exception as e:
        logger.error(f"Failed to send message to {chat_id}: {e}", exc_info=True)

        # Fallback without parse_mode (avoid recursion crash)
        if parse_mode:
            try:
                return await bot.send_message(chat_id, text, **kwargs)
            except Exception as e2:
                logger.critical(f"Fallback send failed: {e2}", exc_info=True)

        return None


async def reply_with_fallback(
    message: Message,
    text: str,
    parse_mode: str = None,
    **kwargs,
):
    try:
        return await send_message_with_fallback(
            message.bot,
            message.chat.id,
            text,
            parse_mode,
            reply_to_message_id=message.message_id,
            **kwargs,
        )
    except Exception as e:
        logger.critical(f"reply_with_fallback FATAL: {e}", exc_info=True)
        return None


def format_user_list(users: list, max_length: int = 4000) -> str:
    try:
        if not users:
            return "No users found."

        lines = ["Users with usernames:\n"]
        for user in users:
            username = user.get("username", "N/A")
            downloads = user.get("downloads_count", 0)
            line = f"@{username} (ID: {user.get('user_id')}) - {downloads} downloads\n"
            lines.append(line)

        result = "".join(lines)

        if len(result) > max_length:
            result = result[:max_length] + "...\n\nList truncated due to length"

        return result

    except Exception as e:
        logger.critical(f"format_user_list FATAL: {e}", exc_info=True)
        return "Error formatting user list."
