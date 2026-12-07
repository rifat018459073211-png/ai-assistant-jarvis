"""JARVIS Lite সার্ভার: Termux (ফোনের ভেতরে) চালানোর জন্য।

এতে কোনো বাইরের প্যাকেজ লাগে না, শুধু Python থাকলেই চলে (pip install দরকার নেই)।
API ঠিক main.py-এর মতোই, তাই অ্যাপে কোনো পরিবর্তন লাগে না।

চালানোর কমান্ড (backend ফোল্ডারের ভেতর থেকে):
    python server_lite.py

পরিবেশ-চলক (.env বা export দিয়ে): JARVIS_TOKEN এবং GEMINI_API_KEY বা GEMINI_KEYS_PATH,
ঐচ্ছিক GEMINI_KEYS_RANGE (যেমন 17-24), GEMINI_MODEL, HOST, PORT
HOST ডিফল্ট 127.0.0.1, অর্থাৎ শুধু এই ফোনের অ্যাপই সার্ভারে ঢুকতে পারবে (সবচেয়ে নিরাপদ)।
"""
import json
import os
import secrets
import threading
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from config import (
    GEMINI_API_KEY, GEMINI_BASE_URL, GEMINI_KEYS_PATH, GEMINI_KEYS_RANGE,
    GEMINI_MODEL, HISTORY_LIMIT, JARVIS_TOKEN,
)
from keys import KeyPool, load_keys, scrub
from modules.memory import add_message, init_db, recent_messages

POOL = KeyPool(load_keys(GEMINI_API_KEY, GEMINI_KEYS_PATH, GEMINI_KEYS_RANGE))

SYSTEM_PROMPT = (
    "তুমি JARVIS, একজন ব্যক্তিগত AI সহকারী। ব্যবহারকারী যে ভাষায় লেখেন (বাংলা বা ইংরেজি) "
    "সেই ভাষাতেই উত্তর দাও। উত্তর পরিষ্কার ও সংক্ষিপ্ত রাখো। "
    "লগইন, পেমেন্ট, ফাইল পরিবর্তন বা কোড চালানোর মতো কাজ ব্যবহারকারীর অনুমতি ছাড়া কখনো করবে না।"
)

# ---------- অনুমতির ব্যবস্থা (থ্রেড-ভিত্তিক) ----------
_lock = threading.Lock()
_requests: dict = {}


def ask_approval(action: str, details: str = "", timeout: float = 300) -> bool:
    """সংবেদনশীল কাজের আগে ডাকুন। ফোনে অনুমতির ডায়ালগ আসে; না দিলে বা সময় পেরোলে False।"""
    req_id = uuid.uuid4().hex[:8]
    event = threading.Event()
    with _lock:
        _requests[req_id] = {
            "id": req_id, "action": action, "details": details,
            "event": event, "decided": False, "allow": False,
        }
    event.wait(timeout)
    with _lock:
        req = _requests.pop(req_id, None)
    return bool(req and req["decided"] and req["allow"])


def list_pending() -> list:
    with _lock:
        return [
            {"id": r["id"], "action": r["action"], "details": r["details"]}
            for r in _requests.values() if not r["decided"]
        ]


def decide(req_id: str, allow: bool) -> bool:
    with _lock:
        req = _requests.get(req_id)
        if req is None or req["decided"]:
            return False
        req["decided"] = True
        req["allow"] = allow
        req["event"].set()
        return True


# ---------- Gemini ----------
def _call_gemini(key: str, history: list):
    """একটি key দিয়ে একবার ডাকে। (সফল হলে লেখা, ব্যর্থ হলে HTTP কোড ও বার্তা)"""
    url = f"{GEMINI_BASE_URL}/models/{GEMINI_MODEL}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": h["role"], "parts": [{"text": h["text"]}]} for h in history],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8")), 200, ""
    except urllib.error.HTTPError as e:
        return None, e.code, e.read().decode("utf-8", "ignore")[:300]
    except urllib.error.URLError as e:
        raise RuntimeError(f"ইন্টারনেট সংযোগ ত্রুটি: {e.reason}")


