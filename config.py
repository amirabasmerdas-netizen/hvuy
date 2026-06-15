import os
from dotenv import load_dotenv

load_dotenv()

# ── تلگرام ────────────────────────────────────────────────────────────────
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
PHONE = os.getenv("PHONE", "")

# ── اطلاعات مالک ──────────────────────────────────────────────────────────
OWNER_TG_ID = int(os.getenv("OWNER_TG_ID", "0"))   # آیدی عددی تلگرام مالک
OWNER_PHONE = os.getenv("OWNER_PHONE", "")          # شماره مالک (با کد کشور)

# ── توکن ربات (برای سیستم چند کاربره — اختیاری) ─────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TOKENS_PER_SESSION = int(os.getenv("TOKENS_PER_SESSION", "100"))
SESSION_HOURS = int(os.getenv("SESSION_HOURS", "24"))

# ── نام و نسخه ────────────────────────────────────────────────────────────
BOT_NAME = os.getenv("BOT_NAME", "AMEL SELF55")
BOT_VERSION = os.getenv("BOT_VERSION", "2.0")

# ── API‌های جانبی ─────────────────────────────────────────────────────────
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")  # از openweathermap.org

# ── پنل وب ────────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "amel-self55-secret-key-change-in-prod")
PANEL_PASSWORD = os.getenv("PANEL_PASSWORD", "admin1234")
PORT = int(os.getenv("PORT", "5000"))

# ── پایگاه داده ───────────────────────────────────────────────────────────
DB_PATH = os.getenv("DB_PATH", "amel.db")
TIMEZONE = "Asia/Tehran"
