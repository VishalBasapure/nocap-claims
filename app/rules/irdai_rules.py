"""Curated IRDAI / Ombudsman / Indian precedent rules. Every rule carries its source and effective date.

`verified=True` means the team found the rule in a public source during research (27 Nov 2026).
The engine never cites a rule that is not in this file.
"""
from datetime import date

MASTER_CIRCULAR = "IRDAI Master Circular on Health Insurance, IRDAI/HLT/CIR/PRO/84/5/2024 (29 May 2024)"

RULES = {
    "PED_WAITING_MAX_36M": {
        "title": "Pre-existing disease waiting period is capped at 36 months",
        "text": ("Waiting period for pre-existing diseases disclosed by the insured shall be maximum up to "
                 "36 months of continuous coverage (reduced from 48 months)."),
        "effective_from": date(2024, 4, 1),
        "applies_to": "New and renewed policies from 1 April 2024",
        "source_url": "https://policyholder.gov.in/web/guest/health-dept",
        "verified": True,
    },
    "SPECIFIC_WAITING_MAX_36M": {
        "title": "No waiting period may exceed 36 months",
        "text": "Maximum waiting period under a health insurance policy shall not be more than 36 months.",
        "effective_from": date(2024, 4, 1),
        "applies_to": "Health policies under IRDAI (Insurance Products) Regulations 2024",
        "source_url": "https://irdai.gov.in/health-dept",
        "verified": True,
    },
    "MORATORIUM_60M": {
        "title": "5-year moratorium: no rejection for non-disclosure after 60 months",
        "text": ("After 60 continuous months of coverage (including portability/migration), the insurer cannot "
                 "contest the policy or reject a claim for non-disclosure or misrepresentation, except fraud. "
                 "For an increased sum insured, the 60 months run from the enhancement date, on the enhanced part only. "
                 "(Before 1 April 2024, the moratorium period was 96 months / 8 years.)"),
        "effective_from": date(2024, 4, 1),
        "applies_to": "Reduced from 8 years to 5 years from 1 April 2024",
        "source_url": "https://www.axismaxlife.com/blog/health-insurance/moratorium-period-in-health-insurance",
        "verified": True,
    },
    "CAUSAL_NEXUS_PED": {
        "title": "Undisclosed illness must be linked to the claim (causal nexus)",
        "text": ("Even before the moratorium period ends, Indian courts and Insurance Ombudsmen hold that non-disclosure "
                 "of a pre-existing condition with no medical/causal nexus to the hospitalised illness or procedure "
                 "(e.g., Sulbha Prakash Motegaonkar v. LIC, Supreme Court) cannot justify repudiating the claim."),
        "effective_from": date(2015, 10, 5),
        "applies_to": "All health & life insurance repudiations for non-disclosure",
        "source_url": "https://indiankanoon.org/doc/194024020/",
        "verified": True,
    },
    "PROPORTIONATE_DEDUCTION_AME": {
        "title": "Proportionate deduction only on 'associated medical expenses'",
        "text": ("When a higher room than eligible is chosen, insurers may deduct proportionately only on defined "
                 "associated medical expenses. Pharmacy and consumables, implants and medical devices, and "
                 "diagnostics may NOT be included. No proportionate deduction on ICU charges."),
        "effective_from": date(2021, 4, 1),   # new products from 1 Oct 2020; existing products by 1 Apr 2021
        "applies_to": "Products filed on/after 1 Oct 2020; existing products had to comply by 1 Apr 2021",
        "source_url": "https://taxguru.in/?p=725992",
        "verified": True,
    },
    "REASONABLE_CUSTOMARY_JUSTIFICATION": {
        "title": "Arbitrary 'Reasonable & Customary' cuts require local-hospital proof",
        "text": ("When room-rent limits are not exceeded, insurers cannot arbitrarily slash doctor, surgeon or OT "
                 "fees as 'reasonable and customary' without providing verifiable comparative rates from "
                 "hospitals of the same category in the same geographical area."),
        "effective_from": date(2020, 10, 1),
        "applies_to": "All health insurance claim deductions",
        "source_url": "https://policyholder.gov.in/web/guest/health-dept",
        "verified": True,
    },
    "SPECIFIC_REASON_REQUIRED": {
        "title": "Insurer must give specific reasons with reference to policy terms",
        "text": ("Insurers are mandated to communicate specific reasons for rejection with reference to policy "
                 "terms, and repudiation needs approval of a designated committee."),
        "effective_from": date(2024, 5, 29),
        "applies_to": "All health claims",
        "source_url": "https://taxguru.in/?p=1035064",
        "verified": True,
    },
    "CASHLESS_TIMELINES": {
        "title": "Cashless: decide in 1 hour, final authorisation within 3 hours of discharge request",
        "text": ("Insurers must decide cashless authorisation requests within one hour and grant final "
                 "authorisation within three hours of the hospital's discharge request."),
        "effective_from": date(2024, 7, 31),
        "applies_to": "All health insurers",
        "source_url": "https://www.businesstoday.in/personal-finance/insurance/story/health-insurance-irdai-sets-3-hour-time-limit-for-insurers-to-clear-cashless-claims-details-here-431354-2024-05-29",
        "verified": True,
    },
    "GRO_30_DAYS": {
        "title": "Complain to the insurer first; it should reply within 30 days",
        "text": ("File a written complaint with the insurer's Grievance Redressal Officer (and a ticket on "
                 "IRDAI's Bima Bharosa portal). If there is no reply in 30 days or the reply is unsatisfactory, escalate."),
        "effective_from": date(2017, 4, 25),
        "applies_to": "Private and group policies",
        "source_url": "https://joinditto.in/articles/health-insurance/insurance-ombudsman",
        "verified": True,
    },
    "OMBUDSMAN_RULE_14": {
        "title": "Insurance Ombudsman (Rule 14): when you can file",
        "text": ("No complaint lies unless the insurer rejected the complaint, did not reply within one month, or "
                 "the reply is unsatisfactory; and it must be filed within one year. Free; awards up to Rs 50 lakh."),
        "effective_from": date(2017, 4, 25),
        "applies_to": "Insurance Ombudsman Rules, 2017 (as amended)",
        "source_url": "https://cioins.co.in/notification/Terms%20and%20Conditions.pdf",
        "verified": True,
    },
    "PMJAY_CGRMS": {
        "title": "PM-JAY has no pre-existing disease waiting period and uses CGRMS",
        "text": ("Ayushman Bharat PM-JAY covers pre-existing conditions from day one under listed Health Benefit "
                 "Packages (HBP). Grievances go to CGRMS (District/State/National committees), not the Insurance "
                 "Ombudsman. Helpline 14555."),
        "effective_from": date(2021, 12, 1),
        "applies_to": "AB PM-JAY beneficiaries",
        "source_url": "https://nha.gov.in/img/resources/OM-Grievance-Redressal-Guideline-Dec-2021.pdf",
        "verified": True,
    },
    "CORPORATE_GROUP_ENDORSEMENT": {
        "title": "Employer group policies often waive standard waiting periods",
        "text": ("Employer-sponsored Group Medical Cover (GMC) policies are governed by the Master Policy Schedule "
                 "and corporate endorsements negotiated by your employer, which frequently waive initial 30-day, "
                 "pre-existing disease and specific-ailment waiting periods."),
        "effective_from": date(2020, 10, 1),
        "applies_to": "Employer-sponsored group health policies",
        "source_url": "https://policyholder.gov.in/web/guest/health-dept",
        "verified": True,
    },
    "INITIAL_WAITING_FIRST_POLICY": {
        "title": "Initial waiting period runs from the FIRST policy, not each renewal",
        "text": ("The initial waiting period is counted from the first policy commencement date; continuous "
                 "renewals (and portability) do not restart it."),
        "effective_from": date(2020, 10, 1),
        "applies_to": "Standard exclusion Excl03 (seen in Arogya Sanjeevani wording, cl. 6.2: not applicable after 12 months of continuous cover)",
        "source_url": "https://www.icicilombard.com/docs/default-source/default-document-library/arogya-sanjeevani.pdf",
        "verified": True,
    },
    "PED_DEFINITION_36M": {
        "title": "What counts as a pre-existing disease",
        "text": ("A pre-existing disease is a condition diagnosed by a physician, or for which medical advice or "
                 "treatment was received, not more than 36 months before the policy commencement date."),
        "effective_from": date(2024, 4, 1),
        "applies_to": "Policies under IRDAI (Insurance Products) Regulations 2024",
        "source_url": "https://policyholder.gov.in/web/guest/health-dept",
        "verified": True,
    },
    "INITIAL_WAITING_ACCIDENT": {
        "title": "Initial 30-day waiting period does not apply to accidents",
        "text": ("IRDAI standard exclusion wording for the initial 30-day waiting period excludes claims arising "
                 "from an accident."),
        "effective_from": date(2020, 10, 1),
        "applies_to": "Standard exclusion Excl03 (seen in Arogya Sanjeevani wording, cl. 6.2)",
        "source_url": "https://www.icicilombard.com/docs/default-source/default-document-library/arogya-sanjeevani.pdf",
        "verified": True,
    },
}


def rule(rule_id: str) -> dict:
    return RULES[rule_id]
