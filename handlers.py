# handlers.py - FREE version (Railway-safe)

from aiogram.filters.command import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from config import PLATFORM_IDENTIFIERS
from handlers.social_media.video_processor import detect_platform_and_process
from user_management import (
    check_channel_subscription,
    increment_download_count,
)
from common_utils import ensure_user_exists, handle_errors


class DownloadVideo(StatesGroup):
    waiting_for_link = State()


async def send_welcome(message: Message, state: FSMContext):
    try:
        # Ensure user exists in database
        user = await ensure_user_exists(message)

        if not user:
            await message.answer("⚠️ Internal error. Try again later.")
            return

        welcome_text = (
            "👋 Hi!\n\n"
            "I help you download videos and photos from Instagram, TikTok, YouTube and Pinterest —\n"
            "without watermarks and in the best quality!\n\n"
            "📎 Just send a link — and get video in a couple of seconds!\n\n"
            "🤖 Also check @ofaibot — AI GPT bot assistant!"
        )

        await message.answer(welcome_text, parse_mode="Markdown")

    except Exception as e:
        await message.answer("❌ Startup error. Try again.")
        raise e


@handle_errors("❌ Error\nTry another link")
async def process_video_link(message: Message, state: FSMContext):
    # Ensure user exists in database
    user = await ensure_user_exists(message)

    if not user:
        await message.answer("⚠️ Internal error. Try again later.")
        return

    user_id = user.get("user_id")
    url = message.text.strip()

    # Check channel subscription (always True in FREE version)
    try:
        if not await check_channel_subscription(user_id, message.bot):
            return
    except Exception as e:
        await message.answer("❌ Subscription check error.")
        raise e

    # Send processing message
    progress_msg = await message.answer("Loading...")

    # Detect platform and process video
    try:
        platform_detected = await detect_platform_and_process(
            message, message.bot, url, progress_msg
        )
    except Exception as e:
        await progress_msg.edit_text("❌ Processing error. Try another link.")
        raise e

    if not platform_detected:
        supported_platforms = ", ".join(set(PLATFORM_IDENTIFIERS.values()))
        await progress_msg.edit_text(
            f"❌ Platform not supported\n\n{supported_platforms}",
            parse_mode="Markdown"
        )
        return

    # Increment download counter
    try:
        await increment_download_count(user_id)
    except Exception:
        # Download bo‘lsa ham counter muhim emas → bot yiqilmasin
        pass


def register_handlers(dp):
    from aiogram import F

    # Commands
    dp.message.register(send_welcome, Command("start"))

    # Video link processing (any message that contains URLs)
    dp.message.register(process_video_link, F.text.regexp(r"https?://"))

    # Fallback for other messages
    dp.message.register(send_welcome)

    print("Main handlers registered")


__all__ = [
    "DownloadVideo",
    "send_welcome",
    "process_video_link",
    "register_handlers",
]
