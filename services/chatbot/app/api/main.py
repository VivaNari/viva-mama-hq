from __future__ import annotations

import asyncio
import json
import logging
import secrets
import base64
import time
import uuid
from typing import Any, Dict, List, Literal, Optional

from app.attachments.schemas import AttachmentRef
from app.chains.chat_pipeline_mcp import chat_once, chat_once_name_detector
from app.contents.draft import DraftError, draft_content
from app.contents.index import reindex as reindex_contents
from app.contents.schemas import (
    AllowedContent,
    ContentDraftRequest,
    ContentDraftResponse,
    ContentReindexRequest,
    ContentReindexResponse,
    ContentSearchRequest,
    ContentSearchResponse,
)
from app.contents.search import get_content_index
from app.memory.redis_memory import RedisSessionMemory
from app.records.analyze_record import analyze_record
from app.records.health_summary import SummaryError, build_health_summary
from app.records.schemas import (
    HealthSummaryRequest,
    HealthSummaryResponse,
    RecordAnalyzeRequest,
    RecordAnalyzeResponse,
)
from app.settings import settings
from app.speech import sarvam
from app.speech.transliterate import TransliterationError, transliterate_to_devanagari
from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# DEBUG for the chat pipeline makes build_prompt() output visible locally. Never in
# deployed environments: the prompt holds her profile and anything read off a report
# she shared, which do not belong in logs.
if settings.is_development:
    logging.getLogger("app.chains.chat_pipeline_mcp").setLevel(logging.DEBUG)

limiter = Limiter(key_func=get_remote_address)

API_KEY = settings.api_key

