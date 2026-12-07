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
# একাধিক key: ফাইল বা ফোল্ডারের পথ, আর ঐচ্ছিক ক্রম-সীমা (যেমন 17-24)
GEMINI_KEYS_PATH = os.getenv("GEMINI_KEYS_PATH", "").strip()
GEMINI_KEYS_RANGE = os.getenv("GEMINI_KEYS_RANGE", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
GEMINI_BASE_URL = os.getenv(
    "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
).strip().rstrip("/")
JARVIS_TOKEN = os.getenv("JARVIS_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "jarvis.db")

# কতগুলো আগের বার্তা Gemini-কে দেওয়া হবে
HISTORY_LIMIT = 20