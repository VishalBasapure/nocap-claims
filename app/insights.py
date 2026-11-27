"""Anonymous case statistics: the data moat ('IRDAI doesn't know why claims are rejected. We will.').
Deduplicated by anonymous case_hash. In memory by default; Firestore when NOCAP_USE_FIRESTORE=1."""
from __future__ import annotations

import logging
from collections import Counter, defaultdict
from datetime import datetime, timezone

from .config import USE_FIRESTORE

log = logging.getLogger("nocap.insights")
_memory: dict[str, dict] = {}
_db = None
if USE_FIRESTORE:
    try:
        from google.cloud import firestore  # type: ignore
        _db = firestore.Client()
    except Exception as e:  # pragma: no cover
        log.warning("Firestore unavailable, using memory: %s", e)


def record(rec: dict) -> None:
    rec = {**rec, "at": datetime.now(timezone.utc).isoformat()}
    doc_id = rec.get("case_hash") or rec["at"]
    if _db is not None:
        try:
            # Upsert by case_hash so re-clicking Analyze doesn't inflate numbers.
            _db.collection("cases").document(doc_id).set(rec)
            return
        except Exception as e:  # pragma: no cover
            log.warning("Firestore write failed: %s", e)
    _memory[doc_id] = rec


def _all() -> list[dict]:
    if _db is not None:
        try:
            return [d.to_dict() for d in _db.collection("cases").limit(5000).stream()]
        except Exception as e:  # pragma: no cover
            log.warning("Firestore read failed: %s", e)
    return list(_memory.values())


def aggregate() -> dict:
    rows = _all()
    by_insurer: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        by_insurer[r.get("insurer") or "Unknown"][r.get("category", "other")] += 1
    challengeable = sum(1 for r in rows if r.get("tier") in ("strong_case", "worth_checking"))
    return {
        "cases": len(rows),
        "share_challengeable": round(challengeable / len(rows), 2) if rows else None,
        "by_category": dict(Counter(r.get("category", "other") for r in rows)),
        "by_tier": dict(Counter(r.get("tier") for r in rows)),
        "top_findings": dict(Counter(f for r in rows for f in r.get("findings", [])).most_common(8)),
        "by_insurer": {k: dict(v) for k, v in by_insurer.items()},
    }
