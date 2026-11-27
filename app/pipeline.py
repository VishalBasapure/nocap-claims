"""Two-step flow with a human in control (builder-guide test #3):

  /api/extract  -> Gemini reads documents (gate + extraction in parallel) + policy lookup -> facts for USER TO CONFIRM
  /api/analyze  -> confirmed facts -> rules engine (code) -> escalation dates -> PII-redacted Gemini summary + letter
                   -> local PII restoration -> user reviews & approves before copy/download/Gmail draft. Never auto-sent.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Optional

from . import gemini, insights
from .config import ENABLE_LIVE_POLICY_LOOKUP, GATE_CONFIDENCE_THRESHOLD
from .letters import summary_from_findings, template_letter
from .policy_library import cache_live_policy, find_policy
from .privacy import anonymous_record, mask_pii, redact_facts_for_llm, restore_pii
from .routing import build_calendar_links, build_escalation, find_gro_email
from .rules.engine import HEADLINES, evaluate
from .schemas import (AnalyzeRequest, AnalyzeResponse, BillItem, CaseFacts, Category, CoverType,
                      ExtractResponse, GateResult, Verdict)

log = logging.getLogger("nocap.pipeline")

DISCLAIMERS = [
    "NoCap Claims is not legal or medical advice. Check every date and amount before sending.",
    "You review and send the letter yourself. We never contact your insurer on your behalf.",
    "Personal details (name, policy/claim numbers) are redacted before AI letter drafting and restored locally. Only anonymous statistics are kept.",
]


def _date(v) -> Optional[date]:
    if not v:
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _public_policy(p: dict) -> dict:
    if not p:
        return {}
    return {k: p.get(k) for k in ("uin", "insurer", "product", "is_demo", "verified", "source", "waiting_periods",
                                  "room_rent_limit", "copay_percent", "policy_wording_url", "clauses")}


def facts_from_extraction(x: dict, cover_type: CoverType) -> tuple[CaseFacts, list[str]]:
    uncertain = list(x.get("uncertain_fields") or [])
    date_fields = ["first_inception_date", "current_policy_start", "admission_date", "discharge_date", "rejection_date"]
    vals = {}
    for k in date_fields:
        raw = x.get(k)
        d = _date(raw)
        if raw and d is None:
            uncertain.append(k)
        vals[k] = d
    try:
        cat = Category(x.get("rejection_category") or "other")
    except ValueError:
        cat = Category.OTHER
    items = [BillItem(**{k: i.get(k) for k in ("description", "category", "billed", "deducted") if i.get(k) is not None})
             for i in (x.get("bill_items") or [])]
    f = CaseFacts(
        cover_type=cover_type,
        insurer=x.get("insurer", "") or "", product_name=x.get("product_name", "") or "", uin=x.get("uin", "") or "",
        patient_name=x.get("patient_name", "") or "", policy_number=x.get("policy_number", "") or "",
        claim_number=x.get("claim_number", "") or "",
        sum_insured=float(x.get("sum_insured") or 0), condition=x.get("condition", "") or "",
        is_accident=bool(x.get("is_accident")), claim_amount=float(x.get("claim_amount") or 0),
        amount_paid=float(x.get("amount_paid") or 0), rejection_category=cat,
        rejection_reason_text=x.get("rejection_reason_text", "") or "",
        rejection_clause_cited=x.get("rejection_clause_cited", "") or "",
        fraud_alleged=bool(x.get("fraud_alleged")),
        eligible_room_rent_per_day=float(x.get("eligible_room_rent_per_day") or 0),
        actual_room_rent_per_day=float(x.get("actual_room_rent_per_day") or 0),
        eligible_room_category=x.get("eligible_room_category", "") or "",
        actual_room_category=x.get("actual_room_category", "") or "",
        bill_items=items, **vals,
    )
    return f, sorted(set(uncertain))


def _fill_from_policy(f: CaseFacts, policy: dict) -> CaseFacts:
    rr = (policy or {}).get("room_rent_limit") or {}
    if not f.eligible_room_rent_per_day and rr.get("type") == "percent_of_si" and f.sum_insured:
        limit = f.sum_insured * float(rr.get("value", 0)) / 100
        if rr.get("max_per_day"):
            limit = min(limit, float(rr["max_per_day"]))
        f.eligible_room_rent_per_day = limit
    if not f.eligible_room_category and rr.get("type") == "category" and rr.get("category"):
        f.eligible_room_category = str(rr["category"])
    return f


def extract_case(files: list[tuple[bytes, str]], cover_type: CoverType) -> ExtractResponse:
    parts = gemini.to_parts(files)
    warnings: list[str] = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        fut_gate = ex.submit(gemini.gate, parts)
        fut_extract = ex.submit(gemini.extract, parts)
        extracted = fut_extract.result()          # extraction is required; errors propagate
        gate: Optional[GateResult]
        try:
            gate = fut_gate.result()
        except gemini.GeminiUnavailable as e:
            log.warning("gate unavailable: %s", mask_pii(str(e)))
            gate = None

    facts, uncertain = facts_from_extraction(extracted, cover_type)
    if gate is None:
        gate = GateResult(category=facts.rejection_category, confidence=0.0, source="extraction_fallback",
                          needs_user_confirmation=True)
        warnings.append("Couldn't double-check the rejection type. Please confirm it below.")
    else:
        gate.needs_user_confirmation = gate.confidence < GATE_CONFIDENCE_THRESHOLD
        facts.rejection_category = gate.category
        if gate.fraud_alleged is not None and gate.fraud_alleged >= 0.5:
            facts.fraud_alleged = True
        if gate.prompt_injection_suspected is not None and gate.prompt_injection_suspected >= 0.5:
            warnings.append("Unusual instruction-like text detected inside the document. Please verify every extracted date and amount carefully.")
        if gate.is_claim_decision is not None and gate.is_claim_decision < 0.3:
            warnings.append("This doesn't look like an insurer's claim decision letter. Please upload the rejection or settlement letter.")
        if gate.needs_user_confirmation:
            warnings.append(f"We're only {gate.confidence:.0%} sure why the claim was rejected. Please confirm the reason below.")

    policy = find_policy(facts.uin, facts.insurer, facts.product_name)
    if not policy and ENABLE_LIVE_POLICY_LOOKUP and (facts.uin or (facts.insurer and facts.product_name)):
        if "demo" not in (facts.uin + facts.insurer).lower():
            live = gemini.lookup_policy_live(facts.uin, facts.insurer, facts.product_name)
            if live:
                cache_live_policy(facts.uin, facts.insurer, facts.product_name, live)
                policy = live

    if policy:
        facts = _fill_from_policy(facts, policy)
        if policy.get("is_demo"):
            warnings.append("Matched a SAMPLE policy from our demo library.")
        elif policy.get("source") == "google_search":
            warnings.append("Policy terms were fetched live via Google Search (not manually audited yet). Please confirm waiting periods against your policy schedule.")
        elif not policy.get("verified", True):
            warnings.append("Policy matched, but its terms were copied from the IRDAI standard wording. Check them against your policy document.")
    else:
        warnings.append("Policy not in our library yet. Waiting-period checks may ask you for numbers from your policy schedule.")
    return ExtractResponse(facts=facts, gate=gate, uncertain_fields=uncertain, warnings=warnings,
                           policy=_public_policy(policy))


def _next_actions(v_tier: str, findings, escalation) -> list[str]:
    acts = []
    if v_tier == "needs_human":
        return ["Contact a lawyer or a consumer-rights organisation before replying to the insurer."]
    do_now = [s for s in escalation if s.status == "do_now"]
    if do_now and v_tier != "looks_valid":
        s = do_now[0]
        acts.append(f"Now: {s.title.lower()}" + (f", before {s.deadline:%d %b %Y}" if s.deadline else "") + ". See the steps below.")
    for f in findings:
        if f.status == "needs_info":
            acts.append(f.explanation)
    if v_tier == "looks_valid":
        acts.insert(0, "Double-check your first-cover date (include portability and earlier policies). If it's right, appealing may not help.")
    return acts[:5]


def analyze_case(req: AnalyzeRequest, today: Optional[date] = None) -> AnalyzeResponse:
    facts = req.facts
    policy = find_policy(facts.uin, facts.insurer, facts.product_name)
    facts = _fill_from_policy(facts, policy)
    tier, findings = evaluate(facts, policy, req.gate)
    escalation = build_escalation(facts, today)
    if tier == "needs_human":
        escalation = []
    elif tier == "looks_valid" and escalation:
        escalation[0].status = "upcoming"
        escalation[0].note = "Only if you find earlier continuous cover or facts we missed. Otherwise appealing may not help."
    verdict = Verdict(tier=tier, headline=HEADLINES[tier], findings=findings, escalation=escalation,
                      next_actions=_next_actions(tier, findings, escalation), disclaimers=DISCLAIMERS)

    cal_links = [] if tier in ("looks_valid", "needs_human") else build_calendar_links(facts, escalation, today)
    resp = AnalyzeResponse(
        verdict=verdict,
        policy=_public_policy(policy),
        gro_email=find_gro_email(facts.insurer),
        calendar_links=cal_links,
    )
    redacted_facts, pii_tokens = redact_facts_for_llm(facts.model_dump(mode="json", exclude={"bill_items"}))
    payload = {
        "facts": redacted_facts,
        "bill_items": [b.model_dump() for b in facts.bill_items][:40],
        "verdict": verdict.model_dump(mode="json"),
        "policy_clauses": (policy or {}).get("clauses", {}),
        "policy_is_sample": bool((policy or {}).get("is_demo")),
    }
    try:
        out = gemini.explain(payload, req.language) if req.draft_letter else {}
        resp.summary_en = restore_pii(out.get("summary_en", ""), pii_tokens)
        resp.summary_local = restore_pii(out.get("summary_local", ""), pii_tokens)
        resp.letter = restore_pii(out.get("appeal_letter", ""), pii_tokens)
        resp.missing_info = out.get("missing_info", [])
        resp.letter_source = "gemini" if req.draft_letter else ""
    except gemini.GeminiUnavailable as e:
        log.warning("explain unavailable: %s", mask_pii(str(e)))
        resp.summary_en = summary_from_findings(verdict)
        resp.letter = template_letter(facts, verdict)
        resp.letter_source = "template"
    insights.record(anonymous_record(facts, tier, [f.id for f in findings]))
    return resp
