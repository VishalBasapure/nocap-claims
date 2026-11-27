"""Central configuration. Every teammate imports model IDs from here (builder-guide advice)."""
from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv() -> None:
    """Load key=value pairs from project .env without overriding real environment variables."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.is_file():
        return
    try:
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except OSError:
        pass


_load_dotenv()

MODELS = {
    # Calibrated routing / gating (Decisions API, v1beta, zero output tokens)
    "gate": os.getenv("NOCAP_MODEL_GATE", "gemini-decision-1"),
    # Fast multimodal extraction from photos / PDFs
    "extract": os.getenv("NOCAP_MODEL_EXTRACT", "gemini-4-hydrogen"),
    # Reasoning + appeal-letter drafting
    "reason": os.getenv("NOCAP_MODEL_REASON", "gemini-4-neon"),
    # Ultra-fast sub-second UI / findings translation
    "translate": os.getenv("NOCAP_MODEL_TRANSLATE", "gemini-3.5-flash-lite"),
    # Spoken verdict (Kannada / Hindi / English)
    "tts": os.getenv("NOCAP_MODEL_TTS", "gemini-3.8-flash-tts"),
}

# Thinking levels. Never pass "minimal" to Neon/Hydrogen (they reject it).
# Never pass temperature / top_p / top_k to Gemini 4 models (builder guide).
THINKING = {
    "extract": os.getenv("NOCAP_THINK_EXTRACT", "medium"),
    "reason": os.getenv("NOCAP_THINK_REASON", "high"),
}

# Below this Decisions-API confidence, the user must confirm the rejection category.
GATE_CONFIDENCE_THRESHOLD = float(os.getenv("NOCAP_GATE_THRESHOLD", "0.75"))

# Ombudsman cap (Insurance Ombudsman Rules, 2017): complaints up to Rs 50 lakh.
OMBUDSMAN_CAP_INR = 50_00_000

# Optional anonymous case statistics in Firestore (set NOCAP_USE_FIRESTORE=1 on Cloud Run).
USE_FIRESTORE = os.getenv("NOCAP_USE_FIRESTORE", "0") == "1"

# Enable live Google Search grounded policy lookup when a UIN/plan isn't in data/policies.json.
ENABLE_LIVE_POLICY_LOOKUP = os.getenv("NOCAP_LIVE_POLICY_LOOKUP", "1") == "1"

# Per-IP rate limit for Gemini-backed endpoints (requests per minute).
RATE_LIMIT_PER_MIN = int(os.getenv("NOCAP_RATE_LIMIT_PER_MIN", "30"))

MAX_UPLOAD_BYTES = int(os.getenv("NOCAP_MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
SUPPORTED_LANGUAGES = {"en": "English", "kn": "Kannada", "hi": "Hindi"}
