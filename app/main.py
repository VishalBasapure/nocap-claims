"""NoCap Claims API (FastAPI). Run: uvicorn app.main:app --reload --port 8080"""
from __future__ import annotations

import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import gemini, insights
from .config import MAX_UPLOAD_BYTES, MODELS, RATE_LIMIT_PER_MIN, SUPPORTED_LANGUAGES
from .pipeline import analyze_case, extract_case
from .policy_library import list_products
from .privacy import mask_pii
from .routing import ombudsman_offices_with_maps
from .rules.irdai_rules import RULES
from .schemas import AnalyzeRequest, AnalyzeResponse, CoverType, ExtractResponse

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="NoCap Claims", version="0.2.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.mount("/samples", StaticFiles(directory=ROOT / "samples"), name="samples")

ALLOWED = {"image/png", "image/jpeg", "image/webp", "image/heic", "image/heif", "application/pdf", "text/plain"}
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(request: Request) -> None:
    if RATE_LIMIT_PER_MIN <= 0:
        return
    ip = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip() or (request.client.host if request.client else "local")
    if ip in ("testclient", "127.0.0.1", "::1", "localhost"):
        return
    now = time.monotonic()
    q = _rate_buckets[ip]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= RATE_LIMIT_PER_MIN:
        raise HTTPException(429, "Too many requests right now. Please wait a minute and try again.")
    q.append(now)


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "models": MODELS,
        "gemini_key_configured": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")),
    }


@app.get("/api/policies")
def policies():
    return list_products()


@app.get("/api/rules")
def rules():
    return {k: {**v, "effective_from": str(v["effective_from"])} for k, v in RULES.items()}


@app.get("/api/ombudsman-offices")
def ombudsman_offices():
    return ombudsman_offices_with_maps()


@app.post("/api/extract", response_model=ExtractResponse)
async def extract(request: Request, files: list[UploadFile] = File(...), cover_type: CoverType = Form(CoverType.PRIVATE),
                  consent: bool = Form(False)):
    _check_rate_limit(request)
    if not consent:
        raise HTTPException(400, "Please agree to the privacy note before uploading.")
    if not 1 <= len(files) <= 5:
        raise HTTPException(400, "Upload between 1 and 5 documents.")
    blobs = []
    for f in files:
        data = await f.read()
        if not data:
            raise HTTPException(400, f"{f.filename} is empty.")
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"{f.filename} is too large (max {MAX_UPLOAD_BYTES // 1_000_000} MB).")
        mime = (f.content_type or "").lower().split(";")[0].strip()
        if mime == "image/jpg":
            mime = "image/jpeg"
        if (f.filename or "").lower().endswith(".txt") and mime in ("", "application/octet-stream", "text/plain"):
            mime = "text/plain"
        if mime not in ALLOWED:
            raise HTTPException(415, f"{f.filename}: upload a photo (JPG/PNG/WEBP/HEIC), PDF, or .txt file.")
        if mime == "application/pdf" and not data.lstrip().startswith(b"%PDF-"):
            # Handle plain text accidentally renamed to .pdf; reject truly corrupt binary PDFs cleanly.
            if b"\x00" not in data[:4096]:
                mime = "text/plain"
            else:
                raise HTTPException(400, f"{f.filename} is corrupted or not a real PDF. Upload a valid PDF, image, or .txt file.")
        blobs.append((data, mime))
    try:
        return extract_case(blobs, cover_type)
    except gemini.GeminiUnavailable as e:
        raise HTTPException(503, f"Couldn't read the documents right now: {mask_pii(str(e))}")


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(request: Request, req: AnalyzeRequest):
    _check_rate_limit(request)
    if req.language not in SUPPORTED_LANGUAGES:
        req.language = "en"
    return analyze_case(req)


class TranslateRequest(BaseModel):
    language: str = "en"
    headline: str = ""
    summary: str = ""
    findings: list[dict] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    escalation: list[dict] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)


@app.post("/api/translate")
def translate(request: Request, req: TranslateRequest):
    _check_rate_limit(request)
    if req.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(400, "Unsupported language.")
    payload = req.model_dump(exclude={"language"})
    if req.language == "en":
        return payload
    try:
        return gemini.translate_verdict(payload, req.language)
    except gemini.GeminiUnavailable as e:
        raise HTTPException(503, mask_pii(str(e)))


class SpeakRequest(BaseModel):
    text: str
    language: str = "en"


@app.post("/api/speak")
def speak(request: Request, req: SpeakRequest):
    _check_rate_limit(request)
    text = req.text.strip()[:1200]
    if not text:
        raise HTTPException(400, "Nothing to read.")
    try:
        audio, mime = gemini.speak(text, req.language)
        return {"audio_b64": audio, "mime": mime}
    except gemini.GeminiUnavailable as e:
        raise HTTPException(503, mask_pii(str(e)))


@app.get("/api/insights")
def get_insights():
    return insights.aggregate()
