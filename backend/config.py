"""সার্ভারের সেটিংস। মান আসে পরিবেশ-চলক (environment variable) বা .env ফাইল থেকে।"""
import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv না থাকলেও চলবে
    pass

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
JARVIS_TOKEN = os.getenv("JARVIS_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "jarvis.db")

# কতগুলো আগের বার্তা Gemini-কে দেওয়া হবে
HISTORY_LIMIT = 20
