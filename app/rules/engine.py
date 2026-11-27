"""Deterministic IRDAI checks. No LLM in here: every date and rupee is computed in code,
and every finding shows its arithmetic so a human can verify it.

Gemini reads the documents and writes the letter; THIS file decides the verdict.
That split is our answer to prompt injection and to "why not just ask a chatbot".
"""
from __future__ import annotations

import re
from datetime import date
from typing import Optional

from ..schemas import CaseFacts, Category, CoverType, Finding, GateResult
from .irdai_rules import RULES

PED_CAP_MONTHS = 36
ANY_WAITING_CAP_MONTHS = 36
MORATORIUM_MONTHS = 60
CAP_EFFECTIVE = RULES["PED_WAITING_MAX_36M"]["effective_from"]                    # 2024-04-01
MORATORIUM_EFFECTIVE = RULES["MORATORIUM_60M"]["effective_from"]                  # 2024-04-01
PROPORTIONATE_EFFECTIVE = RULES["PROPORTIONATE_DEDUCTION_AME"]["effective_from"]  # 2021-04-01

# Bill categories that may NOT carry a proportionate (room-rent) deduction.
NON_AME_STRICT = {"pharmacy", "implants", "diagnostics", "icu"}
NON_AME_REVIEW = {"consumables"}   # excluded from AME, but some items are legitimately non-payable
AME_CATEGORIES = {"room", "nursing", "surgeon", "ot", "consultant"}


# --------------------------------------------------------------------------- helpers
def months_completed(start: Optional[date], end: Optional[date]) -> int:
    """Full calendar months completed between two dates (0 if unknown or negative)."""
    if not start or not end or end < start:
        return 0
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return max(months, 0)


def _inr(x: float) -> str:
    return f"Rs {x:,.0f}"


def _f(rule_id: str, **kw) -> Finding:
    r = RULES.get(rule_id, {})
    return Finding(rule_id=rule_id, source_url=r.get("source_url", ""), **kw)


def _cap_applies(facts: CaseFacts) -> bool:
    """Whether the 1 April 2024 IRDAI reforms (36m waiting cap, 60m moratorium) apply."""
    ref = facts.current_policy_start or facts.admission_date or facts.first_inception_date
    return bool(ref and ref >= CAP_EFFECTIVE)


def _moratorium_months(facts: CaseFacts, policy: dict) -> Optional[int]:
    """60 months for policy terms that began on/after the 2024 change. For an older term use the
    period written in that policy version (e.g. National 2019-20 says eight years), or None when
    unknown, so the engine asks instead of guessing."""
    ref = facts.current_policy_start or facts.admission_date
    if ref and ref < MORATORIUM_EFFECTIVE:
        m = (policy or {}).get("moratorium_months")
        return int(m) if m else None
    return MORATORIUM_MONTHS


def _specific_months(policy: dict, condition: str) -> Optional[int]:
    table = (policy.get("waiting_periods") or {}).get("specific") or {}
    cond = (condition or "").lower()
    # longest keyword first, whole-word match ("ent" must not match "treatment")
    for name in sorted(table, key=len, reverse=True):
        if re.search(r"\b" + re.escape(name.lower()) + r"\b", cond):
            return int(table[name])
    return None


def _net_recoverable(gross: float, policy: dict) -> tuple[float, str]:
    """Adjust recoverable amount for mandatory policy co-pay (e.g. 5% on Arogya Sanjeevani)."""
    copay = float((policy or {}).get("copay_percent") or 0)
    gross = max(gross, 0.0)
    if copay > 0 and gross > 0:
        net = gross * (1 - copay / 100.0)
        return net, f"; after {copay:g}% policy co-pay = {_inr(net)}"
    return gross, ""


