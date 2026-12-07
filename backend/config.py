"""সার্ভারের সেটিংস। মান আসে পরিবেশ-চলক (environment variable) বা .env ফাইল থেকে।"""
import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv না থাকলে (যেমন Termux Lite) নিজেই .env পড়ে নেবে
    if os.path.exists(".env"):
        with open(".env", encoding="utf-8") as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith("#") and "=" in _line:
                    _k, _v = _line.split("=", 1)
                    os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
JARVIS_TOKEN = os.getenv("JARVIS_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "jarvis.db")

# কতগুলো আগের বার্তা Gemini-কে দেওয়া হবে
HISTORY_LIMIT = 20
