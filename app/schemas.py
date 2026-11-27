"""Typed data that flows through the pipeline: facts -> findings -> verdict."""
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class CoverType(str, Enum):
    PRIVATE = "private"          # individual / family policy bought by the user
    EMPLOYER = "employer"        # group policy from an employer
    PMJAY = "pmjay"              # Ayushman Bharat PM-JAY (different grievance route)


class Category(str, Enum):
    """Why the insurer rejected or cut the claim. Keys sort alphabetically for the Decisions API."""
    DEDUCTION = "deduction"                    # partial payout: room-rent / proportionate / non-payables
    DOCUMENTATION = "documentation"            # missing documents, late intimation
    EXCLUSION = "exclusion"                    # permanent / standard exclusion
    FRAUD = "fraud_alleged"                    # insurer alleges fraud / fake bills
    INITIAL_WAITING = "initial_waiting"        # first 30 days of a fresh policy
    MEDICAL_NECESSITY = "medical_necessity"    # "hospitalisation not required", OPD-type treatment
    NON_DISCLOSURE = "non_disclosure"          # non-disclosure / misrepresentation of PED
    OTHER = "other"                            # anything else / unreadable
    PED_WAITING = "ped_waiting"                # pre-existing-disease waiting period
    POLICY_LAPSED = "policy_lapsed"            # premium not paid / break in coverage
    SPECIFIC_WAITING = "specific_waiting"      # named-ailment waiting (cataract, hernia, knee...)


CATEGORY_DESCRIPTIONS = {
    Category.DEDUCTION: "Claim partly paid: proportionate/room-rent deduction, non-payable items, co-pay or sub-limit cut.",
    Category.DOCUMENTATION: "Rejected for missing/late documents or late intimation of hospitalisation.",
    Category.EXCLUSION: "Rejected because the treatment is a listed exclusion of the policy.",
    Category.FRAUD: "Insurer alleges fraud, fake or inflated bills, or misrepresentation with intent.",
    Category.INITIAL_WAITING: "Rejected because hospitalisation happened in the initial waiting period of a new policy.",
    Category.MEDICAL_NECESSITY: "Rejected because hospitalisation/treatment was 'not medically necessary' or could be OPD.",
    Category.NON_DISCLOSURE: "Rejected for non-disclosure or misrepresentation of a pre-existing disease or medical history.",
    Category.OTHER: "Any other reason, or the document is unreadable / not a claim decision.",
    Category.PED_WAITING: "Rejected because the pre-existing disease waiting period was not completed.",
    Category.POLICY_LAPSED: "Rejected because the policy was not active / lapsed / break in renewal.",
    Category.SPECIFIC_WAITING: "Rejected because a specific-ailment waiting period (e.g. cataract, hernia, joint replacement) was not completed.",
}


class BillItem(BaseModel):
    description: str = ""
    category: str = "other"   # room | nursing | surgeon | ot | consultant | pharmacy | consumables | implants | diagnostics | icu | other
    billed: float = 0.0
    deducted: float = 0.0     # amount the insurer did not pay for this line


class CaseFacts(BaseModel):
    """Everything the rules engine needs. Filled by Gemini extraction, then CONFIRMED/EDITED by the user."""
    cover_type: CoverType = CoverType.PRIVATE
    insurer: str = ""
    product_name: str = ""
    uin: str = ""                                   # IRDAI Unique Identification Number of the product
    patient_name: str = ""
    policy_number: str = ""
    claim_number: str = ""
    first_inception_date: Optional[date] = None     # first day of CONTINUOUS cover (incl. portability)
    current_policy_start: Optional[date] = None     # start of the policy year in which treatment happened
    sum_insured: float = 0.0
    sum_insured_enhanced_on: Optional[date] = None  # date sum insured was last increased (if any)
    sum_insured_before_enhancement: float = 0.0
    admission_date: Optional[date] = None
    discharge_date: Optional[date] = None
    is_accident: bool = False
    condition: str = ""                             # diagnosis / procedure in plain words
    ped_disclosed_at_purchase: Optional[bool] = None
    claim_amount: float = 0.0
    amount_paid: float = 0.0
    rejection_category: Category = Category.OTHER
    rejection_reason_text: str = ""
    rejection_clause_cited: str = ""
    rejection_date: Optional[date] = None
    grievance_filed_date: Optional[date] = None     # written complaint to insurer's Grievance Redressal Officer
    grievance_reply_date: Optional[date] = None
    grievance_reply_unsatisfactory: bool = True
    fraud_alleged: bool = False
    eligible_room_rent_per_day: float = 0.0
    actual_room_rent_per_day: float = 0.0
    eligible_room_category: str = ""                # e.g. "Single Private AC Room" (when cap is by category, not Rs)
    actual_room_category: str = ""                  # e.g. "Deluxe Room"
    bill_items: list[BillItem] = Field(default_factory=list)


class GateResult(BaseModel):
    category: Category = Category.OTHER
    confidence: float = 0.0
    probabilities: dict[str, float] = Field(default_factory=dict)
    is_claim_decision: Optional[float] = None       # P(document is a health-claim rejection/deduction letter)
    reason_is_specific: Optional[float] = None      # P(letter states a specific reason + clause)
    fraud_alleged: Optional[float] = None
    prompt_injection_suspected: Optional[float] = None
    needs_user_confirmation: bool = True
    source: str = "decisions_api"                   # or "extraction_fallback"


class Finding(BaseModel):
    id: str
    title: str
    status: str            # challengeable | valid | needs_info | stop | info
    strength: str = "medium"   # strong | medium | weak
    explanation: str
    amount_at_stake: float = 0.0
    rule_id: str = ""
    source_url: str = ""
    calculation: str = ""      # the exact arithmetic, so a human can check it


class EscalationStep(BaseModel):
    order: int
    title: str
    where: str
    status: str              # done | do_now | waiting | upcoming | expired | not_applicable
    opens_on: Optional[date] = None
    deadline: Optional[date] = None
    note: str = ""


class Verdict(BaseModel):
    tier: str               # strong_case | worth_checking | looks_valid | needs_human
    headline: str
    findings: list[Finding]
    escalation: list[EscalationStep]
    next_actions: list[str]
    disclaimers: list[str]


class AnalyzeRequest(BaseModel):
    facts: CaseFacts
    gate: Optional[GateResult] = None
    language: str = "en"
    draft_letter: bool = True


class ExtractResponse(BaseModel):
    facts: CaseFacts
    gate: Optional[GateResult] = None
    uncertain_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    policy: dict = Field(default_factory=dict)


class AnalyzeResponse(BaseModel):
    verdict: Verdict
    summary_en: str = ""
    summary_local: str = ""
    letter: str = ""
    letter_source: str = ""     # gemini | template
    missing_info: list[str] = Field(default_factory=list)
    policy: dict = Field(default_factory=dict)
    gro_email: str = ""
    calendar_links: list[dict] = Field(default_factory=list)
