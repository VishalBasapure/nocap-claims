"""Privacy by design.

- Documents are processed in memory and never written to disk or logs.
- Personal identifiers (patient name, policy/claim number, PAN, Aadhaar, phone, email) are replaced
  with tokens before calling Gemini for letter drafting, and restored locally in Python.
- Anything we keep for insights is anonymous and deduplicated by a one-way hash.
- mask_pii() is applied to logs and error strings.
"""
from __future__ import annotations

import hashlib
import re

from .schemas import CaseFacts

_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),
    (re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[Aadhaar]"),
    (re.compile(r"(?:\+91[\s-]?|\b0)?\b[6-9]\d{4}[\s-]?\d{5}\b"), "[phone]"),
]


def mask_pii(text: str) -> str:
    out = text or ""
    for pattern, repl in _PATTERNS:
        out = pattern.sub(repl, out)
    return out


def redact_facts_for_llm(facts_dict: dict) -> tuple[dict, dict[str, str]]:
    """Strip direct PII from CaseFacts dict before sending to Gemini explain().
    Returns (redacted_copy, token_map) so restore_pii() can re-hydrate the appeal letter locally."""
    redacted = dict(facts_dict)
    tokens: dict[str, str] = {}
    for field, token in (
        ("patient_name", "[PATIENT_NAME]"),
        ("policy_number", "[POLICY_NUMBER]"),
        ("claim_number", "[CLAIM_NUMBER]"),
    ):
        val = (redacted.get(field) or "").strip()
        if val:
            tokens[token] = val
            redacted[field] = token
    # Also scrub any stray email/PAN/Aadhaar/phone from free-text fields
    for text_field in ("rejection_reason_text", "condition", "insurer"):
        if isinstance(redacted.get(text_field), str):
            redacted[text_field] = mask_pii(redacted[text_field])
    return redacted, tokens


def restore_pii(text: str, token_map: dict[str, str]) -> str:
    """Restore redacted tokens locally in Python before returning the appeal letter to the user."""
    out = text or ""
    for token, original in token_map.items():
        out = out.replace(token, original)
    return out


def amount_band(x: float) -> str:
    for limit, label in [(50_000, "<50k"), (2_00_000, "50k-2L"), (5_00_000, "2L-5L"), (10_00_000, "5L-10L")]:
        if x < limit:
            return label
    return "10L+"


def case_fingerprint(facts: CaseFacts, tier: str, finding_ids: list[str]) -> str:
    """One-way anonymous hash to prevent duplicate insight counting when a user re-clicks Analyze."""
    raw = "|".join([
        facts.insurer.strip().lower(),
        facts.uin.strip().lower(),
        facts.cover_type.value,
        facts.rejection_category.value,
        tier,
        str(facts.admission_date or ""),
        str(int(facts.claim_amount)),
        ",".join(sorted(finding_ids)),
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def anonymous_record(facts: CaseFacts, tier: str, finding_ids: list[str]) -> dict:
    """The ONLY thing ever stored. No names, policy/claim numbers, dates of birth or document text."""
    return {
        "case_hash": case_fingerprint(facts, tier, finding_ids),
        "insurer": mask_pii(facts.insurer.strip())[:80],
        "uin": facts.uin.strip()[:40],
        "cover_type": facts.cover_type.value,
        "category": facts.rejection_category.value,
        "tier": tier,
        "findings": finding_ids,
        "amount_band": amount_band(facts.claim_amount),
        "admission_year": facts.admission_date.year if facts.admission_date else None,
    }
