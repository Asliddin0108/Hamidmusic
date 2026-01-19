import asyncio
import logging
import os
import uuid
import shutil
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import yt_dlp
from aiogram.types import FSInputFile

from config import TEMP_DIRECTORY, PLATFORM_IDENTIFIERS
from common_utils import safe_edit_message   # ⬅️ utils. olib tashladik

# Set up logging
logger = logging.getLogger(__name__)

# 🔥 Force log ANY fatal crash
def log_video_crash(exc_type, exc_value, exc_tb):
    logger.critical("VIDEO PROCESSOR FATAL ERROR", exc_info=(exc_type, exc_value, exc_tb))

sys.excepthook = log_video_crash


# Check for ffmpeg (system or imageio-ffmpeg)
FFMPEG_PATH = None
FFMPEG_AVAILABLE = False

try:
    import imageio_ffmpeg
    FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()
    FFMPEG_AVAILABLE = True
    logger.info(f"Using imageio-ffmpeg: {FFMPEG_PATH}")
except ImportError:
    logger.warning("imageio-ffmpeg not installed")
except Exception as e:
    logger.warning(f"Error loading imageio-ffmpeg: {e}")

if not FFMPEG_AVAILABLE:
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        FFMPEG_PATH = system_ffmpeg
        FFMPEG_AVAILABLE = True
        logger.info(f"Using system ffmpeg: {FFMPEG_PATH}")
    else:
        logger.critical("ffmpeg NOT found! yt-dlp may fail.")


# Telegram limits
TELEGRAM_VIDEO_SIZE_LIMIT_MB = 50

# Thread pool (Railway free plan uchun 3 yetarli)
download_executor = ThreadPoolExecutor(max_workers=3)


def get_file_size_mb(file_path: str) -> float:
    try:
        return os.path.getsize(file_path) / (1024 * 1024)
    except Exception:
        return 0.0


def get_ytdlp_options(output_path: str) -> dict:
    options = {
        "outtmpl": output_path,
        "nocheckcertificate": True,
        "geo_bypass": True,
        "retries": 2,
        "fragment_retries": 2,
        "force_ipv4": True,
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "web"],
                "player_skip": ["webpage", "configs"],
            }
        },
    }

    if FFMPEG_AVAILABLE:
        options["format"] = "bestvideo+bestaudio/best"
        options["merge_output_format"] = "mp4"
        options["ffmpeg_location"] = FFMPEG_PATH
    else:
        options["format"] = "best[vcodec!=none][acodec!=none]/worst[vcodec!=none][acodec!=none]"

    return options


async def download_video(url: str, platform_name: str, user_id: int) -> Optional[str]:
    os.makedirs(TEMP_DIRECTORY, exist_ok=True)

    request_id = str(uuid.uuid4())[:8]
    filename = f"{platform_name.lower()}_{user_id}_{request_id}.%(ext)s"
    output_path = os.path.join(TEMP_DIRECTORY, filename)

    try:
        logger.info(f"Downloading from {platform_name}: {url}")
        options = get_ytdlp_options(output_path)

        def run_download():
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])

                base_path = output_path.replace(".%(ext)s", "")
                for ext in [".mp4", ".webm", ".mkv", ".avi", ".mov"]:
                    p = base_path + ext
                    if os.path.exists(p):
                        return p
                return None

        loop = asyncio.get_running_loop()
        downloaded_path = await loop.run_in_executor(download_executor, run_download)

        if downloaded_path and os.path.exists(downloaded_path):
            size_mb = get_file_size_mb(downloaded_path)
            logger.info(f"Downloaded {platform_name} video: {size_mb:.2f}MB")
            return downloaded_path

        logger.error(f"yt-dlp returned no file for {platform_name}")
        return None

    except Exception as e:
        logger.critical(f"DOWNLOAD FATAL ERROR: {e}", exc_info=True)
        return None


async def process_social_media_video(message, bot, url, platform_name, progress_msg=None):
    temp_video_path = None

    try:
        if progress_msg:
            await safe_edit_message(progress_msg, "Downloading...")

        temp_video_path = await download_video(url, platform_name, message.from_user.id)
        if not temp_video_path:
            raise Exception("Download returned None")

        file_size_mb = get_file_size_mb(temp_video_path)
        logger.info(f"{platform_name} video size: {file_size_mb:.2f}MB")

        if progress_msg:
            await safe_edit_message(progress_msg, "Checking...")

        if file_size_mb > TELEGRAM_VIDEO_SIZE_LIMIT_MB:
            msg = (
                f"⚠️ Video is too large for Telegram\n\n"
                f"📊 Size: {file_size_mb:.1f} MB\n"
                f"📉 Limit: {TELEGRAM_VIDEO_SIZE_LIMIT_MB} MB\n\n"
                f"💡 Try a shorter video or lower quality link"
            )
            if progress_msg:
                await safe_edit_message(progress_msg, msg)
            else:
                await bot.send_message(message.chat.id, msg)
            return

        if progress_msg:
            await safe_edit_message(progress_msg, "Sending video...")

        await send_video_with_fallback(bot, message, temp_video_path, platform_name)

        if progress_msg:
            await safe_edit_message(progress_msg, f"✅ Sent! ({file_size_mb:.1f} MB)")

        logger.info(f"{platform_name} video processed successfully")

    except Exception as e:
        logger.critical(f"PROCESS VIDEO FATAL: {e}", exc_info=True)

        error_message = (
            f"❌ Failed to download video from {platform_name}\n\n"
            f"Possible reasons:\n"
            f"• Video is private or deleted\n"
            f"• Platform blocking access\n"
            f"• Invalid link format\n\n"
            f"💡 Try another link or check if video is public"
        )

        if progress_msg:
            await safe_edit_message(progress_msg, error_message)
        else:
            await bot.send_message(message.chat.id, error_message)

    finally:
        if temp_video_path and os.path.exists(temp_video_path):
            try:
                os.unlink(temp_video_path)
                logger.debug(f"Cleaned up: {temp_video_path}")
            except Exception as e:
                logger.warning(f"Cleanup failed: {e}")


async def send_video_with_fallback(bot, message, video_path: str, platform_name: str):
    video_sent = False
    document_sent = False
    errors = []

    try:
        video_file = FSInputFile(video_path)
        video_message = await bot.send_video(
            chat_id=message.chat.id,
            video=video_file,
            supports_streaming=True
        )
        video_sent = True
        logger.info("Video sent successfully")
    except Exception as e:
        errors.append(f"Video: {e}")
        logger.warning(f"Failed to send as video: {e}")

    try:
        file_name = f"{platform_name.lower()}_video.mp4"
        doc_file = FSInputFile(video_path, filename=file_name)
        reply_to_message_id = video_message.message_id if video_sent else None

        await bot.send_document(
            chat_id=message.chat.id,
            document=doc_file,
            reply_to_message_id=reply_to_message_id,
            disable_content_type_detection=True
        )
        document_sent = True
        logger.info("Video sent as document")
    except Exception as e:
        errors.append(f"Document: {e}")
        logger.warning(f"Failed to send as document: {e}")

    if not video_sent and not document_sent:
        raise Exception("Failed to send video: " + "; ".join(errors))


async def detect_platform_and_process(message, bot, url, progress_msg=None):
    for domain, platform_name in PLATFORM_IDENTIFIERS.items():
        if domain in url:
            await process_social_media_video(message, bot, url, platform_name, progress_msg)
            return True
    return False