def gemini_generate(history: list) -> str:
    if len(POOL) == 0:
        raise RuntimeError("কোনো Gemini key পাওয়া যায়নি (GEMINI_API_KEY বা GEMINI_KEYS_PATH দিন)")
    last_error = ""
    for _ in range(len(POOL)):
        got = POOL.acquire()
        if got is None:
            break
        index, key = got
        data, code, body = _call_gemini(key, history)
        if code == 200:
            try:
                parts = data["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts).strip()
            except (KeyError, IndexError, TypeError):
                raise RuntimeError("Gemini উত্তর দেয়নি: " + scrub(str(data)[:300]))
            return text or "(খালি উত্তর)"
        last_error = f"Gemini ত্রুটি {code}: {scrub(body)}"
        if code == 429:
            POOL.rate_limited(index)   # ৫ মিনিট বিশ্রাম, পরের key চেষ্টা
            continue
        if code in (401, 403) or (code == 400 and "API key" in body):
            POOL.dead(index)           # ২৪ ঘণ্টা বিশ্রাম, পরের key চেষ্টা
            continue
        raise RuntimeError(last_error)  # অন্য ত্রুটিতে key বদলে লাভ নেই
    raise RuntimeError("সব key এখন বিশ্রামে বা অচল। " + last_error)


# ---------- HTTP সার্ভার ----------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # অনুরোধের লগে গোপন কিছু না ছাপাতে
        pass

    def _send(self, code: int, obj: dict):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        got = self.headers.get("Authorization", "")
        return secrets.compare_digest(got.encode(), f"Bearer {JARVIS_TOKEN}".encode())

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 100_000:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"status": "ok"})
        if not self._authorized():
            return self._send(401, {"detail": "ভুল বা অনুপস্থিত টোকেন"})
        if self.path == "/approvals/pending":
            return self._send(200, {"pending": list_pending()})
        self._send(404, {"detail": "পাওয়া যায়নি"})

    def do_POST(self):
        if not self._authorized():
            return self._send(401, {"detail": "ভুল বা অনুপস্থিত টোকেন"})
        body = self._read_json()

        if self.path == "/chat":
            message = str(body.get("message", "")).strip()
            if not message or len(message) > 4000:
                return self._send(422, {"detail": "বার্তা খালি বা খুব বড়"})
            add_message("user", message)
            try:
                reply = gemini_generate(recent_messages(HISTORY_LIMIT))
            except RuntimeError as e:
                return self._send(502, {"detail": str(e)})
            add_message("model", reply)
            return self._send(200, {"reply": reply})

        if self.path == "/approvals/test":
            threading.Thread(
                target=ask_approval,
                args=("পরীক্ষা: নমুনা অনুমতি", "এটি শুধু পরীক্ষা। অনুমতি দিন বা না দিন, কিছুই ঘটবে না।"),
                daemon=True,
            ).start()
            return self._send(200, {"status": "অনুরোধ তৈরি হয়েছে, অ্যাপে ডায়ালগ আসবে"})

        if self.path.startswith("/approvals/"):
            req_id = self.path.rsplit("/", 1)[-1]
            if not decide(req_id, bool(body.get("allow", False))):
                return self._send(404, {"detail": "এই অনুরোধ আর নেই"})
            return self._send(200, {"status": "ok"})

        self._send(404, {"detail": "পাওয়া যায়নি"})


def main():
    if len(JARVIS_TOKEN) < 12:
        raise SystemExit("JARVIS_TOKEN সেট করা নেই বা খুব ছোট (কমপক্ষে ১২ অক্ষর দিন)")
    init_db()
    print(f"Gemini key পাওয়া গেছে: {len(POOL)} টি")
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"JARVIS Lite চালু: http://{host}:{port}  (বন্ধ করতে Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()