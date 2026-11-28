"""Evaluate the rules engine on REAL Insurance Ombudsman awards (public PDFs at cioins.co.in).

Each award states the insurer's rejection reason, the facts, and whether the complaint was allowed.
We ask Gemini to extract the case facts + the real outcome, run OUR engine on the facts only,
and compare: engine says challengeable (strong_case/worth_checking) vs award "allowed" (policyholder won).

Usage:
  1. Download award PDFs, e.g. https://www.cioins.co.in/AwardsMonthwise/Apr2021/Health_individual%20April%202021.pdf
     (one PDF holds many awards). Put them in ./awards/
  2. python scripts/ombudsman_eval.py awards/*.pdf --max 40
Output: per-case table + agreement %, written to eval_results.json (no personal names kept).
Pitch line if it holds up: "We tested NoCap on N real Ombudsman awards; it agreed with the Ombudsman in X% of cases."
"""
import argparse
import base64
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import MODELS  # noqa: E402
from app.gemini import client  # noqa: E402
from app.pipeline import facts_from_extraction  # noqa: E402
from app.policy_library import find_policy  # noqa: E402
from app.rules.engine import evaluate  # noqa: E402
from app.schemas import Category, CoverType  # noqa: E402

CASE = {
    "type": "object",
    "properties": {
        "award_no": {"type": "string"},
        "insurer": {"type": "string"}, "product_name": {"type": "string"}, "uin": {"type": "string"},
        "first_inception_date": {"type": "string"}, "current_policy_start": {"type": "string"},
        "admission_date": {"type": "string"}, "condition": {"type": "string"}, "is_accident": {"type": "boolean"},
        "claim_amount": {"type": "number"}, "amount_paid": {"type": "number"},
        "rejection_category": {"type": "string", "enum": [c.value for c in Category]},
        "rejection_reason_text": {"type": "string"}, "rejection_clause_cited": {"type": "string"},
        "eligible_room_rent_per_day": {"type": "number"}, "actual_room_rent_per_day": {"type": "number"},
        "ped_disclosed_at_purchase": {"type": "string", "enum": ["yes", "no", "unknown"]},
        "complaint_allowed": {"type": "string", "enum": ["allowed", "partly_allowed", "dismissed", "other"]},
    },
    "required": ["award_no", "rejection_category", "complaint_allowed"],
}
SCHEMA = {"type": "object", "properties": {"cases": {"type": "array", "items": CASE}}, "required": ["cases"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args()
    rows = []
    pdf_paths = []
    for pat in a.pdfs:
        matches = sorted(glob.glob(pat))
        pdf_paths.extend(matches if matches else [pat])
    for pdf in pdf_paths:
        data = base64.b64encode(Path(pdf).read_bytes()).decode()
        resp = client().interactions.create(
            model=MODELS["reason"],
            system_instruction=("These are Indian Insurance Ombudsman awards about health claims. For each award, extract the facts "
                                "AS THEY STOOD BEFORE THE HEARING and the final outcome. Dates as YYYY-MM-DD or ''. "
                                "Do not include any person's name."),
            input=[{"type": "document", "data": data, "mime_type": "application/pdf"},
                   {"type": "text", "text": f"Extract up to {a.max} health-claim awards."}],
            response_format={"type": "text", "mime_type": "application/json", "schema": SCHEMA},
            generation_config={"thinking_level": "high"},
        )
        for c in json.loads(resp.output_text)["cases"][: a.max]:
            outcome = c.pop("complaint_allowed")
            ped = c.pop("ped_disclosed_at_purchase", "unknown")
            facts, _ = facts_from_extraction({**c, "bill_items": [], "uncertain_fields": []}, CoverType.PRIVATE)
            facts.ped_disclosed_at_purchase = {"yes": True, "no": False}.get(ped)
            tier, findings = evaluate(facts, find_policy(facts.uin, facts.insurer, facts.product_name))
            engine_says_challenge = tier in ("strong_case", "worth_checking")
            real_won = outcome in ("allowed", "partly_allowed")
            rows.append({"award": c.get("award_no"), "category": facts.rejection_category.value, "tier": tier,
                         "ombudsman": outcome, "agree": engine_says_challenge == real_won if outcome != "other" else None,
                         "findings": [f.id for f in findings]})
    scored = [r for r in rows if r["agree"] is not None]
    agree = sum(r["agree"] for r in scored)
    for r in rows:
        print(f'{r["award"]:<28} {r["category"]:<18} {r["tier"]:<15} {r["ombudsman"]:<15} {"OK" if r["agree"] else ("--" if r["agree"] is None else "MISS")}')
    if scored:
        print(f"\nAgreement with the Ombudsman: {agree}/{len(scored)} = {agree / len(scored):.0%}")
    Path("eval_results.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