# --------------------------------------------------------------------------- checks
def check_ped_waiting(facts: CaseFacts, policy: dict) -> list[Finding]:
    if not facts.first_inception_date or not facts.admission_date:
        return [_f("PED_WAITING_MAX_36M", id="ped_dates_missing", title="Need two dates to check the waiting period",
                   status="needs_info", strength="medium",
                   explanation="Add the first date of continuous cover and the hospital admission date.")]
    covered = months_completed(facts.first_inception_date, facts.admission_date)
    policy_ped = (policy.get("waiting_periods") or {}).get("ped_months")
    cap = _cap_applies(facts)
    if policy_ped is None and not cap:
        return [_f("PED_WAITING_MAX_36M", id="ped_policy_unknown", title="Policy's PED waiting period unknown",
                   status="needs_info", strength="medium",
                   explanation=f"You had {covered} months of continuous cover. Add the PED waiting period from your policy schedule to finish this check.")]
    allowed = min(policy_ped, PED_CAP_MONTHS) if (policy_ped and cap) else (policy_ped or PED_CAP_MONTHS)
    net, copay_note = _net_recoverable(facts.claim_amount - facts.amount_paid, policy)
    calc = (f"Continuous cover {facts.first_inception_date} -> admission {facts.admission_date} = {covered} months; "
            f"applicable PED waiting = {allowed} months" + (" (36-month IRDAI cap applied)" if cap else "") + copay_note)
    out: list[Finding] = []
    if policy_ped and cap and policy_ped > PED_CAP_MONTHS:
        out.append(_f("PED_WAITING_MAX_36M", id="ped_term_over_cap", title="Policy's PED waiting is longer than IRDAI allows",
                      status="challengeable", strength="strong",
                      explanation=f"The policy says {policy_ped} months, but the cap for policies issued/renewed from April 2024 is 36 months.",
                      calculation=calc))
    if covered >= allowed:
        out.append(_f("PED_WAITING_MAX_36M", id="ped_waiting_completed", title="Waiting period was already completed",
                      status="challengeable", strength="strong", amount_at_stake=net,
                      explanation=f"You had {covered} months of continuous cover, more than the {allowed}-month waiting period. A rejection for 'waiting period not completed' does not hold.",
                      calculation=calc))
    else:
        out.append(_f("PED_WAITING_MAX_36M", id="ped_waiting_not_completed", title="Waiting period was not completed",
                      status="valid", strength="strong",
                      explanation=f"Only {covered} of {allowed} months were completed, so this rejection looks valid on this ground. Check that portability/earlier policies were counted in your first-cover date.",
                      calculation=calc))
    return out


def check_specific_waiting(facts: CaseFacts, policy: dict) -> list[Finding]:
    if facts.is_accident and (policy.get("waiting_periods") or {}).get("accident_exempt", True):
        net, _ = _net_recoverable(facts.claim_amount - facts.amount_paid, policy)
        return [_f("SPECIFIC_WAITING_MAX_36M", id="spec_accident", title="Accidents are exempt from this waiting period",
                   status="challengeable", strength="strong", amount_at_stake=net,
                   explanation="Specific-ailment waiting periods do not apply when the treatment was needed because of an accident (e.g. joint replacement after a fall). Attach the accident record (MLC/FIR or casualty notes).")]
    if not facts.first_inception_date or not facts.admission_date:
        return [_f("SPECIFIC_WAITING_MAX_36M", id="spec_dates_missing", title="Need dates to check the waiting period",
                   status="needs_info", strength="medium",
                   explanation="Add the first date of continuous cover and the admission date.")]
    covered = months_completed(facts.first_inception_date, facts.admission_date)
    months = _specific_months(policy, facts.condition)
    if months is None:
        return [_f("SPECIFIC_WAITING_MAX_36M", id="spec_unknown", title="Waiting period for this treatment unknown",
                   status="needs_info", strength="medium",
                   explanation=f"You had {covered} months of continuous cover. Add the waiting period your policy lists for '{facts.condition or 'this treatment'}'.")]
    cap = _cap_applies(facts)
    allowed = min(months, ANY_WAITING_CAP_MONTHS) if cap else months
    net, copay_note = _net_recoverable(facts.claim_amount - facts.amount_paid, policy)
    calc = f"Continuous cover = {covered} months; waiting for '{facts.condition}' = {allowed} months" + copay_note
    out: list[Finding] = []
    if cap and months > ANY_WAITING_CAP_MONTHS:
        out.append(_f("SPECIFIC_WAITING_MAX_36M", id="spec_term_over_cap", title="Waiting period longer than IRDAI allows",
                      status="challengeable", strength="strong",
                      explanation=f"The policy lists {months} months; no waiting period may exceed 36 months.", calculation=calc))
    if covered >= allowed:
        out.append(_f("SPECIFIC_WAITING_MAX_36M", id="spec_completed", title="Specific waiting period was completed",
                      status="challengeable", strength="strong", amount_at_stake=net,
                      explanation=f"{covered} months of continuous cover is more than the {allowed} months required.", calculation=calc))
    else:
        out.append(_f("SPECIFIC_WAITING_MAX_36M", id="spec_not_completed", title="Specific waiting period not completed",
                      status="valid", strength="strong",
                      explanation=f"Only {covered} of {allowed} months completed. This rejection looks valid unless earlier continuous cover was missed.",
                      calculation=calc))
    return out


