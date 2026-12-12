import json
import os
from typing import AsyncGenerator, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from ollama import AsyncClient
from pydantic import BaseModel, Field

from guardrails import check_input_guardrails, filter_output_text
from rag import LocalVectorStore, extract_text_from_file

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.getenv("EMBED_MODEL", DEFAULT_MODEL)

app = FastAPI(
    title="TinyGPT AI Lab API",
    description="FastAPI backend with RAG (Lab 7-8) and Guardrails (Lab 14)",
    version="0.2.0",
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

vector_store = LocalVectorStore()


class ChatMessage(BaseModel):
    role: str = Field(..., description="system, user, or assistant")
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    model: Optional[str] = None
    temperature: float = Field(default=0.7, ge=0.0, le=1.5)
    system_prompt: Optional[str] = None
    stream: bool = True
    use_rag: bool = False
    guardrails: bool = True
    top_k: int = Field(default=3, ge=1, le=10)


class IngestRequest(BaseModel):
    source: str = Field(default="manual-note", min_length=1)
    text: str = Field(..., min_length=1)


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=3, ge=1, le=10)


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Basic health check endpoint."""
    return {
        "status": "ok",
        "ollama_host": OLLAMA_HOST,
        "default_model": DEFAULT_MODEL,
        "embed_model": EMBED_MODEL,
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


@app.get("/api/rag/documents")
async def get_rag_documents() -> Dict[str, object]:
    """Return ingested documents and chunk counts (Lab 7)."""
    return vector_store.summary()


@app.post("/api/rag/ingest")
async def ingest_text(request: IngestRequest) -> Dict[str, object]:
    """Chunk, embed, and store text in the local vector store (Lab 7)."""
    try:
        added = await vector_store.add_document(
            source=request.source,
            text=request.text,
            ollama_host=OLLAMA_HOST,
            embed_model=EMBED_MODEL,
        )
        return {"status": "ok", "source": request.source, "chunks_added": added}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/rag/upload")
async def upload_document(file: UploadFile = File(...)) -> Dict[str, object]:
    """Upload a .txt, .md, or .pdf file into the vector store (Lab 7)."""
    filename = file.filename or "uploaded.txt"
    content = await file.read()
    text = extract_text_from_file(filename, content)
    if not text:
        raise HTTPException(status_code=400, detail="File contains no readable text.")
    try:
        added = await vector_store.add_document(
            source=filename,
            text=text,
            ollama_host=OLLAMA_HOST,
            embed_model=EMBED_MODEL,
        )
        return {"status": "ok", "source": filename, "chunks_added": added}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/rag/search")
async def search_rag(request: SearchRequest) -> Dict[str, object]:
    """Search similar chunks using cosine similarity (Lab 8 Retrieve step)."""
    try:
        results = await vector_store.search(
            query=request.query,
            ollama_host=OLLAMA_HOST,
            embed_model=EMBED_MODEL,
            top_k=request.top_k,
        )
        return {"results": results}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.delete("/api/rag/clear")
async def clear_rag() -> Dict[str, str]:
    """Clear all stored document chunks."""
    vector_store.clear()
    return {"status": "cleared"}


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """Chat endpoint with Guardrails (Lab 14) and RAG (Lab 8)."""
    latest_user_text = ""
    for msg in reversed(request.messages):
        if msg.role == "user":
            latest_user_text = msg.content
            break

    # Lab 14: Input Sanitization Layer
    if request.guardrails and latest_user_text:
        is_safe, reason = check_input_guardrails(latest_user_text)
        if not is_safe:
            raise HTTPException(
                status_code=400,
                detail=f"Blocked by AI Guardrails: {reason}",
            )

    # Lab 8: Retrieve & Augment
    sources: List[Dict[str, object]] = []
    rag_context_block = ""
    if request.use_rag and latest_user_text:
        try:
            sources = await vector_store.search(
                query=latest_user_text,
                ollama_host=OLLAMA_HOST,
                embed_model=EMBED_MODEL,
                top_k=request.top_k,
            )
            if sources:
                joined = "\n\n".join(
                    f"[{i + 1}] ({s['source']}, score={s['score']}): {s['text']}"
                    for i, s in enumerate(sources)
                )
                rag_context_block = (
                    "\n\nUse the following retrieved context to answer the user's question. "
                    "If the answer is not in the context, state that clearly.\n\n"
                    f"--- CONTEXT ---\n{joined}\n--- END CONTEXT ---"
                )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"RAG retrieval failed: {exc}")

    client = AsyncClient(host=OLLAMA_HOST)
    model_name = request.model or DEFAULT_MODEL

    messages_payload: List[Dict[str, str]] = []
    combined_system = (request.system_prompt or "").strip() + rag_context_block
    if combined_system.strip():
        messages_payload.append({"role": "system", "content": combined_system.strip()})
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
            reply = res.message.content
            if request.guardrails:
                reply = filter_output_text(reply)
            return {"model": model_name, "content": reply, "sources": sources}
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))

    async def token_generator() -> AsyncGenerator[str, None]:
        try:
            if sources:
                yield f"data: {json.dumps({'sources': sources, 'done': False}, ensure_ascii=False)}\n\n"
            stream = await client.chat(
                model=model_name,
                messages=messages_payload,
                options=options,
                stream=True,
            )
            async for chunk in stream:
                content = chunk.message.content if chunk.message else ""
                if request.guardrails and content:
                    content = filter_output_text(content)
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
