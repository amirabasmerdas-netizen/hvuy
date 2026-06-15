import asyncio
import threading
import logging
import os
from datetime import datetime
from functools import wraps

import pytz
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError, PhoneCodeExpiredError, PhoneCodeInvalidError

import database as db
from config import SECRET_KEY, PORT, TIMEZONE, PANEL_PASSWORD, API_ID, API_HASH

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = SECRET_KEY

tz = pytz.timezone(TIMEZONE)

# ── شناسه ثابت برای پنل تک‌کاربره ─────────────────────────────────────────
OWNER_ID = 1

# ── وضعیت اتصال ─────────────────────────────────────────────────────────────
_bot_loop: asyncio.AbstractEventLoop = None
_bot_thread: threading.Thread = None
_pending: dict = {}   # موقت: اطلاعات ورود در حال انجام

# ── راه‌اندازی پایگاه داده ──────────────────────────────────────────────────
db.init_db()


def now_display() -> str:
    return datetime.now(tz).strftime("%H:%M:%S - %Y/%m/%d")


def _ensure_loop() -> asyncio.AbstractEventLoop:
    global _bot_loop, _bot_thread
    if _bot_loop and _bot_loop.is_running():
        return _bot_loop
    _bot_loop = asyncio.new_event_loop()
    _bot_thread = threading.Thread(target=_bot_loop.run_forever, daemon=True, name="bot-loop")
    _bot_thread.start()
    return _bot_loop


def _start_bot_for_owner():
    from bot import bot_manager
    loop = _ensure_loop()
    result = bot_manager.start(OWNER_ID, loop, check_tokens=False)
    logger.info(f"BotManager.start → {result}")