def check_initial_waiting(facts: CaseFacts, policy: dict) -> list[Finding]:
    days_rule = int((policy.get("waiting_periods") or {}).get("initial_days", 30))
    if facts.is_accident:
        return [_f("INITIAL_WAITING_ACCIDENT", id="initial_accident", title="Accidents are not covered by the initial waiting period",
                   status="challengeable", strength="strong",
                   explanation="Standard IRDAI exclusion wording excludes accidents from the initial 30-day waiting period. Attach casualty/accident notes.")]
    if not facts.first_inception_date or not facts.admission_date:
        return [_f("INITIAL_WAITING_FIRST_POLICY", id="initial_dates_missing", title="Need dates to check the initial waiting period",
                   status="needs_info", strength="medium", explanation="Add the first date of continuous cover and the admission date.")]
    days = (facts.admission_date - facts.first_inception_date).days
    net, copay_note = _net_recoverable(facts.claim_amount - facts.amount_paid, policy)
    calc = f"First cover {facts.first_inception_date} -> admission {facts.admission_date} = {days} days; initial waiting = {days_rule} days" + copay_note
    if days > days_rule:
        return [_f("INITIAL_WAITING_FIRST_POLICY", id="initial_completed", title="Initial waiting period was already over",
                   status="challengeable", strength="strong", amount_at_stake=net,
                   explanation="The initial waiting period counts from your FIRST policy; renewals and portability don't restart it.", calculation=calc)]
    return [_f("INITIAL_WAITING_FIRST_POLICY", id="initial_not_completed", title="Admission was inside the initial waiting period",
               status="valid", strength="medium", explanation="This rejection looks valid unless the hospitalisation was due to an accident.", calculation=calc)]


