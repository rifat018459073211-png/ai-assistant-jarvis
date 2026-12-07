"""অনুমতির ব্যবস্থা (Approval Gate)।

নিয়ম: এজেন্টের কোনো মডিউল (Browser, কোডিং ইত্যাদি) সংবেদনশীল কাজ করার আগে
`await approvals.ask("কাজের নাম", "বিস্তারিত")` ডাকবে।
- অ্যাপ প্রতি কয়েক সেকেন্ডে /approvals/pending দেখে আপনাকে প্রশ্ন দেখায়।
- আপনি "অনুমতি দিন" চাপলে True, "না" চাপলে False ফেরত আসে।
- সময় (ডিফল্ট ৫ মিনিট) পেরিয়ে গেলে উত্তর ধরা হয় False, অর্থাৎ কাজ হবে না।
"""
import asyncio
import uuid

_requests: dict[str, dict] = {}


async def ask(action: str, details: str = "", timeout: float = 300) -> bool:
    req_id = uuid.uuid4().hex[:8]
    event = asyncio.Event()
    _requests[req_id] = {
        "id": req_id,
        "action": action,
        "details": details,
        "event": event,
        "decided": False,
        "allow": False,
    }
    try:
        await asyncio.wait_for(event.wait(), timeout)
        return bool(_requests[req_id]["allow"])
    except asyncio.TimeoutError:
        return False
    finally:
        _requests.pop(req_id, None)


def list_pending() -> list[dict]:
    return [
        {"id": r["id"], "action": r["action"], "details": r["details"]}
        for r in _requests.values()
        if not r["decided"]
    ]


def decide(req_id: str, allow: bool) -> bool:
    req = _requests.get(req_id)
    if req is None or req["decided"]:
        return False
    req["decided"] = True
    req["allow"] = allow
    req["event"].set()
    return True
