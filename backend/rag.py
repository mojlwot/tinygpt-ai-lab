import io
import json
import os
import uuid
from typing import Dict, List, Optional

import numpy as np
from ollama import AsyncClient
from pypdf import PdfReader

STORE_PATH = os.path.join(os.path.dirname(__file__), "data", "vector_store.json")


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> List[str]:
    """Split text into overlapping chunks for embedding and retrieval."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks: List[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        chunks.append(cleaned[start:end])
        if end == len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


def extract_text_from_file(filename: str, content: bytes) -> str:
    """Extract plain text from .pdf or UTF-8 text files (.txt, .md, .csv, .json)."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    return content.decode("utf-8", errors="replace").strip()


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two embedding vectors."""
    a = np.array(vec_a, dtype=np.float32)
    b = np.array(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


class LocalVectorStore:
    """Lightweight persistent JSON + NumPy vector store for Lab 7 & 8."""

    def __init__(self, path: str = STORE_PATH) -> None:
        self.path = path
        self.records: List[Dict[str, object]] = []
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self.records = data
            except (OSError, json.JSONDecodeError):
                self.records = []

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.records, f, ensure_ascii=False)

    async def _embed(
        self, texts: List[str], ollama_host: str, embed_model: str
    ) -> List[List[float]]:
        client = AsyncClient(host=ollama_host)
        response = await client.embed(model=embed_model, input=texts)
        return [list(emb) for emb in response.embeddings]

    async def add_document(
        self,
        source: str,
        text: str,
        ollama_host: str,
        embed_model: str,
    ) -> int:
        chunks = chunk_text(text)
        if not chunks:
            return 0
        embeddings = await self._embed(chunks, ollama_host, embed_model)
        for chunk, emb in zip(chunks, embeddings):
            self.records.append(
                {
                    "id": str(uuid.uuid4()),
                    "source": source,
                    "text": chunk,
                    "embedding": emb,
                }
            )
        self._save()
        return len(chunks)

    async def search(
        self,
        query: str,
        ollama_host: str,
        embed_model: str,
        top_k: int = 3,
    ) -> List[Dict[str, object]]:
        if not self.records or not query.strip():
            return []
        query_emb = (await self._embed([query], ollama_host, embed_model))[0]
        scored: List[Dict[str, object]] = []
        for rec in self.records:
            emb = rec.get("embedding")
            if not isinstance(emb, list) or len(emb) != len(query_emb):
                continue
            score = cosine_similarity(query_emb, emb)
            scored.append(
                {
                    "source": rec["source"],
                    "text": rec["text"],
                    "score": round(score, 4),
                }
            )
        scored.sort(key=lambda item: float(item["score"]), reverse=True)
        return scored[:top_k]

    def summary(self) -> Dict[str, object]:
        counts: Dict[str, int] = {}
        for rec in self.records:
            src = str(rec.get("source", "unknown"))
            counts[src] = counts.get(src, 0) + 1
        return {
            "total_chunks": len(self.records),
            "documents": [
                {"source": src, "chunks": cnt} for src, cnt in counts.items()
            ],
        }

    def clear(self) -> None:
        self.records = []
        self._save()