def check_non_disclosure(facts: CaseFacts, policy: dict) -> list[Finding]:
    if not facts.first_inception_date or not facts.admission_date:
        return [_f("MORATORIUM_60M", id="nd_dates_missing", title="Need dates to check the 5-year rule",
                   status="needs_info", strength="medium", explanation="Add the first date of continuous cover and the admission date.")]
    covered = months_completed(facts.first_inception_date, facts.admission_date)
    needed = _moratorium_months(facts, policy)
    if needed is None:
        return [_f("MORATORIUM_60M", id="moratorium_old_term", title="Older policy term: check its moratorium period",
                   status="needs_info", strength="medium",
                   explanation=(f"You had {covered} months of continuous cover, but this policy term began before April 2024, when "
                                "the 5-year (60-month) rule started. Older wordings used a longer period (some said eight years). "
                                "Add the moratorium period from your policy wording or the policy start date of the current term."))]
    calc = f"Continuous cover {facts.first_inception_date} -> admission {facts.admission_date} = {covered} months; moratorium = {needed} months"
    if needed != MORATORIUM_MONTHS:
        calc += " (older policy version)"
    label = "5-year rule" if needed == MORATORIUM_MONTHS else f"{needed // 12}-year rule in your policy version"
    label_cap = label[0].upper() + label[1:]
    out: list[Finding] = []
    if covered >= needed:
        enh = facts.sum_insured_enhanced_on
        if enh and months_completed(enh, facts.admission_date) < needed and facts.sum_insured_before_enhancement > 0:
            protected, copay_note = _net_recoverable(min(facts.claim_amount, facts.sum_insured_before_enhancement), policy)
            out.append(_f("MORATORIUM_60M", id="moratorium_partial", title=f"{label_cap} protects your original sum insured",
                          status="challengeable", strength="strong", amount_at_stake=protected,
                          explanation=(f"{covered} months of continuous cover, so non-disclosure cannot be used against the original "
                                       f"sum insured of {_inr(facts.sum_insured_before_enhancement)}. The increase from {enh} has not yet completed {needed} months."),
                          calculation=calc + f"; enhancement {enh} -> admission = {months_completed(enh, facts.admission_date)} months{copay_note}"))
        else:
            net, copay_note = _net_recoverable(facts.claim_amount - facts.amount_paid, policy)
            out.append(_f("MORATORIUM_60M", id="moratorium_reached", title=f"{label_cap}: non-disclosure can't be used anymore",
                          status="challengeable", strength="strong", amount_at_stake=net,
                          explanation=(f"You had {covered} months of continuous cover. After {needed} months the insurer cannot reject a claim "
                                       f"for non-disclosure or misrepresentation, unless it proves fraud."),
                          calculation=calc + copay_note))
        return out
    if facts.ped_disclosed_at_purchase is True:
        out.append(_f("PED_DEFINITION_36M", id="nd_was_disclosed", title="You say the condition was disclosed",
                      status="challengeable", strength="strong",
                      explanation="If the condition was declared in the proposal form, 'non-disclosure' does not hold. Ask the insurer for a copy of your signed proposal form and attach it.",
                      calculation=calc))
    elif facts.ped_disclosed_at_purchase is False:
        out.append(_f("PED_DEFINITION_36M", id="nd_undisclosed_before_moratorium",
                      title=f"Undisclosed condition before the {label} ended",
                      status="valid", strength="medium",
                      explanation=(f"Only {covered} of {needed} months completed and the condition wasn't declared at purchase, "
                                   "so the insurer has grounds to contest. However, it still must prove the condition was diagnosed/treated "
                                   "within 36 months BEFORE purchase AND was medically linked to this hospitalisation."),
                      calculation=calc))
        out.append(_f("CAUSAL_NEXUS_PED", id="nd_causal_nexus",
                      title="Check if the undisclosed illness is unrelated to this treatment",
                      status="needs_info", strength="medium",
                      explanation=("Under Supreme Court & Ombudsman precedent (Sulbha Prakash Motegaonkar v. LIC), "
                                   f"if the undisclosed illness had NO medical connection to '{facts.condition or 'this treatment'}', "
                                   "you can still challenge the rejection with a short certificate from your treating doctor.")))
    else:
        out.append(_f("PED_DEFINITION_36M", id="nd_before_moratorium", title=f"{label_cap} not reached yet",
                      status="needs_info", strength="medium",
                      explanation=(f"Only {covered} of {needed} months completed, so the insurer may contest non-disclosure. It still has to show the "
                                   "condition was diagnosed or treated within 36 months BEFORE the policy began. Ask for the medical "
                                   "evidence it relied on and a copy of your proposal form."),
                      calculation=calc))
        out.append(_f("CAUSAL_NEXUS_PED", id="nd_causal_nexus",
                      title="Check if the undisclosed illness is unrelated to this treatment",
                      status="needs_info", strength="medium",
                      explanation=("Even before the moratorium ends, Indian courts & Ombudsmen hold that non-disclosure of an "
                                   f"unrelated illness cannot reject a claim for '{facts.condition or 'this treatment'}'. "
                                   "Ask your treating doctor whether the two conditions are medically unrelated.")))
    return out


