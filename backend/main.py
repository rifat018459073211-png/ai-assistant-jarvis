"""JARVIS Backend: অ্যাপ থেকে আসা অনুরোধ এখানে সামলানো হয়।

চালানোর কমান্ড (backend ফোল্ডারের ভেতর থেকে):
    uvicorn main:app --host 0.0.0.0 --port 8000
"""
import asyncio
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

import approvals
import gemini
from config import HISTORY_LIMIT, JARVIS_TOKEN
from modules.memory import add_message, init_db, recent_messages

_background_tasks: set = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if len(JARVIS_TOKEN) < 12:
        raise RuntimeError("JARVIS_TOKEN সেট করা নেই বা খুব ছোট (কমপক্ষে ১২ অক্ষর দিন)")
    init_db()
    yield


app = FastAPI(title="JARVIS Backend", lifespan=lifespan)


def require_token(authorization: str = Header(default="")) -> None:
    expected = f"Bearer {JARVIS_TOKEN}"
    if not secrets.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="ভুল বা অনুপস্থিত টোকেন")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class DecisionIn(BaseModel):
    allow: bool


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", dependencies=[Depends(require_token)])
async def chat(body: ChatIn):
    add_message("user", body.message)
    history = recent_messages(HISTORY_LIMIT)
    try:
        reply = await gemini.generate(history)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    add_message("model", reply)
    return {"reply": reply}


@app.get("/approvals/pending", dependencies=[Depends(require_token)])
async def pending_approvals():
    return {"pending": approvals.list_pending()}


@app.post("/approvals/test", dependencies=[Depends(require_token)])
async def test_approval():
    """অনুমতির ডায়ালগ ঠিকমতো আসছে কিনা পরীক্ষার জন্য।"""
    task = asyncio.create_task(
        approvals.ask("পরীক্ষা: নমুনা অনুমতি", "এটি শুধু পরীক্ষা। অনুমতি দিন বা না দিন, কিছুই ঘটবে না।")
    )
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return {"status": "অনুরোধ তৈরি হয়েছে, অ্যাপে কয়েক সেকেন্ডের মধ্যে ডায়ালগ আসবে"}


@app.post("/approvals/{req_id}", dependencies=[Depends(require_token)])
async def decide_approval(req_id: str, body: DecisionIn):
    if not approvals.decide(req_id, body.allow):
        raise HTTPException(status_code=404, detail="এই অনুরোধ আর নেই")
    return {"status": "ok"}
