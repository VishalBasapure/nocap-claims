from datetime import date

from app.policy_library import find_policy
from app.privacy import anonymous_record, mask_pii
from app.routing import add_months, build_escalation
from app.rules.engine import evaluate, months_completed
from app.schemas import BillItem, CaseFacts, Category, CoverType, GateResult

POLICY = find_policy(uin="DEMO-HLT-0001")


def facts(**kw):
    base = dict(insurer="Sample Health Insurance Co. (DEMO)", uin="DEMO-HLT-0001", claim_amount=285000,
                rejection_clause_cited="Clause 6.2", rejection_date=date(2026, 9, 2))
    base.update(kw)
    return CaseFacts(**base)


def ids(findings):
    return {f.id for f in findings}


def test_months_completed():
    assert months_completed(date(2021, 3, 10), date(2026, 8, 14)) == 65
    assert months_completed(date(2021, 3, 15), date(2026, 3, 14)) == 59
    assert months_completed(date(2021, 3, 15), date(2026, 3, 15)) == 60
    assert months_completed(None, date(2026, 1, 1)) == 0


def test_moratorium_reached_is_strong_case():
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE,
                             first_inception_date=date(2021, 3, 10), admission_date=date(2026, 8, 14)), POLICY)
    assert tier == "strong_case"
    assert "moratorium_reached" in ids(f)


def test_moratorium_partial_with_enhanced_sum_insured():
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE, first_inception_date=date(2020, 1, 1),
                             admission_date=date(2026, 8, 14), sum_insured_enhanced_on=date(2024, 6, 1),
                             sum_insured_before_enhancement=200000, claim_amount=285000), POLICY)
    m = next(x for x in f if x.id == "moratorium_partial")
    assert m.amount_at_stake == 200000 and tier == "strong_case"


def test_non_disclosure_before_moratorium_needs_info():
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE,
                             first_inception_date=date(2023, 1, 1), admission_date=date(2026, 8, 14)), POLICY)
    assert "nd_before_moratorium" in ids(f) and tier == "worth_checking"


def test_specific_waiting_not_completed_looks_valid():
    tier, f = evaluate(facts(rejection_category=Category.SPECIFIC_WAITING, condition="Cataract surgery right eye",
                             first_inception_date=date(2025, 9, 1), current_policy_start=date(2025, 9, 1),
                             admission_date=date(2026, 10, 5)), POLICY)
    assert tier == "looks_valid" and "spec_not_completed" in ids(f)


def test_specific_waiting_completed():
    tier, f = evaluate(facts(rejection_category=Category.SPECIFIC_WAITING, condition="knee replacement",
                             first_inception_date=date(2023, 1, 1), admission_date=date(2026, 2, 1)), POLICY)
    assert tier == "strong_case" and "spec_completed" in ids(f)


def test_ped_cap_over_36_months_flagged():
    policy = {"waiting_periods": {"ped_months": 48}}
    tier, f = evaluate(facts(rejection_category=Category.PED_WAITING, first_inception_date=date(2022, 6, 1),
                             current_policy_start=date(2025, 6, 1), admission_date=date(2026, 1, 10)), policy)
    assert {"ped_term_over_cap", "ped_waiting_completed"} <= ids(f) and tier == "strong_case"


def test_initial_waiting_renewal_doesnt_restart():
    tier, f = evaluate(facts(rejection_category=Category.INITIAL_WAITING, first_inception_date=date(2024, 1, 1),
                             current_policy_start=date(2026, 1, 1), admission_date=date(2026, 1, 15)), POLICY)
    assert "initial_completed" in ids(f)


def test_proportionate_deduction_on_pharmacy_is_flagged():
    bill = [BillItem(description="Room", category="room", billed=40000, deducted=20000),
            BillItem(description="Surgeon fee", category="surgeon", billed=60000, deducted=30000),
            BillItem(description="Medicines", category="pharmacy", billed=30000, deducted=15000),
            BillItem(description="MRI", category="diagnostics", billed=10000, deducted=5000)]
    tier, f = evaluate(facts(rejection_category=Category.DEDUCTION, admission_date=date(2026, 8, 14),
                             eligible_room_rent_per_day=5000, actual_room_rent_per_day=10000, bill_items=bill), POLICY)
    m = next(x for x in f if x.id == "deduction_on_non_ame")
    assert m.amount_at_stake == 20000 and tier == "strong_case"
    assert "ame_over_deducted" not in ids(f)   # 50% on surgeon matches the 0.5 ratio


def test_fraud_stops_and_needs_human():
    tier, f = evaluate(facts(rejection_category=Category.FRAUD, fraud_alleged=True), POLICY)
    assert tier == "needs_human" and ids(f) == {"fraud_stop"}