app = FastAPI(
    title="Postpartum Wellness Assistant (RAG + MCP)",
    version="0.1.0",
    description="AI-powered postpartum wellness chatbot with personalized recommendations",  # (12)
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.is_development else [],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# Request Models
class ChatRequest(BaseModel):
    """Chat request with user context"""

    query: Optional[str] = Field(
        None, max_length=2000, description="User's message (optional with attachments)"
    )
    user_id: Optional[str] = Field(None, description="User's MongoDB ObjectId for personalization")
    session_id: Optional[str] = Field(None, description="Conversation session ID")
    model: Optional[str] = Field(None, description="Model to use for chat")
    lang: Optional[Literal["en", "hi"]] = Field(None, description="Language to answer in")
    attachments: List[AttachmentRef] = Field(
        default_factory=list,
        max_length=3,
        description="Files stored by the core API: up to 3 images, or 1 PDF",
    )
    # Contents this user may be suggested (approved, unchanged, her stage, with lock
    # state), computed by the core API. Never suggest anything outside this list.
    allowed_contents: List[AllowedContent] = Field(default_factory=list, max_length=500)
    # BUG-024: parts of her health history still empty (medical, pregnancy, delivery,
    # habits, support), computed by the core API.
    history_missing: List[str] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def _query_or_attachments(self) -> "ChatRequest":
        if not (self.query and self.query.strip()) and not self.attachments:
            raise ValueError("query or attachments is required")
        if self.attachments and not self.user_id:
            raise ValueError("user_id is required with attachments")
        pdfs = sum(1 for a in self.attachments if a.kind == "pdf")
        if pdfs and len(self.attachments) > 1:
            raise ValueError("send one PDF, or up to 3 images")
        return self


class ChatResponse(BaseModel):
    """Chat response with metadata"""

    session_id: str
    answer: str
    intent: str
    used_rag: bool
    rag_best_score: float
    products: List[Dict[str, Any]] = []
    # Experts this answer recommended, as {id, name, speciality}. The core server
    # re-validates these against the user's visible expert list before the app
    # renders a "Connect" button from them.
    suggested_experts: List[Dict[str, Any]] = []
    # Content cards, as {id, locked, exact, score}: at most two, at most one locked,
    # only from `allowed_contents`. The core server re-checks them before the app
    # shows a card.
    suggested_contents: List[Dict[str, Any]] = []
    # Show a "Request a call with a VivaMama counsellor" button under this answer.
    suggest_counsellor: bool = False
    # BUG-024: show an "Add your health details" button under this answer.
    suggest_history: bool = False
    # Logs read from her message ("today my bp is 118/80"), as
    # {logType, fields, mode?, medicineRef?}. The core server validates them and
    # asks her to confirm before anything is saved.
    proposed_logs: List[Dict[str, Any]] = []
    # A finished mood check (Clinician Rule A5): {tool, score, outcome, stage,
    # anxiety_score?, self_harm?, phq2_score?, language, version, completed_at}. The
    # core server saves it on the user. Scores only, never her answers.
    screening_result: Optional[Dict[str, Any]] = None
    escalation_banner: Optional[str] = None
    latency_seconds: Optional[float] = None
    # Per-step milliseconds (mcp, rag, translate, content_search, llm, other, total)
    # plus prompt/answer sizes. Numbers only, nothing about her.
    timing_ms: Optional[Dict[str, float]] = None
    request_id: Optional[str] = None
    final_prompt: Optional[str] = None
    # Attachment turns: {verdict, category, subject, reason_code, per_item}. Never
    # describes the content of a refused file.
    attachment: Optional[Dict[str, Any]] = None
    # True when the files were refused or unreadable: the core API gives her
    # question back.
    quota_refund: bool = False


def _check_uri_scope(user_id: Optional[str], refs: List[AttachmentRef], prefix: str) -> None:
    """
    Files may only be read from one bucket, under this user's prefix. Defence in
    depth behind the API key: a leaked key still cannot make Gemini read the RAG
    buckets or another user's reports.
    """
    if any(not a.uri.startswith(prefix) for a in refs):
        raise HTTPException(status_code=422, detail="Attachment is not this user's")


def _check_attachment_scope(req: ChatRequest) -> None:
    if not req.attachments:
        return
    if not settings.attachments_enabled or not settings.attachments_bucket:
        raise HTTPException(status_code=422, detail="Attachments are not enabled")
    _check_uri_scope(
        req.user_id, req.attachments, f"gs://{settings.attachments_bucket}/chat/{req.user_id}/"
    )


def _check_record_scope(req: RecordAnalyzeRequest) -> None:
    if not settings.health_records_bucket:
        raise HTTPException(status_code=422, detail="Health records are not enabled")
    _check_uri_scope(
        req.user_id,
        req.files,
        f"gs://{settings.health_records_bucket}/records/{req.user_id}/{req.record_id}/",
    )


class ChatNameDetectorRequest(BaseModel):
    """Name detection request"""

    response: str = Field(..., min_length=1, max_length=500)


class ChatNameDetectorResponse(BaseModel):
    detected_name: Optional[str] = None
    has_name: bool
    ask_back: Optional[str] = None


def require_api_key(x_api_key: Optional[str] = Header(None)):
    """
    API key authentication with timing-attack protection.

    Security improvements:
    - Uses secrets.compare_digest() to prevent timing attacks (2)
    - Clear error messages
    - Logs authentication attempts (6)
    """
    if API_KEY:
        if not x_api_key:
            logger.warning("Authentication failed: Missing X-API-Key header")  # (6)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header"
            )

        # Use constant-time comparison to prevent timing attacks (2)
        if not secrets.compare_digest(x_api_key, API_KEY):
            logger.warning("Authentication failed: Invalid API key")  # (6)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid X-API-Key"
            )

    return True


def get_memory() -> RedisSessionMemory:
    return RedisSessionMemory(window_size=6)


# Readiness flag: True only once the embedding model (downloaded from GCS on
# boot) and the FAISS index are loaded. The Cloud Run startup probe polls
# /readyz and withholds traffic until this is True — so a freshly scaled-up
# instance never receives requests before its model is ready.
_MODEL_READY = False
_WARMUP_ERROR: Optional[str] = None


WARM_EXTRAS_TIMEOUT_S = 45.0


async def _warm_extras() -> None:
    """Gemini clients, the shared MCP session and the content index, in parallel.
    Each failure is logged and ignored: the first question then pays that cost."""
    import asyncio

    loop = asyncio.get_event_loop()

    async def timed(name: str, coro) -> None:
        started = time.time()
        try:
            await coro
            logger.info(f"Warmup: {name} ready in {time.time() - started:.1f}s")
        except Exception as e:
            logger.warning(f"Warmup: {name} failed ({type(e).__name__}: {e})")

    def ping(**role) -> None:
        from app.llm.factory import get_llm

        model = role.pop("model", None)
        get_llm(model, **role).invoke("Reply with the single word OK.")

    async def mcp() -> None:
        from app.chains.mcp_session import shared_mcp

        if await shared_mcp.get() is None:
            raise RuntimeError("MCP session did not start")

    def content_index() -> None:
        from app.contents.search import get_content_index

        get_content_index().refresh()

    jobs = [
        timed("main model", loop.run_in_executor(None, lambda: ping())),
        # The retrieval translation (16 s on a cold client) and the log-from-chat extractor.
        timed("translation model", loop.run_in_executor(None, lambda: ping(model=settings.translation_model))),
        timed("extractor model", loop.run_in_executor(None, lambda: ping(extractor=True))),
        timed("MCP session", mcp()),
    ]
    if settings.content_suggestions_mode != "off":
        jobs.append(timed("content index", loop.run_in_executor(None, content_index)))
    await asyncio.gather(*jobs)


