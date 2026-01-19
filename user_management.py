# user_management.py - FREE version (SQLite, Railway-safe)

import asyncio
import logging
import sqlite3
import sys
import traceback
from datetime import datetime

from config import ADMIN_IDS, SQLITE_PATH

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 🔥 Force log ANY SQLite crash
def log_sqlite_crash(exc_type, exc_value, exc_tb):
    logger.critical("SQLITE FATAL ERROR", exc_info=(exc_type, exc_value, exc_tb))

sys.excepthook = log_sqlite_crash


# SQLite connection
conn = sqlite3.connect(SQLITE_PATH, check_same_thread=False)
cursor = conn.cursor()

# Create users table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    downloads_count INTEGER DEFAULT 0,
    language TEXT,
    created_at TEXT,
    last_activity TEXT
)
""")
conn.commit()


async def get_user(user_id):
    try:
        cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "user_id": row[0],
            "username": row[1],
            "downloads_count": row[2],
            "language": row[3],
            "created_at": row[4],
            "last_activity": row[5],
        }
    except Exception as e:
        logger.error(f"get_user error: {e}", exc_info=True)
        return None


async def create_user(user_id, username=None, language=None):
    try:
        now = datetime.now().isoformat()
        cursor.execute(
            "INSERT OR IGNORE INTO users VALUES (?, ?, 0, ?, ?, ?)",
            (user_id, username, language, now, now)
        )
        conn.commit()
        return await get_user(user_id)
    except Exception as e:
        logger.error(f"create_user error: {e}", exc_info=True)
        return None


async def update_user(user_id, username=None, language=None):
    try:
        now = datetime.now().isoformat()

        if username:
            cursor.execute(
                "UPDATE users SET username=? WHERE user_id=?",
                (username, user_id)
            )

        if language:
            cursor.execute(
                "UPDATE users SET language=? WHERE user_id=?",
                (language, user_id)
            )

        cursor.execute(
            "UPDATE users SET last_activity=? WHERE user_id=?",
            (now, user_id)
        )

        conn.commit()
    except Exception as e:
        logger.error(f"update_user error: {e}", exc_info=True)


async def increment_download_count(user_id):
    try:
        cursor.execute(
            "UPDATE users SET downloads_count = downloads_count + 1 WHERE user_id=?",
            (user_id,)
        )
        conn.commit()
    except Exception as e:
        logger.error(f"increment_download_count error: {e}", exc_info=True)


def is_admin(user_id):
    return user_id in ADMIN_IDS


async def get_users_with_usernames():
    try:
        cursor.execute(
            "SELECT user_id, username, downloads_count FROM users WHERE username IS NOT NULL"
        )
        rows = cursor.fetchall()
        return [
            {"user_id": r[0], "username": r[1], "downloads_count": r[2]}
            for r in rows
        ]
    except Exception as e:
        logger.error(f"get_users_with_usernames error: {e}", exc_info=True)
        return []


async def get_usage_stats():
    try:
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]

        cursor.execute("SELECT SUM(downloads_count) FROM users")
        total_downloads = cursor.fetchone()[0] or 0

        return {
            "total_users": total_users,
            "total_downloads": total_downloads,
        }
    except Exception as e:
        logger.error(f"get_usage_stats error: {e}", exc_info=True)
        return {"total_users": 0, "total_downloads": 0}


async def broadcast_message_to_all_users(bot, message_text: str):
    try:
        cursor.execute("SELECT user_id FROM users")
        users = cursor.fetchall()

        successful_sends = 0
        failed_sends = 0

        for (user_id,) in users:
            try:
                await bot.send_message(user_id, message_text)
                successful_sends += 1
                await asyncio.sleep(0.05)  # 20 msg/sec
            except Exception as e:
                failed_sends += 1
                logger.warning(f"Failed to send message to {user_id}: {e}")

        return successful_sends, failed_sends

    except Exception as e:
        logger.critical(f"broadcast_message_to_all_users FATAL: {e}", exc_info=True)
        return 0, 0


# FREE version - no subscription checks
async def check_channel_subscription(user_id, bot):
    return True