def test_vague_reason_from_gate():
    gate = GateResult(category=Category.EXCLUSION, confidence=0.9, reason_is_specific=0.2)
    tier, f = evaluate(facts(rejection_category=Category.EXCLUSION), POLICY, gate)
    assert "reason_vague" in ids(f) and tier == "worth_checking"


def test_escalation_ombudsman_dates():
    s = build_escalation(facts(grievance_filed_date=date(2026, 9, 10)), today=date(2026, 11, 27))
    omb = s[1]
    assert omb.opens_on == date(2026, 10, 10) and omb.deadline == date(2027, 10, 10) and omb.status == "do_now"


def test_escalation_above_cap_and_pmjay():
    s = build_escalation(facts(claim_amount=60_00_000, grievance_filed_date=date(2026, 9, 10)))
    assert s[1].status == "not_applicable"
    p = build_escalation(facts(cover_type=CoverType.PMJAY))
    assert "CGRMS" in p[1].title


def test_add_months_end_of_month():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_privacy():
    t = "Call 9876543210 or mail ramesh@x.com, PAN ABCDE1234F, Aadhaar 1234 5678 9012"
    out = mask_pii(t)
    assert "9876543210" not in out and "ramesh@x.com" not in out and "ABCDE1234F" not in out and "1234 5678 9012" not in out
    rec = anonymous_record(facts(patient_name="Ramesh", policy_number="P-123"), "strong_case", ["x"])
    assert "Ramesh" not in str(rec) and "P-123" not in str(rec)


def test_looks_valid_has_no_do_now_step():
    from app.pipeline import analyze_case
    from app.schemas import AnalyzeRequest
    from app import gemini
    import pytest
    mp = pytest.MonkeyPatch()
    mp.setattr(gemini, "explain", lambda *a, **k: (_ for _ in ()).throw(gemini.GeminiUnavailable("x")))
    out = analyze_case(AnalyzeRequest(facts=facts(rejection_category=Category.SPECIFIC_WAITING, condition="cataract",
                                                  first_inception_date=date(2025, 9, 1), current_policy_start=date(2025, 9, 1),
                                                  admission_date=date(2026, 10, 5))))
    mp.undo()
    assert out.verdict.tier == "looks_valid" and out.letter == ""
    assert all(s.status != "do_now" for s in out.verdict.escalation)


AS = find_policy(uin="ICIHLIP25041V022425")


def test_real_policy_loaded_and_room_rent_capped():
    from app.pipeline import _fill_from_policy
    assert AS and AS["verified"] is True
    f = _fill_from_policy(facts(uin="ICIHLIP25041V022425", sum_insured=500000), AS)
    assert f.eligible_room_rent_per_day == 5000          # 2% of 5L = 10,000, capped at Rs 5,000


def test_keyword_match_is_whole_word():
    from app.rules.engine import _specific_months
    assert _specific_months(AS, "Cataract surgery right eye") == 24
    assert _specific_months(AS, "Laparoscopic inguinal hernia repair") == 24
    assert _specific_months(AS, "Dengue fever treatment") is None      # 'ent' must not match 'treatment'


def test_policy_wording_vs_irdai_guideline_conflict():
    bill = [BillItem(description="Medicines", category="pharmacy", billed=30000, deducted=15000),
            BillItem(description="Mesh", category="implants", billed=20000, deducted=10000),
            BillItem(description="Lab", category="diagnostics", billed=12000, deducted=6000)]
    tier, f = evaluate(facts(uin="ICIHLIP25041V022425", rejection_category=Category.DEDUCTION, admission_date=date(2026, 7, 3),
                             eligible_room_rent_per_day=5000, actual_room_rent_per_day=10000, bill_items=bill), AS)
    by = {x.id: x for x in f}
    assert by["deduction_on_non_ame"].amount_at_stake == 15000 and by["deduction_on_non_ame"].strength == "strong"
    assert by["deduction_guideline_conflict"].amount_at_stake == 16000 and by["deduction_guideline_conflict"].strength == "medium"
    assert tier == "strong_case"


def test_accident_exempts_specific_waiting():
    tier, f = evaluate(facts(uin="ICIHLIP25041V022425", rejection_category=Category.SPECIFIC_WAITING, is_accident=True,
                             condition="knee replacement after fall", first_inception_date=date(2026, 1, 1),
                             admission_date=date(2026, 6, 1)), AS)
    assert "spec_accident" in ids(f) and tier == "strong_case"


def test_vague_reason_does_not_override_looks_valid():
    gate = GateResult(category=Category.SPECIFIC_WAITING, confidence=0.95, reason_is_specific=0.1)
    tier, f = evaluate(facts(rejection_category=Category.SPECIFIC_WAITING, condition="Cataract surgery",
                             rejection_clause_cited="", first_inception_date=date(2025, 9, 1),
                             current_policy_start=date(2025, 9, 1), admission_date=date(2026, 10, 5)), POLICY, gate)
    assert tier == "looks_valid"
    rv = next(x for x in f if x.id == "reason_vague")
    assert rv.status == "info"


