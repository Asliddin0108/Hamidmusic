# admin.py - FREE version (Railway-safe)

import asyncio
import logging

from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from config import ADMIN_IDS
from user_management import (
    broadcast_message_to_all_users,
    get_usage_stats,
    get_users_with_usernames,
    is_admin,
)
from common_utils import (
    admin_required,
    handle_errors,
    send_message_with_fallback,
    format_user_list,
)

# Set up logging
logger = logging.getLogger(__name__)


class AdminActions(StatesGroup):
    waiting_for_broadcast_message = State()


@admin_required
async def handle_admin_command(message: Message, state: FSMContext):
    try:
        stats = await get_usage_stats() or {"total_users": 0, "total_downloads": 0}

        admin_menu = (
            "Admin Panel - FREE Version\n\n"
            "Statistics:\n"
            f"Total Users: {stats.get('total_users', 0)}\n"
            f"Total Downloads: {stats.get('total_downloads', 0)}\n\n"
            "Available Commands:\n"
            "/broadcast - Send message to all users\n"
            "/users - List users with usernames\n"
            "/stats - Show detailed statistics\n\n"
            "Note: This is the FREE version\n"
            "For paid features, check other branches:\n"
            "• channel-subscription-feature"
        )

        await message.answer(admin_menu, parse_mode="Markdown")

    except Exception as e:
        logger.critical(f"handle_admin_command FATAL: {e}", exc_info=True)
        await message.answer("❌ Admin panel error. Try again later.")


@admin_required
async def handle_broadcast_command(message: Message, state: FSMContext):
    await message.answer("Send me the message you want to broadcast to all users:")
    await state.set_state(AdminActions.waiting_for_broadcast_message)


@admin_required
async def handle_broadcast_message(message: Message, state: FSMContext):
    broadcast_text = message.text or ""
    await message.answer("📣 Broadcasting message to all users...")

    bot = message.bot

    try:
        successful_sends, failed_sends = await broadcast_message_to_all_users(bot, broadcast_text)

        result_message = (
            "Broadcast Complete\n\n"
            f"Results:\n"
            f"Successful: {successful_sends}\n"
            f"Failed: {failed_sends}\n"
            f"Total: {successful_sends + failed_sends}"
        )

        await message.answer(result_message, parse_mode="Markdown")
        logger.info(f"Broadcast completed: {successful_sends} successful, {failed_sends} failed")

    except Exception as e:
        logger.critical(f"Broadcast FATAL: {e}", exc_info=True)
        await message.answer("❌ Broadcast failed due to internal error.")

    await state.clear()


@admin_required
@handle_errors("❌ Error getting users")
async def handle_users_command(message: Message):
    users = await get_users_with_usernames() or []
    users_text = format_user_list(users)
    await send_message_with_fallback(message.bot, message.chat.id, users_text, parse_mode="Markdown")


@admin_required
@handle_errors("❌ Error getting stats")
async def handle_stats_command(message: Message):
    stats = await get_usage_stats() or {"total_users": 0, "total_downloads": 0}

    stats_message = (
        "Bot Statistics - FREE Version\n\n"
        "Users:\n"
        f"• Total Users: {stats.get('total_users', 0)}\n\n"
        "Downloads:\n"
        f"• Total Downloads: {stats.get('total_downloads', 0)}\n\n"
        "Note: This is the FREE version\n"
        "For advanced stats, check paid branches"
    )

    await message.answer(stats_message, parse_mode="Markdown")


def register_admin_handlers(dp):
    from aiogram.filters import Command

    dp.message.register(handle_admin_command, Command("admin"))
    dp.message.register(handle_broadcast_command, Command("broadcast"))
    dp.message.register(handle_users_command, Command("users"))
    dp.message.register(handle_stats_command, Command("stats"))

    dp.message.register(handle_broadcast_message, AdminActions.waiting_for_broadcast_message)

    logger.info("Admin handlers registered")


__all__ = [
    "AdminActions",
    "handle_admin_command",
    "handle_broadcast_command",
    "handle_broadcast_message",
    "handle_users_command",
    "handle_stats_command",
    "register_admin_handlers",
]
