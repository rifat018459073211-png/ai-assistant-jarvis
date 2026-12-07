"""সহজ স্মৃতি: কথোপকথন ও স্থায়ী তথ্য SQLite ফাইলে জমা থাকে।"""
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
        conn.execute(
            """CREATE TABLE IF NOT EXISTS facts (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   text TEXT NOT NULL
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


def add_fact(text: str) -> int:
    with _connect() as conn:
        return conn.execute("INSERT INTO facts (text) VALUES (?)", (text,)).lastrowid


def list_facts() -> list[tuple]:
    with _connect() as conn:
        return conn.execute("SELECT id, text FROM facts ORDER BY id").fetchall()


def delete_fact(fact_id: int) -> bool:
    with _connect() as conn:
        return conn.execute("DELETE FROM facts WHERE id = ?", (fact_id,)).rowcount > 0
