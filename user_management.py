# user_management.py - FREE version (SQLite)

import asyncio
import logging
import sqlite3
from datetime import datetime
from config import ADMIN_IDS, SQLITE_PATH

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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


async def create_user(user_id, username=None, language=None):
    now = datetime.now().isoformat()
    cursor.execute(
        "INSERT OR IGNORE INTO users VALUES (?, ?, 0, ?, ?, ?)",
        (user_id, username, language, now, now)
    )
    conn.commit()
    return await get_user(user_id)


async def update_user(user_id, username=None, language=None):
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


async def increment_download_count(user_id):
    cursor.execute(
        "UPDATE users SET downloads_count = downloads_count + 1 WHERE user_id=?",
        (user_id,)
    )
    conn.commit()


def is_admin(user_id):
    return user_id in ADMIN_IDS


async def get_users_with_usernames():
    cursor.execute(
        "SELECT user_id, username, downloads_count FROM users WHERE username IS NOT NULL"
    )
    rows = cursor.fetchall()
    return [
        {"user_id": r[0], "username": r[1], "downloads_count": r[2]}
        for r in rows
    ]


async def get_usage_stats():
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(downloads_count) FROM users")
    total_downloads = cursor.fetchone()[0] or 0

    return {
        "total_users": total_users,
        "total_downloads": total_downloads,
    }


async def broadcast_message_to_all_users(bot, message_text: str):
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


# FREE version - no subscription checks
async def check_channel_subscription(user_id, bot):
    return True
