"""সহজ স্মৃতি: কথোপকথন SQLite ফাইলে জমা থাকে।

এটি শুরুর জন্য। পরের ধাপে AgentMemory যুক্ত করলে এই মডিউলের ভেতরটা বদলানো হবে,
বাইরের ফাংশনগুলোর নাম একই থাকবে।
"""
import sqlite3

from config import DB_PATH


def _connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS messages (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   role TEXT NOT NULL,
                   text TEXT NOT NULL,
                   created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
               )"""
        )


def add_message(role: str, text: str) -> None:
    with _connect() as conn:
        conn.execute("INSERT INTO messages (role, text) VALUES (?, ?)", (role, text))


def recent_messages(limit: int = 20) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT role, text FROM messages ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    rows.reverse()
    return [{"role": r, "text": t} for r, t in rows]
