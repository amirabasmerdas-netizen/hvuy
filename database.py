import sqlite3
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    # تنظیمات per-user
    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            owner_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            PRIMARY KEY (owner_id, key)
        )
    """)

    # لیست دشمنان
    c.execute("""
        CREATE TABLE IF NOT EXISTS enemies (
            owner_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            username TEXT DEFAULT '',
            name TEXT DEFAULT '',
            added_at TEXT DEFAULT '',
            PRIMARY KEY (owner_id, user_id)
        )
    """)

    # لیست دوستان
    c.execute("""
        CREATE TABLE IF NOT EXISTS friends (
            owner_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            username TEXT DEFAULT '',
            name TEXT DEFAULT '',
            added_at TEXT DEFAULT '',
            PRIMARY KEY (owner_id, user_id)
        )
    """)

    # چت‌های سایلنت
    c.execute("""
        CREATE TABLE IF NOT EXISTS silent_chats (
            owner_id INTEGER NOT NULL,
            chat_id INTEGER NOT NULL,
            PRIMARY KEY (owner_id, chat_id)
        )
    """)

    # کاربران سایلنت
    c.execute("""
        CREATE TABLE IF NOT EXISTS silent_users (
            owner_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            PRIMARY KEY (owner_id, user_id)
        )
    """)

    # اسلات‌های پیام
    c.execute("""
        CREATE TABLE IF NOT EXISTS message_slots (
            owner_id INTEGER NOT NULL,
            slot INTEGER NOT NULL,
            content TEXT DEFAULT '',
            saved_at TEXT DEFAULT '',
            PRIMARY KEY (owner_id, slot)
        )
    """)

    # پیام‌های زمان‌بندی شده
    c.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            chat_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            send_at TEXT NOT NULL,
            sent INTEGER DEFAULT 0
        )
    """)

    # اطلاعات کاربران (تلگرام آیدی و توکن)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            owner_id INTEGER PRIMARY KEY,
            telegram_user_id INTEGER DEFAULT 0,
            token_balance INTEGER DEFAULT 0
        )
    """)

    # پیام‌های حذف‌شده
    c.execute("""
        CREATE TABLE IF NOT EXISTS deleted_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            chat_id INTEGER,
            sender_id INTEGER,
            sender_name TEXT,
            message_text TEXT,
            media_path TEXT,
            deleted_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# ─── تنظیمات ─────────────────────────────────────────────────────────────────
def get_setting(owner_id: int, key: str, default: str = None) -> str:
    conn = get_conn()
    row = conn.execute(
        "SELECT value FROM settings WHERE owner_id=? AND key=?", (owner_id, key)
    ).fetchone()
    conn.close()
    return row["value"] if row else (default or "")


def set_setting(owner_id: int, key: str, value: str):
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO settings (owner_id, key, value) VALUES (?,?,?)",
        (owner_id, key, str(value))
    )
    conn.commit()
    conn.close()


def get_all_settings(owner_id: int) -> dict:
    conn = get_conn()
    rows = conn.execute(
        "SELECT key, value FROM settings WHERE owner_id=?", (owner_id,)
    ).fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


# ─── دشمنان ──────────────────────────────────────────────────────────────────
def add_enemy(owner_id: int, user_id: int, username: str = "", name: str = ""):
    import datetime, pytz
    now = datetime.datetime.now(pytz.timezone("Asia/Tehran")).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO enemies (owner_id, user_id, username, name, added_at) VALUES (?,?,?,?,?)",
        (owner_id, user_id, username or "", name or "", now)
    )
    conn.commit()
    conn.close()


def remove_enemy(owner_id: int, user_id: int) -> bool:
    conn = get_conn()
    cur = conn.execute("DELETE FROM enemies WHERE owner_id=? AND user_id=?", (owner_id, user_id))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def is_enemy(owner_id: int, user_id: int) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT 1 FROM enemies WHERE owner_id=? AND user_id=?", (owner_id, user_id)
    ).fetchone()
    conn.close()
    return row is not None


def get_enemies(owner_id: int) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM enemies WHERE owner_id=? ORDER BY added_at DESC", (owner_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_enemies(owner_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM enemies WHERE owner_id=?", (owner_id,))
    conn.commit()
    conn.close()


# ─── دوستان ──────────────────────────────────────────────────────────────────
def add_friend(owner_id: int, user_id: int, username: str = "", name: str = ""):
    import datetime, pytz
    now = datetime.datetime.now(pytz.timezone("Asia/Tehran")).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO friends (owner_id, user_id, username, name, added_at) VALUES (?,?,?,?,?)",
        (owner_id, user_id, username or "", name or "", now)
    )
    conn.commit()
    conn.close()


def remove_friend(owner_id: int, user_id: int) -> bool:
    conn = get_conn()
    cur = conn.execute("DELETE FROM friends WHERE owner_id=? AND user_id=?", (owner_id, user_id))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def is_friend(owner_id: int, user_id: int) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT 1 FROM friends WHERE owner_id=? AND user_id=?", (owner_id, user_id)
    ).fetchone()
    conn.close()
    return row is not None


def get_friends(owner_id: int) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM friends WHERE owner_id=? ORDER BY added_at DESC", (owner_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_friends(owner_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM friends WHERE owner_id=?", (owner_id,))
    conn.commit()
    conn.close()