def test_legacy_pre_2024_moratorium_is_96_months():
    pol = {**POLICY, "moratorium_months": 96}
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE,
                             first_inception_date=date(2016, 1, 1), current_policy_start=date(2021, 1, 1),
                             admission_date=date(2021, 6, 1)), pol)
    assert "moratorium_reached" not in ids(f)
    assert "nd_before_moratorium" in ids(f) and "nd_causal_nexus" in ids(f)


def test_undisclosed_ped_before_moratorium_is_honest_with_causal_nexus():
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE, condition="Total knee replacement",
                             ped_disclosed_at_purchase=False,
                             first_inception_date=date(2024, 1, 1), admission_date=date(2026, 8, 1)), POLICY)
    assert {"nd_undisclosed_before_moratorium", "nd_causal_nexus"} <= ids(f)
    assert tier == "looks_valid"


def test_employer_gmc_waiting_waiver_caveat():
    tier, f = evaluate(facts(cover_type=CoverType.EMPLOYER, rejection_category=Category.SPECIFIC_WAITING,
                             condition="cataract", first_inception_date=date(2025, 10, 1),
                             current_policy_start=date(2025, 10, 1), admission_date=date(2026, 6, 1)), POLICY)
    assert "employer_waiting_waiver" in ids(f)
    assert tier == "worth_checking"


def test_pmjay_has_no_ped_waiting():
    tier, f = evaluate(facts(cover_type=CoverType.PMJAY, rejection_category=Category.PED_WAITING,
                             claim_amount=150000), {})
    assert "pmjay_no_waiting" in ids(f) and tier == "strong_case"


def test_reasonable_and_customary_cut_without_room_excess():
    bill = [BillItem(description="Surgeon fee", category="surgeon", billed=60000, deducted=20000)]
    tier, f = evaluate(facts(rejection_category=Category.DEDUCTION, admission_date=date(2026, 8, 14),
                             eligible_room_rent_per_day=5000, actual_room_rent_per_day=5000, bill_items=bill), POLICY)
    assert "rc_deduction_unjustified" in ids(f) and tier == "worth_checking"


def test_room_category_cap_triggers_non_ame_check():
    bill = [BillItem(description="Medicines", category="pharmacy", billed=20000, deducted=8000)]
    tier, f = evaluate(facts(rejection_category=Category.DEDUCTION, admission_date=date(2026, 8, 14),
                             eligible_room_category="Single Private AC", actual_room_category="Deluxe Room",
                             bill_items=bill), POLICY)
    assert "deduction_on_non_ame" in ids(f) and tier == "strong_case"


def test_copay_adjusted_in_ame_check():
    # Arogya Sanjeevani has 5% copay. 50% room ratio on 60,000 = 30,000 prop + 5% of remaining 30,000 = 1,500 -> max 31,500
    bill = [BillItem(description="Surgeon fee", category="surgeon", billed=60000, deducted=31500)]
    tier, f = evaluate(facts(uin="ICIHLIP25041V022425", rejection_category=Category.DEDUCTION,
                             admission_date=date(2026, 8, 14), eligible_room_rent_per_day=5000,
                             actual_room_rent_per_day=10000, bill_items=bill), AS)
    assert "ame_over_deducted" not in ids(f)


def test_pii_redaction_and_restoration():
    from app.privacy import redact_facts_for_llm, restore_pii
    raw = {"patient_name": "Ramesh Kumar", "policy_number": "POL-999", "claim_number": "CLM-777",
           "rejection_reason_text": "Contact ramesh@test.com or 9876543210"}
    redacted, tokens = redact_facts_for_llm(raw)
    assert "Ramesh Kumar" not in str(redacted) and "POL-999" not in str(redacted) and "9876543210" not in str(redacted)
    draft = "Dear Sir, regarding [PATIENT_NAME], policy [POLICY_NUMBER], claim [CLAIM_NUMBER]."
    restored = restore_pii(draft, tokens)
    assert "Ramesh Kumar" in restored and "POL-999" in restored and "CLM-777" in restored


# --------------------------------------------------------------------------- real policy versions
OLD_NIC = "NICHLIP20174V011920"
UIIC = "UIIHLIP26045V032526"


def test_old_policy_only_selected_by_exact_uin():
    assert find_policy(uin=OLD_NIC)["uin"] == OLD_NIC
    p = find_policy(insurer="National Insurance Co. Ltd.", product="Arogya Sanjeevani Policy")
    assert p.get("uin") != OLD_NIC


