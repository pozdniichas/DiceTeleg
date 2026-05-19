import os
from dotenv import load_dotenv

load_dotenv(override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DB_PATH = os.getenv("DB_PATH", "database.sqlite")
LOG_PATH = os.getenv("LOG_PATH", "bot.log")
RATE_LIMIT_SECONDS = int(os.getenv("RATE_LIMIT_SECONDS", "5"))
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")

# Admin user IDs (comma-separated in .env)
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()]

# Bet limits
MIN_BET_TON = float(os.getenv("MIN_BET_TON", "0.1"))
MAX_BET_TON = float(os.getenv("MAX_BET_TON", "100.0"))
MIN_BET_STARS = int(os.getenv("MIN_BET_STARS", "1"))
MAX_BET_STARS = int(os.getenv("MAX_BET_STARS", "10000"))

# Welcome bonus
WELCOME_BONUS_TON = float(os.getenv("WELCOME_BONUS_TON", "5.0"))
WELCOME_BONUS_STARS = int(os.getenv("WELCOME_BONUS_STARS", "100"))

# Game Multipliers based on dice faces
MULTIPLIERS = {
    1: 0.0,
    2: 0.3,
    3: 0.6,
    4: 1.3,
    5: 1.6,
    6: 2.0
}

STREAK_TARGET = 6
STREAK_REQUIRED = 3
STREAK_MULTIPLIER = 7.0