# ─── سایلنت ──────────────────────────────────────────────────────────────────
def add_silent_chat(owner_id: int, chat_id: int):
    conn = get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO silent_chats (owner_id, chat_id) VALUES (?,?)", (owner_id, chat_id)
    )
    conn.commit()
    conn.close()


def remove_silent_chat(owner_id: int, chat_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM silent_chats WHERE owner_id=? AND chat_id=?", (owner_id, chat_id))
    conn.commit()
    conn.close()


def is_silent_chat(owner_id: int, chat_id: int) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT 1 FROM silent_chats WHERE owner_id=? AND chat_id=?", (owner_id, chat_id)
    ).fetchone()
    conn.close()
    return row is not None


def add_silent_user(owner_id: int, user_id: int):
    conn = get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO silent_users (owner_id, user_id) VALUES (?,?)", (owner_id, user_id)
    )
    conn.commit()
    conn.close()


def remove_silent_user(owner_id: int, user_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM silent_users WHERE owner_id=? AND user_id=?", (owner_id, user_id))
    conn.commit()
    conn.close()


def is_silent_user(owner_id: int, user_id: int) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT 1 FROM silent_users WHERE owner_id=? AND user_id=?", (owner_id, user_id)
    ).fetchone()
    conn.close()
    return row is not None


# ─── اسلات پیام ──────────────────────────────────────────────────────────────
def save_message_slot(owner_id: int, slot: int, content: str):
    import datetime, pytz
    now = datetime.datetime.now(pytz.timezone("Asia/Tehran")).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO message_slots (owner_id, slot, content, saved_at) VALUES (?,?,?,?)",
        (owner_id, slot, content, now)
    )
    conn.commit()
    conn.close()


def get_message_slot(owner_id: int, slot: int) -> dict | None:
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM message_slots WHERE owner_id=? AND slot=?", (owner_id, slot)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_slots(owner_id: int) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM message_slots WHERE owner_id=? ORDER BY slot", (owner_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── پیام‌های زمان‌بندی ───────────────────────────────────────────────────────
def add_scheduled_message(owner_id: int, chat_id: int, message: str, send_at: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO scheduled_messages (owner_id, chat_id, message, send_at) VALUES (?,?,?,?)",
        (owner_id, chat_id, message, send_at)
    )
    conn.commit()
    conn.close()


def get_pending_scheduled(owner_id: int) -> list:
    import datetime, pytz
    now = datetime.datetime.now(pytz.timezone("Asia/Tehran")).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM scheduled_messages WHERE owner_id=? AND sent=0 AND send_at<=?",
        (owner_id, now)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_scheduled_sent(msg_id: int):
    conn = get_conn()
    conn.execute("UPDATE scheduled_messages SET sent=1 WHERE id=?", (msg_id,))
    conn.commit()
    conn.close()


# ─── کاربران و توکن ──────────────────────────────────────────────────────────
def _ensure_user(owner_id: int):
    conn = get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO users (owner_id, telegram_user_id, token_balance) VALUES (?,0,0)",
        (owner_id,)
    )
    conn.commit()
    conn.close()


def save_telegram_user_id(owner_id: int, tg_id: int):
    _ensure_user(owner_id)
    conn = get_conn()
    conn.execute("UPDATE users SET telegram_user_id=? WHERE owner_id=?", (tg_id, owner_id))
    conn.commit()
    conn.close()


def get_telegram_id_by_owner(owner_id: int) -> int | None:
    conn = get_conn()
    row = conn.execute(
        "SELECT telegram_user_id FROM users WHERE owner_id=?", (owner_id,)
    ).fetchone()
    conn.close()
    if row and row["telegram_user_id"]:
        return row["telegram_user_id"]
    return None


def get_token_balance(owner_id: int) -> int:
    _ensure_user(owner_id)
    conn = get_conn()
    row = conn.execute(
        "SELECT token_balance FROM users WHERE owner_id=?", (owner_id,)
    ).fetchone()
    conn.close()
    return row["token_balance"] if row else 0


def deduct_tokens(owner_id: int, amount: int):
    _ensure_user(owner_id)
    conn = get_conn()
    conn.execute(
        "UPDATE users SET token_balance=MAX(0, token_balance-?) WHERE owner_id=?",
        (amount, owner_id)
    )
    conn.commit()
    conn.close()


def add_tokens(owner_id: int, amount: int):
    _ensure_user(owner_id)
    conn = get_conn()
    conn.execute(
        "UPDATE users SET token_balance=token_balance+? WHERE owner_id=?",
        (amount, owner_id)
    )
    conn.commit()
    conn.close()


# ─── پیام‌های حذف‌شده ─────────────────────────────────────────────────────────
def save_deleted_message(owner_id: int, chat_id: int, sender_id: int,
                          sender_name: str, message_text: str, media_path: str = ""):
    import datetime, pytz
    now = datetime.datetime.now(pytz.timezone("Asia/Tehran")).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    conn.execute(
        "INSERT INTO deleted_messages (owner_id, chat_id, sender_id, sender_name, message_text, media_path, deleted_at) "
        "VALUES (?,?,?,?,?,?,?)",
        (owner_id, chat_id, sender_id, sender_name, message_text, media_path, now)
    )
    conn.commit()
    conn.close()


def get_deleted_messages(owner_id: int, limit: int = 30) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM deleted_messages WHERE owner_id=? ORDER BY deleted_at DESC LIMIT ?",
        (owner_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
