# config.py

import os
from dotenv import load_dotenv

load_dotenv()

# Base project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Temporary directory for downloaded videos
TEMP_DIRECTORY = os.path.join(BASE_DIR, "temp_videos")

# Telegram bot token
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Server configuration
PORT = int(os.getenv("PORT", "8000"))   # Default port 8000 if not specified
HOST = os.getenv("HOST", "0.0.0.0")     # Default host 0.0.0.0 if not specified

# Webhook configuration
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# SQLite configuration (MongoDB o‘rniga)
SQLITE_PATH = os.getenv("SQLITE_PATH", "bot_data.db")

# User management configuration
ADMIN_IDS = list(map(int, filter(None, os.getenv("ADMIN_IDS", "").split(","))))

# Dictionary for identifying platform based on URL - Top platforms
PLATFORM_IDENTIFIERS = {
    "youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "instagram.com": "Instagram",
    "tiktok.com": "TikTok",
    "facebook.com": "Facebook",
    "fb.com": "Facebook",
    "twitter.com": "Twitter",
    "x.com": "Twitter",
    "pinterest.com": "Pinterest",
    "pin.it": "Pinterest",
    "reddit.com": "Reddit",
    "vimeo.com": "Vimeo",
}
