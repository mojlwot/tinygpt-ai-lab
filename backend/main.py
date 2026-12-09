import json
import os
from typing import AsyncGenerator, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from ollama import AsyncClient
from pydantic import BaseModel, Field

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen2.5:7b")

app = FastAPI(
    title="TinyGPT AI Lab API",
    description="FastAPI backend for TinyGPT AI Lab (MacBook local dev & Jetson Orin Nano ready)",
    version="0.1.0",
)

# Set 2 Lab 5: Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str = Field(..., description="system, user, or assistant")
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    model: Optional[str] = None
    temperature: float = Field(default=0.7, ge=0.0, le=1.5)
    system_prompt: Optional[str] = None
    stream: bool = True


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Basic health check endpoint."""
    return {
        "status": "ok",
        "ollama_host": OLLAMA_HOST,
        "default_model": DEFAULT_MODEL,
    }


@app.get("/api/models")
async def list_models() -> Dict[str, List[str]]:
    """List models available in the configured Ollama instance."""
    client = AsyncClient(host=OLLAMA_HOST)
    try:
        response = await client.list()
        models = [m.model for m in response.models if m.model]
        return {"models": models}
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Cannot connect to Ollama at {OLLAMA_HOST}: {exc}",
        )


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """Stream or return chat completions from Ollama (Set 2 Lab 3)."""
    client = AsyncClient(host=OLLAMA_HOST)
    model_name = request.model or DEFAULT_MODEL

    messages_payload: List[Dict[str, str]] = []
    if request.system_prompt:
        messages_payload.append({"role": "system", "content": request.system_prompt})
    for msg in request.messages:
        messages_payload.append({"role": msg.role, "content": msg.content})

    options = {"temperature": request.temperature}

    if not request.stream:
        try:
            res = await client.chat(
                model=model_name,
                messages=messages_payload,
                options=options,
                stream=False,
            )
            return {
                "model": model_name,
                "content": res.message.content,
            }
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))

    async def token_generator() -> AsyncGenerator[str, None]:
        try:
            stream = await client.chat(
                model=model_name,
                messages=messages_payload,
                options=options,
                stream=True,
            )
            async for chunk in stream:
                content = chunk.message.content if chunk.message else ""
                payload = json.dumps(
                    {"content": content, "done": bool(chunk.done)},
                    ensure_ascii=False,
                )
                yield f"data: {payload}\n\n"
        except Exception as exc:
            error_payload = json.dumps({"error": str(exc), "done": True})
            yield f"data: {error_payload}\n\n"

    return StreamingResponse(token_generator(), media_type="text/event-stream")


@app.get("/api/mock/parking")
async def mock_parking_matrix() -> Dict[str, object]:
    """Mock 2D parking matrix endpoint for Set 3 Lab 14 frontend development."""
    matrix = [
        [0, 1, 0, 0],
        [1, 1, 0, 1],
    ]
    total_vacant = sum(1 for row in matrix for cell in row if cell == 0)
    return {
        "parking_zone": "Floor_1_Zone_A",
        "matrix": matrix,
        "total_vacant": total_vacant,
    }