def test_old_48_month_ped_is_capped_after_april_2024():
    pol = find_policy(uin=OLD_NIC)
    tier, f = evaluate(facts(rejection_category=Category.PED_WAITING, condition="diabetes",
                             first_inception_date=date(2023, 1, 10), current_policy_start=date(2026, 1, 10),
                             admission_date=date(2026, 3, 15)), pol)
    assert {"ped_term_over_cap", "ped_waiting_completed"} <= set(ids(f)) and tier == "strong_case"


def test_old_48_month_joint_replacement_is_capped():
    pol = find_policy(uin=OLD_NIC)
    tier, f = evaluate(facts(rejection_category=Category.SPECIFIC_WAITING, condition="knee joint replacement",
                             first_inception_date=date(2023, 1, 10), current_policy_start=date(2026, 1, 10),
                             admission_date=date(2026, 3, 15)), pol)
    assert {"spec_term_over_cap", "spec_completed"} <= set(ids(f)) and tier == "strong_case"


def test_old_term_uses_eight_year_moratorium_from_wording():
    pol = find_policy(uin=OLD_NIC)
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE, first_inception_date=date(2017, 1, 1),
                             current_policy_start=date(2023, 5, 1), admission_date=date(2023, 12, 1)), pol)
    assert "nd_before_moratorium" in ids(f) and "moratorium_reached" not in ids(f)


def test_old_term_without_known_moratorium_asks_instead_of_guessing():
    pol = find_policy(uin="ICIHLIP25041V022425")
    tier, f = evaluate(facts(rejection_category=Category.NON_DISCLOSURE, first_inception_date=date(2017, 1, 1),
                             current_policy_start=date(2023, 5, 1), admission_date=date(2023, 12, 1)), pol)
    assert ids(f) == {"moratorium_old_term"} and tier == "worth_checking"


def test_uiic_specific_list_unknown_asks_user():
    pol = find_policy(uin=UIIC)
    tier, f = evaluate(facts(rejection_category=Category.SPECIFIC_WAITING, condition="hernia repair",
                             first_inception_date=date(2024, 5, 1), current_policy_start=date(2026, 5, 1),
                             admission_date=date(2026, 7, 1)), pol)
    assert "spec_unknown" in ids(f) and tier == "worth_checking"


def test_godigit_policy_exempts_implants_and_diagnostics_directly():
    from app.routing import find_gro_email
    pol = find_policy(uin="GODHLIP24179V022324")
    assert pol and pol["verified"] is True
    assert find_gro_email(pol["insurer"]) == "grievance@godigit.com"
    bill = [BillItem(description="Medicines", category="pharmacy", billed=30000, deducted=15000),
            BillItem(description="Knee implant", category="implants", billed=40000, deducted=20000),
            BillItem(description="MRI", category="diagnostics", billed=10000, deducted=5000)]
    tier, f = evaluate(facts(uin="GODHLIP24179V022324", rejection_category=Category.DEDUCTION,
                             admission_date=date(2026, 7, 3), eligible_room_rent_per_day=5000,
                             actual_room_rent_per_day=10000, bill_items=bill), pol)
    by = {x.id: x for x in f}
    assert by["deduction_on_non_ame"].amount_at_stake == 40000 and by["deduction_on_non_ame"].strength == "strong"
    assert "deduction_guideline_conflict" not in by and tier == "strong_case"


def test_new_india_verified_and_36m_joint_waiting():
    pol = find_policy(uin="NIAHLIP25044V022425")
    assert pol and pol["verified"] is True
    assert "implants" in pol["proportionate_exempt"] and "diagnostics" in pol["proportionate_exempt"]
    tier, f = evaluate(facts(uin="NIAHLIP25044V022425", rejection_category=Category.SPECIFIC_WAITING,
                             condition="knee replacement", first_inception_date=date(2024, 1, 1),
                             current_policy_start=date(2026, 1, 1), admission_date=date(2026, 6, 1)), pol)
    assert tier == "looks_valid" and "spec_not_completed" in ids(f)


def test_sbi_general_prospectus_leaves_pre_2024_moratorium_unknown():
    pol = find_policy(uin="SBIHLIP20180V011920")
    assert pol and pol["verified"] is True
    assert pol["waiting_periods"]["specific"]["joint replacement"] == 36
    assert pol["waiting_periods"]["specific"]["congenital"] == 24
    tier, f = evaluate(facts(uin="SBIHLIP20180V011920", rejection_category=Category.NON_DISCLOSURE,
                             first_inception_date=date(2017, 1, 1), current_policy_start=date(2023, 5, 1),
                             admission_date=date(2023, 12, 1)), pol)
    assert ids(f) == {"moratorium_old_term"} and tier == "worth_checking"