def check_deductions(facts: CaseFacts, policy: dict) -> list[Finding]:
    items = facts.bill_items
    if not items:
        if facts.rejection_category == Category.DEDUCTION:
            return [_f("PROPORTIONATE_DEDUCTION_AME", id="bill_missing", title="Need the itemised bill",
                       status="needs_info", strength="medium",
                       explanation="Upload the itemised hospital bill and the insurer's settlement letter showing deductions per line.")]
        return []
    if facts.admission_date and facts.admission_date < PROPORTIONATE_EFFECTIVE:
        return [_f("PROPORTIONATE_DEDUCTION_AME", id="bill_old_rule", title="Older claim: deduction rules may differ",
                   status="info", strength="weak",
                   explanation="This treatment was before April 2021, when the current proportionate-deduction rules applied to all products.")]
    out: list[Finding] = []
    copay = float((policy or {}).get("copay_percent") or 0)
    room_exceeded_rs = (facts.actual_room_rent_per_day > 0 and facts.eligible_room_rent_per_day > 0
                        and facts.actual_room_rent_per_day > facts.eligible_room_rent_per_day)
    room_exceeded_cat = bool(
        facts.eligible_room_category.strip() and facts.actual_room_category.strip()
        and facts.eligible_room_category.strip().lower() != facts.actual_room_category.strip().lower()
    )
    room_exceeded = room_exceeded_rs or room_exceeded_cat
    strict = [i for i in items if i.category in NON_AME_STRICT and i.deducted > 0]
    review = [i for i in items if i.category in NON_AME_REVIEW and i.deducted > 0]

    if room_exceeded:
        policy_exempt = set(policy.get("proportionate_exempt") or (NON_AME_STRICT | NON_AME_REVIEW))
        if room_exceeded_rs:
            p = facts.eligible_room_rent_per_day / facts.actual_room_rent_per_day
            calc = f"Room eligible {_inr(facts.eligible_room_rent_per_day)}/day vs actual {_inr(facts.actual_room_rent_per_day)}/day -> ratio {p:.2f}"
        else:
            p = None
            calc = f"Eligible room '{facts.eligible_room_category}' vs occupied '{facts.actual_room_category}' (category cap)"
        if copay > 0:
            calc += f" (policy co-pay: {copay:g}%)"

        both = [i for i in strict if i.category in policy_exempt]
        guideline_only = [i for i in strict if i.category not in policy_exempt]
        lines = lambda xs: ", ".join(f"{i.description or i.category} ({_inr(i.deducted)})" for i in xs)
        if both:
            amt = sum(i.deducted for i in both)
            out.append(_f("PROPORTIONATE_DEDUCTION_AME", id="deduction_on_non_ame",
                          title="Room-rent deduction applied where it isn't allowed",
                          status="challengeable", strength="strong", amount_at_stake=amt,
                          explanation=(f"Both IRDAI's guideline and your policy wording exempt these from proportionate deduction, "
                                       f"yet they were cut by {_inr(amt)}: {lines(both)}."),
                          calculation=calc))
        if guideline_only:
            amt = sum(i.deducted for i in guideline_only)
            strong = not policy.get("proportionate_exempt")
            out.append(_f("PROPORTIONATE_DEDUCTION_AME", id="deduction_guideline_conflict" if not strong else "deduction_on_non_ame_2",
                          title=("Room-rent deduction applied where it isn't allowed" if strong else
                                 "IRDAI guideline exempts these, but your policy wording doesn't say so"),
                          status="challengeable", strength="strong" if strong else "medium", amount_at_stake=amt,
                          explanation=(f"IRDAI's proportionate-deduction guideline excludes implants, diagnostics and ICU charges, "
                                       f"but {_inr(amt)} was cut from: {lines(guideline_only)}. "
                                       + ("" if strong else "Your policy wording only exempts " + ", ".join(sorted(policy_exempt))
                                          + ", so ask the insurer to justify this against the IRDAI guideline.")),
                          calculation=calc))
        ame = [i for i in items if i.category in AME_CATEGORIES and i.category != "room"]
        if ame and p is not None:
            expected_prop = sum(i.billed * (1 - p) for i in ame)
            expected_copay = sum(i.billed * p * (copay / 100.0) for i in ame) if copay > 0 else 0.0
            expected = expected_prop + expected_copay
            actual = sum(i.deducted for i in ame)
            if actual > expected + 1:
                copay_txt = f" + {copay:g}% co-pay ({_inr(expected_copay)})" if copay > 0 else ""
                out.append(_f("PROPORTIONATE_DEDUCTION_AME", id="ame_over_deducted",
                              title="More deducted than the room-rent ratio allows",
                              status="challengeable", strength="strong", amount_at_stake=actual - expected,
                              explanation=f"On doctor/nursing/OT charges the insurer deducted {_inr(actual)}; the ratio{copay_txt} allows at most {_inr(expected)}.",
                              calculation=f"Allowed = sum(billed x (1 - {p:.2f})){copay_txt} = {_inr(expected)}; deducted {_inr(actual)}"))
    else:
        if strict:
            amt = sum(i.deducted for i in strict)
            out.append(_f("SPECIFIC_REASON_REQUIRED", id="deduction_unexplained", title="Deductions need a reason per line",
                          status="needs_info", strength="medium", amount_at_stake=amt,
                          explanation=f"{_inr(amt)} was cut from medicines/diagnostics/implants/ICU. Ask the insurer for the clause behind each deduction."))
        ame_cut = [i for i in items if i.category in AME_CATEGORIES and i.category != "room" and i.deducted > 0]
        if ame_cut:
            amt = sum(i.deducted for i in ame_cut)
            allowed_copay = sum(i.billed * (copay / 100.0) for i in ame_cut) if copay > 0 else 0.0
            if amt > allowed_copay + 1:
                out.append(_f("REASONABLE_CUSTOMARY_JUSTIFICATION", id="rc_deduction_unjustified",
                              title="Doctor / surgery fees cut without a room-rent breach",
                              status="challengeable", strength="medium", amount_at_stake=amt - allowed_copay,
                              explanation=(f"{_inr(amt)} was deducted from surgeon/OT/nursing/consultant fees even though room rent was not exceeded. "
                                           "Ask the insurer to prove comparable charges from similar local hospitals if citing 'Reasonable & Customary'."),
                              calculation=f"AME deducted = {_inr(amt)}; max co-pay allowance ({copay:g}%) = {_inr(allowed_copay)}"))
    if review:
        amt = sum(i.deducted for i in review)
        out.append(_f("PROPORTIONATE_DEDUCTION_AME", id="consumables_review", title="Check consumables deductions",
                      status="needs_info", strength="weak", amount_at_stake=amt,
                      explanation=f"{_inr(amt)} cut from consumables. Some items (gloves, masks) are legitimately non-payable, but consumables cannot be part of a room-rent deduction. Ask for the itemised reason."))
    return out


