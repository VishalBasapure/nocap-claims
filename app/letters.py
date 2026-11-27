"""Deterministic fallback text, used only when Gemini is unreachable. Labelled 'template' in the UI.
This is product logic built from the engine's findings, not a mocked model response."""
from __future__ import annotations

from datetime import date

from .schemas import CaseFacts, Verdict


def summary_from_findings(v: Verdict) -> str:
    top = [f for f in v.findings if f.status in ("challengeable", "stop", "valid")][:2] or v.findings[:2]
    parts = [f"{f.title}: {f.explanation}" for f in top]
    return " ".join(parts)[:600]


def template_letter(facts: CaseFacts, v: Verdict) -> str:
    if v.tier in ("looks_valid", "needs_human"):
        return ""
    points = [f for f in v.findings if f.status in ("challengeable", "needs_info")]
    lines = [
        f"Date: {date.today():%d %B %Y}",
        "",
        "To,",
        f"The Grievance Redressal Officer, {facts.insurer or '[Insurer name]'}",
        "",
        f"Subject: Request to review claim decision - Policy {facts.policy_number or '[policy number]'}, "
        f"Claim {facts.claim_number or '[claim number]'}",
        "",
        "Dear Sir/Madam,",
        "",
        f"I write about the decision on the above claim for {facts.patient_name or '[patient name]'}"
        + (f" (admitted on {facts.admission_date:%d %B %Y})" if facts.admission_date else "")
        + (f", communicated on {facts.rejection_date:%d %B %Y}" if facts.rejection_date else "") + ".",
        f"The stated reason was: \"{facts.rejection_reason_text or '[reason in the letter]'}\".",
        "",
        "I request a review for the following reasons:",
    ]
    for i, f in enumerate(points, 1):
        lines.append(f"{i}. {f.title}. {f.explanation}" + (f" ({f.calculation})" if f.calculation else ""))
        if f.source_url:
            lines.append(f"   Reference: {f.source_url}")
    lines += [
        "",
        "Please reverse the decision and settle the claim as per the policy terms, or share in writing the exact "
        "policy clause and the evidence relied upon for each deduction or rejection.",
        "If this is not resolved within 30 days, I will approach the Insurance Ombudsman under the Insurance "
        "Ombudsman Rules, 2017.",
        "",
        "Yours faithfully,",
        "[Name]",
        "[Address] | [Phone] | [Email]",
    ]
    return "\n".join(lines)
