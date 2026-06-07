"""
English Tutor — FastAPI RESTful API.

Jalankan:
    uvicorn app.api.server:app --reload --host 0.0.0.0 --port 8000

Endpoints:
    POST /analyze        — Analisis kalimat (full response)
    POST /analyze/stream — Analisis kalimat (Server-Sent Events)
    GET  /health         — Health check
    POST /ingest         — Force re-ingest grammar files
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager

from app.service.engine import (
    auto_ingest,
    analyze,
    analyze_stream,
    detect_language,
    MODEL,
    COLLECTION_NAME,
)


# ==================================================
# GLOBAL STATE
# ==================================================

_state = {
    "collection": None,
    "embeddings": None,
}


# ==================================================
# LIFESPAN (startup/shutdown)
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Auto-ingest saat server startup."""
    print("[API] Starting up...")
    collection, embeddings = auto_ingest()
    _state["collection"] = collection
    _state["embeddings"] = embeddings
    print(f"[API] Ready! {collection.count()} chunks loaded.")
    yield
    print("[API] Shutting down.")


# ==================================================
# APP
# ==================================================

app = FastAPI(
    title="English Tutor API",
    description="RAG-powered English language tutor untuk pelajar Indonesia.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# SCHEMAS
# ==================================================

class AnalyzeRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Kalimat yang ingin dianalisis.",
        json_schema_extra={"examples": ["Saya belajar bahasa Inggris setiap hari"]},
    )


class AnalyzeResponse(BaseModel):
    query: str
    language: str
    result: str


class HealthResponse(BaseModel):
    status: str
    model: str
    collection: str
    chunks: int


class IngestResponse(BaseModel):
    status: str
    chunks: int


# ==================================================
# ENDPOINTS
# ==================================================

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Cek status server dan knowledge base."""
    collection = _state["collection"]
    if collection is None:
        raise HTTPException(status_code=503, detail="Knowledge base belum siap.")

    return HealthResponse(
        status="ok",
        model=MODEL,
        collection=COLLECTION_NAME,
        chunks=collection.count(),
    )


@app.post("/analyze", response_model=AnalyzeResponse, tags=["Tutor"])
async def analyze_sentence(req: AnalyzeRequest):
    """
    Analisis kalimat: terjemahkan, pecah vocabulary,
    analisis grammar, dan pecah struktur kalimat.
    """
    collection = _state["collection"]
    embeddings = _state["embeddings"]

    if collection is None:
        raise HTTPException(status_code=503, detail="Knowledge base belum siap.")

    result, language = analyze(req.query, collection, embeddings)

    return AnalyzeResponse(
        query=req.query,
        language=language,
        result=result,
    )


@app.post("/analyze/stream", tags=["Tutor"])
async def analyze_sentence_stream(req: AnalyzeRequest):
    """
    Analisis kalimat dengan Server-Sent Events (streaming).
    Cocok untuk frontend yang ingin menampilkan output secara real-time.
    """
    collection = _state["collection"]
    embeddings = _state["embeddings"]

    if collection is None:
        raise HTTPException(status_code=503, detail="Knowledge base belum siap.")

    def event_generator():
        import json
        for chunk in analyze_stream(req.query, collection, embeddings):
            # SSE format: Serialize string ke JSON agar karakter \n aman tidak memutus stream
            yield f"data: {json.dumps(chunk)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@app.post("/ingest", response_model=IngestResponse, tags=["System"])
async def force_ingest():
    """Force re-ingest semua file grammar ke ChromaDB."""
    try:
        collection, embeddings = auto_ingest(force=True)
        _state["collection"] = collection
        _state["embeddings"] = embeddings

        return IngestResponse(
            status="ok",
            chunks=collection.count(),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