def check_reason_specific(facts: CaseFacts, gate: Optional[GateResult], has_valid: bool = False) -> list[Finding]:
    vague = False
    if gate and gate.reason_is_specific is not None:
        vague = gate.reason_is_specific < 0.5
    elif not facts.rejection_clause_cited.strip():
        vague = True
    if not vague:
        return []
    # Don't let a missing clause number override a substantively valid rejection (keeps 'looks_valid' honest).
    if has_valid:
        return [_f("SPECIFIC_REASON_REQUIRED", id="reason_vague",
                   title="Insurer didn't cite a specific clause number",
                   status="info", strength="weak",
                   explanation=("The rejection looks valid based on the dates, though IRDAI still requires insurers to quote "
                                "the exact policy clause in writing if you want confirmation."))]
    return [_f("SPECIFIC_REASON_REQUIRED", id="reason_vague", title="The letter doesn't give a specific reason and clause",
               status="challengeable", strength="medium",
               explanation="IRDAI requires insurers to give specific reasons for rejection with reference to policy terms. Ask for the exact clause and the evidence used.")]


# --------------------------------------------------------------------------- orchestration
STOP_CATEGORIES = {Category.FRAUD}
WAITING_CATEGORIES = {Category.PED_WAITING, Category.SPECIFIC_WAITING, Category.INITIAL_WAITING}


