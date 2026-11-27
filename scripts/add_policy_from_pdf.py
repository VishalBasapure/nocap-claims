"""Draft a policy-library entry from an insurer's public policy-wording PDF, for HUMAN REVIEW.

Usage:
  python scripts/add_policy_from_pdf.py path/to/policy_wording.pdf --url https://insurer.com/wording.pdf
Prints a JSON entry. Check every number against the PDF, set "verified": true, then paste it into
data/policies.json -> "products". Never add an entry you haven't checked.
"""
import argparse
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import MODELS  # noqa: E402
from app.gemini import client  # noqa: E402

SCHEMA = {
    "type": "object",
    "properties": {
        "uin": {"type": "string"}, "insurer": {"type": "string"}, "product": {"type": "string"},
        "initial_days": {"type": "number"}, "ped_months": {"type": "number"},
        "specific_months": {"type": "number"},
        "specific_conditions": {"type": "array", "items": {"type": "string"},
                                "description": "Short lowercase keywords for each listed condition, e.g. 'cataract', 'hernia', 'joint replacement'"},
        "accident_exempt": {"type": "boolean"},
        "room_rent_percent_of_si": {"type": "number"}, "room_rent_max_per_day": {"type": "number"},
        "copay_percent": {"type": "number"}, "intimation_days": {"type": "number"},
        "proportionate_exempt": {"type": "array", "items": {"type": "string", "enum": ["pharmacy", "consumables", "implants", "diagnostics", "icu"]}},
        "clauses": {"type": "object", "properties": {k: {"type": "string"} for k in
                    ["initial_waiting", "ped_waiting", "specific_waiting", "moratorium", "non_disclosure", "proportionate_deduction", "room_rent", "copay", "grievance"]}},
    },
    "required": ["uin", "insurer", "product", "clauses"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--url", default="")
    a = ap.parse_args()
    data = base64.b64encode(Path(a.pdf).read_bytes()).decode()
    resp = client().interactions.create(
        model=MODELS["reason"],
        system_instruction=("Extract health-insurance policy terms exactly as written. Quote clause numbers. "
                            "Use 0 or '' when the document doesn't state a value. Never guess."),
        input=[{"type": "document", "data": data, "mime_type": "application/pdf"},
               {"type": "text", "text": "Extract the policy parameters."}],
        response_format={"type": "text", "mime_type": "application/json", "schema": SCHEMA},
        generation_config={"thinking_level": "high"},
    )
    x = json.loads(resp.output_text)
    entry = {
        "uin": x["uin"], "insurer": x["insurer"], "product": x["product"], "is_demo": False,
        "verified": False, "verified_note": "Drafted by Gemini from the PDF; a human must check every value.",
        "policy_wording_url": a.url,
        "waiting_periods": {"initial_days": x.get("initial_days") or 30, "ped_months": x.get("ped_months") or None,
                            "specific": {k: x.get("specific_months") or 24 for k in x.get("specific_conditions", [])},
                            "accident_exempt": x.get("accident_exempt", True)},
        "room_rent_limit": {"type": "percent_of_si", "value": x.get("room_rent_percent_of_si") or None,
                            "max_per_day": x.get("room_rent_max_per_day") or None},
        "copay_percent": x.get("copay_percent") or 0,
        "proportionate_exempt": x.get("proportionate_exempt") or [],
        "intimation_days": x.get("intimation_days") or None,
        "clauses": x.get("clauses", {}),
    }
    print(json.dumps(entry, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