def _is_connected() -> bool:
    try:
        from bot import bot_manager
        return bot_manager.is_running(OWNER_ID)
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────────────────────────────────────
def require_login(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password", "") == PANEL_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("panel"))
        return render_template("panel.html", page="login", error="رمز عبور اشتباه است.")
    return render_template("panel.html", page="login", error=None)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ─────────────────────────────────────────────────────────────────────────────
# Keep-Alive
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/keepalive")
@app.route("/ping")
def keepalive():
    return jsonify({"status": "alive", "time": now_display(), "bot": "AMEL SELF55"})


@app.route("/healthz")
def health():
    return jsonify({"ok": True})


# ─────────────────────────────────────────────────────────────────────────────
# پنل اصلی
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
@require_login
def panel():
    settings = db.get_all_settings(OWNER_ID)
    friends = db.get_friends(OWNER_ID)
    enemies = db.get_enemies(OWNER_ID)
    deleted = db.get_deleted_messages(OWNER_ID, 20)
    slots = db.get_all_slots(OWNER_ID)
    connected = _is_connected()
    return render_template(
        "panel.html",
        page="panel",
        settings=settings,
        friends=friends,
        enemies=enemies,
        deleted_messages=deleted,
        slots=slots,
        connected=connected,
        now=now_display(),
    )


# ─────────────────────────────────────────────────────────────────────────────
# API تنظیمات
# ─────────────────────────────────────────────────────────────────────────────
ALLOWED_KEYS = {
    "self_bot_active", "secretary_active", "anti_delete_active",
    "private_lock_active", "anti_link_active", "auto_seen_active",
    "auto_reaction_active", "enemy_reply_active", "auto_save_media",
    "clock_name_active", "clock_bio_active",
    "secretary_message", "auto_reaction_emoji", "spam_delay", "selected_font",
}


@app.route("/api/setting", methods=["POST"])
@require_login
def api_setting():
    data = request.get_json()
    key = data.get("key")
    value = data.get("value")
    if key not in ALLOWED_KEYS:
        return jsonify({"ok": False, "error": "کلید نامعتبر"}), 400
    db.set_setting(OWNER_ID, key, str(value))
    return jsonify({"ok": True})


@app.route("/api/status")
@require_login
def api_status():
    return jsonify({
        "ok": True,
        "connected": _is_connected(),
        "settings": db.get_all_settings(OWNER_ID),
        "now": now_display(),
    })


# ─────────────────────────────────────────────────────────────────────────────
# ورود تلگرام — مرحله ۱: ارسال کد
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/tg/send_code", methods=["POST"])
@require_login
def tg_send_code():
    global _pending
    data = request.get_json()
    phone = data.get("phone", "").strip()
    api_id = int(data.get("api_id") or API_ID or 0)
    api_hash = (data.get("api_hash") or API_HASH or "").strip()

    if not phone or not api_id or not api_hash:
        return jsonify({"ok": False, "error": "اطلاعات ناقص است (شماره / API ID / API Hash)."})

    async def _send():
        client = TelegramClient(StringSession(), api_id, api_hash)
        await client.connect()
        result = await client.send_code_request(phone)
        return client, result.phone_code_hash

    try:
        loop = asyncio.new_event_loop()
        client, phone_code_hash = loop.run_until_complete(_send())
        loop.close()
        _pending = {
            "phone": phone,
            "phone_code_hash": phone_code_hash,
            "api_id": api_id,
            "api_hash": api_hash,
            "client": client,
        }
        return jsonify({"ok": True, "message": "📱 کد تأیید به تلگرام شما ارسال شد."})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


# ─────────────────────────────────────────────────────────────────────────────
# ورود تلگرام — مرحله ۲: تأیید کد (و رمز ۲FA)
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/tg/verify_code", methods=["POST"])
@require_login
def tg_verify_code():
    global _pending
    data = request.get_json()
    code = data.get("code", "").strip()
    password = data.get("password", "").strip()

    if not _pending:
        return jsonify({"ok": False, "error": "ابتدا شماره تلفن را وارد کنید."})

    phone = _pending["phone"]
    phone_code_hash = _pending["phone_code_hash"]
    client: TelegramClient = _pending["client"]

    async def _verify():
        if not client.is_connected():
            await client.connect()
        try:
            await client.sign_in(phone, code, phone_code_hash=phone_code_hash)
        except SessionPasswordNeededError:
            if not password:
                return None, "2fa_required"
            await client.sign_in(password=password)
        session_str = client.session.save()
        await client.disconnect()
        return session_str, "ok"

    try:
        loop = asyncio.new_event_loop()
        session_str, status = loop.run_until_complete(_verify())
        loop.close()

        if status == "2fa_required":
            return jsonify({
                "ok": False,
                "error": "2fa_required",
                "message": "🔐 رمز دو مرحله‌ای حساب وارد کنید."
            })

        # ذخیره StringSession در دیتابیس و راه‌اندازی بات
        db.set_setting(OWNER_ID, "session_data", session_str)
        db.set_setting(OWNER_ID, "self_bot_active", "1")
        _pending = {}
        _start_bot_for_owner()
        return jsonify({"ok": True, "message": "✅ اتصال موفق! سلف‌بات در حال اجرا است."})

    except (PhoneCodeInvalidError, PhoneCodeExpiredError):
        return jsonify({"ok": False, "error": "کد اشتباه یا منقضی شده است."})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


# ─────────────────────────────────────────────────────────────────────────────
# قطع اتصال
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/tg/disconnect", methods=["POST"])
@require_login
def tg_disconnect():
    try:
        from bot import bot_manager
        bot_manager.stop(OWNER_ID)
    except Exception:
        pass
    return jsonify({"ok": True, "message": "⭕ اتصال قطع شد."})


# ─────────────────────────────────────────────────────────────────────────────
# حذف مخاطب از پنل
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/remove_contact")
@require_login
def remove_contact():
    contact_type = request.args.get("type")
    uid = request.args.get("uid", "")
    if uid.lstrip("-").isdigit():
        uid_int = int(uid)
        if contact_type == "friend":
            db.remove_friend(OWNER_ID, uid_int)
        elif contact_type == "enemy":
            db.remove_enemy(OWNER_ID, uid_int)
    return redirect(url_for("panel") + "#contacts")


# ─────────────────────────────────────────────────────────────────────────────
# راه‌اندازی خودکار اگر session موجود باشد
# ─────────────────────────────────────────────────────────────────────────────
def auto_start_if_session_exists():
    session_data = db.get_setting(OWNER_ID, "session_data", "")
    if session_data:
        logger.info("📂 سشن موجود یافت شد — راه‌اندازی خودکار بات...")
        _start_bot_for_owner()
    else:
        logger.info("⚠️  هیچ سشنی یافت نشد. از پنل وارد شوید.")


if __name__ == "__main__":
    auto_start_if_session_exists()
    logger.info(f"🌐 پنل مدیریت روی پورت {PORT} در حال اجرا...")
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)
