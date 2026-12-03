import uuid
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import chat_service, config, db, llm

app = FastAPI(title="Lakeview Store API + Chatbot", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    session_id: Optional[str] = Field(default=None, max_length=64)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_provider": config.LLM_PROVIDER, "llm_enabled": llm.enabled()}


@app.get("/api/categories")
def categories():
    return db.fetch_categories()


@app.get("/api/products")
def products(category: Optional[str] = None, in_stock: bool = False, q: Optional[str] = Query(default=None, max_length=80)):
    return db.fetch_products(category, in_stock, q)


@app.post("/api/chat")
def chat(req: ChatRequest):
    sid = req.session_id or str(uuid.uuid4())
    result = chat_service.handle_chat(sid, req.message.strip())
    return {"session_id": sid, **result}


@app.delete("/api/chat/{session_id}")
def reset(session_id: str):
    chat_service.reset_session(session_id)
    return {"ok": True}


@app.get("/api/logs")
def logs(limit: int = Query(default=50, le=200), x_admin_token: Optional[str] = Header(default=None)):
    if config.ADMIN_TOKEN and x_admin_token != config.ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Admin token required")
    return chat_service.recent_logs(limit)