def evaluate(facts: CaseFacts, policy: dict, gate: Optional[GateResult] = None) -> tuple[str, list[Finding]]:
    """Return (tier, findings). Tiers: strong_case | worth_checking | looks_valid | needs_human."""
    findings: list[Finding] = []
    cat = facts.rejection_category

    if facts.fraud_alleged or cat in STOP_CATEGORIES:
        findings.append(Finding(id="fraud_stop", title="Insurer alleges fraud: talk to a lawyer",
                                status="stop", strength="strong",
                                explanation=("Fraud allegations can have legal consequences. NoCap Claims will not draft an appeal here. "
                                             "Contact a lawyer or a consumer-rights organisation."), rule_id="", source_url=""))
        return "needs_human", findings

    # Ayushman Bharat PM-JAY has no PED/initial waiting periods and uses HBP packages + CGRMS.
    if facts.cover_type == CoverType.PMJAY:
        if cat in WAITING_CATEGORIES or cat == Category.NON_DISCLOSURE:
            findings.append(_f("PMJAY_CGRMS", id="pmjay_no_waiting",
                               title="PM-JAY covers pre-existing diseases from day one",
                               status="challengeable", strength="strong",
                               amount_at_stake=max(facts.claim_amount - facts.amount_paid, 0.0),
                               explanation=("Ayushman Bharat PM-JAY does not impose private-policy waiting periods or PED exclusions "
                                            "for covered Health Benefit Packages. Ask the Ayushman Mitra for the written package-code "
                                            "reason and escalate on CGRMS (14555).")))
        else:
            findings.append(_f("PMJAY_CGRMS", id="pmjay_cgrms_review",
                               title="Check the PM-JAY package code and file on CGRMS",
                               status="needs_info", strength="medium",
                               explanation=("PM-JAY claims follow Health Benefit Package (HBP) tariffs and empanelled hospital rules, "
                                            "not retail IRDAI policy terms. Get the written rejection reason + package code from "
                                            "the Ayushman Mitra desk and raise a ticket on cgrms.pmjay.gov.in.")))
        return ("strong_case" if any(f.status == "challengeable" and f.strength == "strong" for f in findings) else "worth_checking"), findings

    if cat == Category.PED_WAITING:
        findings += check_ped_waiting(facts, policy)
    elif cat == Category.SPECIFIC_WAITING:
        findings += check_specific_waiting(facts, policy)
    elif cat == Category.INITIAL_WAITING:
        findings += check_initial_waiting(facts, policy)
    elif cat == Category.NON_DISCLOSURE:
        findings += check_non_disclosure(facts, policy)
    elif cat == Category.MEDICAL_NECESSITY:
        findings.append(Finding(id="medical_necessity", title="Medical question: get your doctor's certificate",
                                status="needs_info", strength="medium",
                                explanation=("Whether admission was needed is a medical judgement. Ask the treating doctor for a certificate explaining "
                                             "why hospitalisation was necessary, and attach it to the complaint."),
                                rule_id="SPECIFIC_REASON_REQUIRED", source_url=RULES["SPECIFIC_REASON_REQUIRED"]["source_url"]))
    elif cat == Category.DOCUMENTATION:
        findings.append(Finding(id="documentation", title="Ask for the missing documents in writing",
                                status="needs_info", strength="medium",
                                explanation="Ask the insurer to list every missing document in writing, submit them, and keep the acknowledgement.",
                                rule_id="SPECIFIC_REASON_REQUIRED", source_url=RULES["SPECIFIC_REASON_REQUIRED"]["source_url"]))
    elif cat == Category.POLICY_LAPSED:
        findings.append(Finding(id="lapsed", title="Check premium receipts and the grace period",
                                status="needs_info", strength="medium",
                                explanation="Collect premium payment proofs. If the premium was paid within the grace period, coverage may have continued."))
    elif cat == Category.EXCLUSION:
        findings.append(Finding(id="exclusion", title="Compare the exclusion with your policy wording",
                                status="needs_info", strength="medium",
                                explanation="Ask for the exact exclusion clause. Standard exclusions must use IRDAI's wording; check the treatment really falls inside it.",
                                rule_id="SPECIFIC_REASON_REQUIRED", source_url=RULES["SPECIFIC_REASON_REQUIRED"]["source_url"]))

    findings += check_deductions(facts, policy)

    # Employer GMC policies commonly waive waiting periods by corporate endorsement.
    if facts.cover_type == CoverType.EMPLOYER and cat in WAITING_CATEGORIES:
        if any(f.status == "valid" for f in findings):
            findings.append(_f("CORPORATE_GROUP_ENDORSEMENT", id="employer_waiting_waiver",
                               title="Employer group policies often waive waiting periods",
                               status="needs_info", strength="medium",
                               explanation=("Standard retail waiting periods frequently do NOT apply to employer Group Medical Cover (GMC). "
                                            "Ask your HR team for the Master Policy Schedule / corporate endorsement before accepting this rejection.")))

    has_substantive_valid = any(f.status == "valid" for f in findings)
    has_substantive_challenge = any(f.status == "challengeable" for f in findings)
    findings += check_reason_specific(facts, gate, has_valid=(has_substantive_valid and not has_substantive_challenge))

    statuses = {(f.status, f.strength) for f in findings}
    if ("challengeable", "strong") in statuses:
        tier = "strong_case"
    elif any(s == "challengeable" for s, _ in statuses):
        tier = "worth_checking"
    elif facts.cover_type == CoverType.EMPLOYER and any(f.id == "employer_waiting_waiver" for f in findings):
        tier = "worth_checking"
    elif any(s == "valid" for s, _ in statuses):
        tier = "looks_valid"
    else:
        tier = "worth_checking"
    return tier, findings


HEADLINES = {
    "strong_case": "Strong case to appeal. This rejection doesn't hold up against IRDAI rules.",
    "worth_checking": "Worth challenging. We need a few more details or documents to be sure.",
    "looks_valid": "This rejection looks valid. Appealing may not help, and we'll tell you why.",
    "needs_human": "This needs a human expert. We won't draft an appeal for this case.",
}