async def _warmup_model() -> None:
    """Download + load the model and index once, then flip readiness on."""
    global _MODEL_READY, _WARMUP_ERROR
    import asyncio

    from app.rag.retriever import get_shared_retriever

    loop = asyncio.get_event_loop()
    start = time.time()
    try:
        logger.info("Warmup: provisioning embedding model + loading index ...")
        await loop.run_in_executor(None, get_shared_retriever)
        # 6.2b: the first question on a new instance took 12-30 s (first Gemini call per
        # client, first content-index load, a new MCP subprocess). Done here instead,
        # inside the startup-probe window, capped so a slow extra never blocks readiness.
        try:
            await asyncio.wait_for(_warm_extras(), WARM_EXTRAS_TIMEOUT_S)
        except asyncio.TimeoutError:
            logger.warning(f"Warmup extras not finished in {WARM_EXTRAS_TIMEOUT_S:.0f}s; serving anyway")
        _MODEL_READY = True
        logger.info(f"Warmup complete in {time.time() - start:.1f}s — ready to serve.")
    except Exception as e:
        _WARMUP_ERROR = str(e)
        logger.error(f"Warmup FAILED: {e}", exc_info=True)


@app.on_event("startup")  # 60 requests per minute per IP
async def startup_event():
    """Log startup and kick off model/index warmup (non-blocking)."""
    import asyncio

    logger.info("=" * 60)
    logger.info("🏥 Viva Mama API Starting")
    logger.info("=" * 60)
    logger.info(f"Environment: {settings.env}")
    logger.info(f"LLM Model: {settings.llm_model}")
    logger.info(f"Products Source: {settings.products_source}")
    logger.info("=" * 60)
    # Warm up in the background so uvicorn binds the port immediately and the
    # startup probe can reach /readyz while the model downloads/loads.
    asyncio.create_task(_warmup_model())


@app.get("/readyz", tags=["admin"])
async def readyz():
    """Readiness probe for Cloud Run startup/traffic gating.

    Returns 200 only after the embedding model and FAISS index are loaded.
    Returns 503 while still warming up, or 500 if warmup failed (so the
    orchestrator restarts the instance rather than serving broken).
    """
    if _MODEL_READY:
        return {"status": "ready"}
    if _WARMUP_ERROR:
        return JSONResponse(
            {"status": "error", "detail": _WARMUP_ERROR},
            status_code=500,
        )
    return JSONResponse({"status": "loading"}, status_code=503)


@app.on_event("shutdown")
async def shutdown_event():
    """Log application shutdown"""
    from app.chains.mcp_session import shared_mcp

    await shared_mcp.close()
    logger.info("=" * 60)
    logger.info("🏥 Viva Mama API Shutting Down")
    logger.info("=" * 60)


@app.get("/admin/health", tags=["admin"])
@limiter.limit("120/minute")
async def health(request: Request):
    """
    Enhanced health check endpoint.

    Checks:
    - Application status
    - Redis connection (fallback mode)
    - MongoDB connection
    """
    mem = get_memory()

    mongodb_status = "ok"
    try:
        from app.mcp.db_connection import check_database_health

        db_health = check_database_health()
        mongodb_status = "ok" if db_health.get("connected") else "error"
    except Exception as e:
        logger.error(f"MongoDB health check failed: {str(e)}")
        mongodb_status = "error"

    checks = {
        "app": "ok",
        "redis_fallback": mem.using_fallback,
        "redis_status": "fallback" if mem.using_fallback else "connected",
        "ttl_seconds": mem.ttl_seconds,
        "mongodb_status": mongodb_status,
    }

    # Return 503 if critical services are down
    status_code = 200 if mongodb_status == "ok" else 503

    return JSONResponse(
        {"status": "ok" if status_code == 200 else "degraded", "checks": checks},
        status_code=status_code,
    )


