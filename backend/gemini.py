"""Gemini API-এর সঙ্গে যোগাযোগ (REST)।"""
import httpx

from config import GEMINI_API_KEY, GEMINI_MODEL

SYSTEM_PROMPT = (
    "তুমি JARVIS, একজন ব্যক্তিগত AI সহকারী। ব্যবহারকারী যে ভাষায় লেখেন (বাংলা বা ইংরেজি) "
    "সেই ভাষাতেই উত্তর দাও। উত্তর পরিষ্কার ও সংক্ষিপ্ত রাখো। "
    "লগইন, পেমেন্ট, ফাইল পরিবর্তন বা কোড চালানোর মতো কাজ ব্যবহারকারীর অনুমতি ছাড়া কখনো করবে না।"
)


async def generate(history: list[dict]) -> str:
    """history = [{"role": "user" | "model", "text": "..."}, ...]"""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY সেট করা নেই")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {"role": h["role"], "parts": [{"text": h["text"]}]} for h in history
        ],
    }
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            url, headers={"x-goog-api-key": GEMINI_API_KEY}, json=payload
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Gemini ত্রুটি {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    try:
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts).strip()
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Gemini উত্তর দেয়নি: " + str(data)[:300])
    return text or "(খালি উত্তর)"
