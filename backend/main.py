"""ArcChat API.

FastAPI server that wraps a local Phi-3 instruct model. The model loads in a
background thread at startup so the API comes up instantly and reports its
readiness through /api/health.
"""

import logging
import os
import threading
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()  # must run before model_handler reads env vars

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from model_handler import DEFAULT_SYSTEM_PROMPT, MODEL_ID, ModelHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("arcchat.api")

handler = ModelHandler()


def _load_model_in_background() -> None:
    try:
        handler.load()
    except Exception:  # noqa: BLE001
        logger.exception("Model failed to load")


@asynccontextmanager
async def lifespan(app: FastAPI):
    thread = threading.Thread(target=_load_model_in_background, daemon=True)
    thread.start()
    yield


app = FastAPI(
    title="ArcChat API",
    description="Local LLM chat API accelerated for Intel Arc GPUs",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HistoryMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=16000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=16000)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=40)
    system_prompt: str | None = Field(default=None, max_length=4000)
    max_tokens: int = Field(default=512, ge=16, le=1024)
    temperature: float = Field(default=0.7, ge=0.0, le=1.5)


class ChatResponse(BaseModel):
    response: str
    model: str
    backend: str
    device: str
    latency_ms: int
    completion_tokens: int


@app.get("/")
def root():
    return {
        "name": "ArcChat API",
        "model": MODEL_ID,
        "docs": "/docs",
        "health": "/api/health",
        "chat": "POST /api/chat",
    }


@app.get("/api/health")
def health():
    return {
        "status": "ok" if handler.ready else "loading",
        "ready": handler.ready,
        "model": MODEL_ID,
        "backend": handler.backend,
        "device": handler.device,
        "error": handler.load_error,
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if handler.load_error:
        raise HTTPException(status_code=500, detail=f"Model failed to load: {handler.load_error}")
    if not handler.ready:
        raise HTTPException(
            status_code=503,
            detail="Model is still loading. Check /api/health and retry shortly.",
        )

    messages = [{"role": "system", "content": req.system_prompt or DEFAULT_SYSTEM_PROMPT}]
    messages += [m.model_dump() for m in req.history]
    messages.append({"role": "user", "content": req.message})

    try:
        result = handler.generate(
            messages,
            max_new_tokens=req.max_tokens,
            temperature=req.temperature,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Generation failed")
        raise HTTPException(status_code=500, detail=f"Generation failed: {exc}") from exc

    return ChatResponse(
        response=result["text"],
        model=MODEL_ID,
        backend=handler.backend or "unknown",
        device=handler.device or "unknown",
        latency_ms=result["latency_ms"],
        completion_tokens=result["completion_tokens"],
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