@app.post("/v1/chat", response_model=ChatResponse, tags=["chat"])
@limiter.limit("60/minute")
async def chat_endpoint(req: ChatRequest, request: Request, ok: bool = Depends(require_api_key)):
    """
    Main chat endpoint with personalization support.

    - Accepts a query and optional user_id for personalization
    - Returns structured chat response with metadata
    - Includes request tracking and error handling

    Args:
        req: Chat request with query, user_id, and session_id
        request: FastAPI request object for metadata
        ok: Authentication dependency

    Returns:
        ChatResponse with answer, intent, and metadata
    """
    request_id = str(uuid.uuid4())

    _check_attachment_scope(req)
    logger.info(
        f"[{request_id}] Chat request: "
        f"user_id={req.user_id}, "
        f"session_id={req.session_id}, "
        f"query_length={len(req.query or '')}, "
        f"attachments={len(req.attachments)}"
        + (f" kinds={','.join(a.kind for a in req.attachments)}" if req.attachments else "")
    )

    start = time.time()
    try:
        result = await chat_once(
            req.query or "",
            user_id=req.user_id,
            session_id=req.session_id,
            model=settings.llm_model,
            attachments=req.attachments or None,
            lang=req.lang,
            allowed_contents=[c.model_dump() for c in req.allowed_contents],
            history_missing=list(req.history_missing),
        )

        elapsed = time.time() - start
        # print(result)
        logger.info(
            f"[{request_id}] Success: "
            f"intent={result.intent}, "
            f"used_rag={result.used_rag}, "
            f"latency={elapsed:.3f}s"
        )

        resp = ChatResponse(
            session_id=result.session_id,
            answer=result.answer,
            intent=result.intent,
            used_rag=result.used_rag,
            rag_best_score=result.rag_best_score,
            products=getattr(result, "products", []),
            suggested_experts=getattr(result, "suggested_experts", []),
            suggested_contents=getattr(result, "suggested_contents", []),
            suggest_counsellor=bool(getattr(result, "suggest_counsellor", False)),
            suggest_history=bool(getattr(result, "suggest_history", False)),
            proposed_logs=getattr(result, "proposed_logs", []),
            screening_result=getattr(result, "screening_result", None),
            escalation_banner=result.escalation_banner or None,
            latency_seconds=round(elapsed, 3),
            timing_ms={
                k: round(float(v), 1) for k, v in (getattr(result, "timing", None) or {}).items()
            }
            or None,
            request_id=request_id,
            # The prompt carries her profile and context: only for local debugging.
            final_prompt=getattr(result, "final_prompt", None) if settings.is_development else None,
            attachment=getattr(result, "attachment", None),
            quota_refund=bool(getattr(result, "quota_refund", False)),
        )

        return resp

    except Exception as e:
        elapsed = time.time() - start

        logger.error(f"[{request_id}] Error: {str(e)}, latency={elapsed:.3f}s", exc_info=True)

        raise HTTPException(
            status_code=500,
            detail="An error occurred processing your request. Please try again or contact support.",
        )


