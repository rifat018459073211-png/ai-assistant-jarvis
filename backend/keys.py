"""Gemini key-র ঘূর্ণন (rotation)। key শুধু পড়া হয়, কোথাও লেখা বা ছাপা হয় না।

key কোথা থেকে আসে:
  1. GEMINI_API_KEY (একটি key, ঐচ্ছিক)
  2. GEMINI_KEYS_PATH: একটি ফাইল বা ফোল্ডার। ভেতরের লেখা থেকে "AIza..." বা "AQ...." গড়নের key খুঁজে নেয়
     (যেমন ~/wabot/config.json, ফাইলটি শুধু পড়া হয়, বদলানো হয় না)।
  3. GEMINI_KEYS_RANGE: যেমন "17-24" (গোনা শুরু ১ থেকে), শুধু ওই ক্রমের key ব্যবহার হবে।

বিশ্রামের নিয়ম: 429 (সীমা শেষ) হলে ৫ মিনিট, অচল (401/403) হলে ২৪ ঘণ্টা।
"""
import os
import re
import threading
import time

KEY_RE = re.compile(r"AIza[0-9A-Za-z_\-]{35}|AQ\.[0-9A-Za-z_\-]{20,}")
RATE_REST = 300      # ৫ মিনিট
DEAD_REST = 86400    # ২৪ ঘণ্টা


def scrub(text: str) -> str:
    """লেখা থেকে key-র মতো অংশ মুছে ফেলে (ত্রুটির বার্তায় key ছাপা এড়াতে)।"""
    return KEY_RE.sub("***", text)


def _files_in(path: str) -> list:
    path = os.path.expanduser(path)
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        out = []
        for root, _dirs, names in os.walk(path):
            for name in names:
                out.append(os.path.join(root, name))
        return sorted(out)
    return []


def _parse_range(spec: str):
    """"17-24" -> (17, 24); "5" -> (5, 5); খালি -> None"""
    spec = (spec or "").strip()
    if not spec:
        return None
    m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", spec)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
    elif spec.isdigit():
        lo = hi = int(spec)
    else:
        raise ValueError("GEMINI_KEYS_RANGE এর গড়ন ভুল। যেমন: 17-24")
    if lo < 1 or hi < lo:
        raise ValueError("GEMINI_KEYS_RANGE এর সংখ্যা ঠিক নেই")
    return lo, hi


def load_keys(single: str = "", path: str = "", key_range: str = "") -> list:
    """সব উৎস থেকে key জোগাড় করে (ডুপ্লিকেট বাদ, ক্রম ঠিক রেখে)।"""
    found = []
    for p in _files_in(path) if path else []:
        try:
            with open(p, encoding="utf-8", errors="ignore") as f:
                found.extend(KEY_RE.findall(f.read()))
        except OSError:
            continue
    unique = list(dict.fromkeys(found))

    rng = _parse_range(key_range)
    if rng:
        unique = unique[rng[0] - 1: rng[1]]

    if single and single.strip():
        unique = list(dict.fromkeys([single.strip()] + unique))
    return unique


class KeyPool:
    def __init__(self, keys: list):
        self._keys = list(keys)
        self._until = [0.0] * len(self._keys)  # কোন সময় পর্যন্ত বিশ্রামে
        self._next = 0
        self._lock = threading.Lock()

    def __len__(self):
        return len(self._keys)

    def acquire(self):
        """পরের সচল key দেয়: (index, key)। সব বিশ্রামে থাকলে None।"""
        now = time.time()
        with self._lock:
            n = len(self._keys)
            for step in range(n):
                i = (self._next + step) % n
                if self._until[i] <= now:
                    self._next = (i + 1) % n
                    return i, self._keys[i]
        return None

    def rate_limited(self, index: int):
        with self._lock:
            self._until[index] = time.time() + RATE_REST

    def dead(self, index: int):
        with self._lock:
            self._until[index] = time.time() + DEAD_REST

    def active_count(self) -> int:
        now = time.time()
        with self._lock:
            return sum(1 for u in self._until if u <= now)