@app.post("/v1/chat/username", response_model=ChatNameDetectorResponse, tags=["chat"])
@limiter.limit("30/minute")
async def chat_once_name_detector_endpoint(
    req: ChatNameDetectorRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """
    Name detection endpoint.

    Detects if user's message contains their name for personalization.

    Args:
        req: Name detector request with user's response
        request: FastAPI request object
        ok: Authentication dependency

    Returns:
        ChatNameDetectorResponse with detected name info
    """
    request_id = str(uuid.uuid4())

    logger.info(f"[{request_id}] Name detection request")

    start = time.time()
    try:
        result = chat_once_name_detector(req.response)

        elapsed = time.time() - start

        raw = result.get("answer", "")
        logger.debug(f"[{request_id}] Raw LLM response: {raw[:100]}")  # (6)

        clean = raw.strip()

        if clean.startswith("```"):
            clean = clean.strip("`").strip()

        parsed = json.loads(clean)

        logger.info(
            f"[{request_id}] Name detection result: "
            f"has_name={parsed.get('has_name')}, "
            f"latency={elapsed:.3f}s"
        )

        resp = ChatNameDetectorResponse(
            detected_name=parsed.get("name"),
            has_name=parsed.get("has_name"),
            ask_back=parsed.get("ask_back"),
        )

        return resp

    except Exception as e:
        elapsed = time.time() - start

        logger.error(
            f"[{request_id}] Name detection error: {str(e)}, latency={elapsed:.3f}s", exc_info=True
        )

        raise HTTPException(status_code=500, detail="An error occurred processing your request.")


class SpeechTextRequest(BaseModel):
    """A Hinglish reply to be read aloud."""

    text: str = Field(..., min_length=1, max_length=10000)


class SpeechTextResponse(BaseModel):
    request_id: str
    text: str


@app.post("/v1/speech/transliterate", response_model=SpeechTextResponse, tags=["speech"])
@limiter.limit("60/minute")
async def speech_transliterate_endpoint(
    req: SpeechTextRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """Devanagari copy of a Hinglish reply, for the phone's Hindi voice."""
    request_id = str(uuid.uuid4())
    start = time.time()
    try:
        text = await transliterate_to_devanagari(req.text)
    except TransliterationError as e:
        # The reason names a check, never the reply: it is about her health.
        logger.warning(f"[{request_id}] Transliteration rejected: {e}")
        raise HTTPException(status_code=502, detail="TRANSLITERATION_FAILED")
    except Exception as e:
        logger.error(f"[{request_id}] Transliteration error: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="An error occurred processing your request.")
    logger.info(
        f"[{request_id}] Transliterated chars={len(req.text)} latency={time.time() - start:.3f}s"
    )
    return SpeechTextResponse(request_id=request_id, text=text)


class SpeechSynthesizeRequest(BaseModel):
    """A reply already cleaned for speech by the app, or a voice sample."""

    text: Optional[str] = Field(None, min_length=1, max_length=sarvam.MAX_TEXT_CHARS)
    sample: bool = Field(False, description="Speak the fixed sample line instead of text")
    language: Literal["hi-IN", "en-IN"]
    voice: Literal[sarvam.VOICES] = sarvam.DEFAULT_VOICE  # type: ignore[valid-type]
    pace: Literal["slow", "normal", "fast"] = "normal"
    user_id: str = Field(..., min_length=1, max_length=64)


class SpeechSynthesizeResponse(BaseModel):
    request_id: str
    audio_base64: str
    mime_type: str = "audio/mpeg"
    cached: bool


@app.post("/v1/speech/synthesize", response_model=SpeechSynthesizeResponse, tags=["speech"])
@limiter.limit("60/minute")
async def speech_synthesize_endpoint(
    req: SpeechSynthesizeRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """MP3 of a reply in her chosen natural voice (BUG-005). 503 means: use the phone voice."""
    request_id = str(uuid.uuid4())
    start = time.time()
    text = sarvam.SAMPLE_TEXT[req.language] if req.sample else req.text
    if not text:
        raise HTTPException(status_code=422, detail="TEXT_REQUIRED")
    try:
        audio, cached = await sarvam.synthesize(text, req.language, req.voice, req.pace, req.user_id)
    except sarvam.SpeechLimitReached:
        logger.info(f"[{request_id}] TTS daily limit reached user_id={req.user_id}")
        raise HTTPException(status_code=429, detail="TTS_DAILY_LIMIT")
    except sarvam.SpeechUnavailable as e:
        logger.warning(f"[{request_id}] TTS unavailable: {e}")
        raise HTTPException(status_code=503, detail="TTS_UNAVAILABLE")
    logger.info(
        f"[{request_id}] TTS chars={len(text)} voice={req.voice} lang={req.language} "
        f"cached={cached} bytes={len(audio)} latency={time.time() - start:.3f}s"
    )
    return SpeechSynthesizeResponse(
        request_id=request_id, audio_base64=base64.b64encode(audio).decode("ascii"), cached=cached
    )


@app.post("/v1/records/analyze", response_model=RecordAnalyzeResponse, tags=["records"])
@limiter.limit("60/minute")
async def records_analyze_endpoint(
    req: RecordAnalyzeRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """
    Read one saved health record (1 PDF or up to 5 photos) and summarise it.

    Always answers 200 with a verdict: ANALYZED (store the summary), ERROR (may be
    retried) or a refusal (the core API deletes the files). Never describes a
    refused file.
    """
    request_id = str(uuid.uuid4())
    _check_record_scope(req)
    logger.info(
        f"[{request_id}] Record analyze: user_id={req.user_id} category={req.category} "
        f"subject={req.subject.type} files={len(req.files)}"
    )
    try:
        return await analyze_record(req, request_id)
    except Exception as e:
        logger.error(f"[{request_id}] Record analyze error: {type(e).__name__}", exc_info=True)
        raise HTTPException(status_code=500, detail="An error occurred processing your request.")


@app.post("/v1/records/summary", response_model=HealthSummaryResponse, tags=["records"])
@limiter.limit("30/minute")
async def records_summary_endpoint(
    req: HealthSummaryRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """Her overall health summary from the stored per-record summaries."""
    request_id = str(uuid.uuid4())
    logger.info(
        f"[{request_id}] Health summary: user_id={req.user_id} records={len(req.records)} "
        f"vitals={len(req.vitals)} lang={req.lang}"
    )
    try:
        content, share_text = await build_health_summary(req, request_id)
    except SummaryError as e:
        logger.warning(f"[{request_id}] Health summary failed: {e}")
        raise HTTPException(status_code=502, detail="SUMMARY_FAILED")
    except Exception as e:
        logger.error(f"[{request_id}] Health summary error: {type(e).__name__}", exc_info=True)
        raise HTTPException(status_code=500, detail="An error occurred processing your request.")
    return HealthSummaryResponse(request_id=request_id, content=content, share_text=share_text)


@app.post("/v1/contents/draft", response_model=ContentDraftResponse, tags=["contents"])
@limiter.limit("30/minute")
async def contents_draft_endpoint(
    req: ContentDraftRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """Draft a content item's search profile. An admin approves it before it is used."""
    request_id = str(uuid.uuid4())
    logger.info(
        f"[{request_id}] Content draft: content={req.content_id} chars={len(req.text)} "
        f"videos={len(req.video_urls)}"
    )
    try:
        return await draft_content(req, request_id)
    except DraftError as e:
        logger.warning(f"[{request_id}] Content draft failed: {e}")
        raise HTTPException(status_code=502, detail="DRAFT_FAILED")
    except Exception as e:
        logger.error(f"[{request_id}] Content draft error: {type(e).__name__}", exc_info=True)
        raise HTTPException(status_code=500, detail="An error occurred processing your request.")


def _embeddings():
    from app.rag.retriever import get_shared_retriever

    return get_shared_retriever().get_embeddings()


@app.post("/v1/contents/reindex", response_model=ContentReindexResponse, tags=["contents"])
@limiter.limit("60/minute")
async def contents_reindex_endpoint(
    req: ContentReindexRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """Embed approved profiles into content_vectors; remove vectors of unapproved ones."""
    request_id = str(uuid.uuid4())
    index = get_content_index()
    loop = asyncio.get_running_loop()
    try:
        embeddings = await loop.run_in_executor(None, _embeddings)
        counts = await loop.run_in_executor(
            None, lambda: reindex_contents(index.store, embeddings.embed_documents, req.content_id)
        )
        await loop.run_in_executor(None, lambda: index.refresh(force=True))
    except Exception as e:
        logger.error(f"[{request_id}] Content reindex error: {type(e).__name__}", exc_info=True)
        raise HTTPException(status_code=500, detail="REINDEX_FAILED")
    logger.info(f"[{request_id}] Content reindex: content={req.content_id or 'all'} {counts}")
    return ContentReindexResponse(**counts)


@app.post("/v1/contents/search", response_model=ContentSearchResponse, tags=["contents"])
@limiter.limit("120/minute")
async def contents_search_endpoint(
    req: ContentSearchRequest, request: Request, ok: bool = Depends(require_api_key)
):
    """Candidates for a query among the allowed contents. For testing and threshold tuning."""
    index = get_content_index()
    loop = asyncio.get_running_loop()
    allowed = {c.id: c.locked for c in req.allowed_contents}
    try:
        embeddings = await loop.run_in_executor(None, _embeddings)
        found = await loop.run_in_executor(
            None,
            lambda: index.search(
                req.query, allowed, embeddings.embed_query, req.top_k, req.threshold
            ),
        )
    except Exception as e:
        logger.error(f"Content search error: {type(e).__name__}", exc_info=True)
        raise HTTPException(status_code=500, detail="SEARCH_FAILED")
    return ContentSearchResponse(candidates=[c.to_dict() for c in found], indexed=index.size)
