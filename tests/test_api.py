"""End-to-end wiring test. Gemini is stubbed HERE ONLY (tests), never in the app."""
from datetime import date

from fastapi.testclient import TestClient

from app import gemini
from app.main import app
from app.schemas import Category, GateResult

client = TestClient(app)

EXTRACTED = {
    "insurer": "Sample Health Insurance Co. Ltd.", "product_name": "Sample Family Floater Plan", "uin": "DEMO-HLT-0001",
    "patient_name": "Ramesh Kumar", "policy_number": "SHI/FF/2021/004512", "claim_number": "CLM-26-118734",
    "first_inception_date": "2021-03-10", "current_policy_start": "2026-03-10", "sum_insured": 500000,
    "admission_date": "2026-08-14", "discharge_date": "2026-08-19", "condition": "Total knee replacement",
    "is_accident": False, "claim_amount": 285000, "amount_paid": 0, "rejection_category": "non_disclosure",
    "rejection_reason_text": "non-disclosure of pre-existing Hypertension and Type 2 Diabetes", "rejection_clause_cited": "Clause 6.2",
    "rejection_date": "2026-09-02", "fraud_alleged": False, "eligible_room_rent_per_day": 0, "actual_room_rent_per_day": 0,
    "bill_items": [], "uncertain_fields": [],
}


def test_full_flow(monkeypatch):
    monkeypatch.setattr(gemini, "extract", lambda parts: dict(EXTRACTED))
    monkeypatch.setattr(gemini, "gate", lambda parts: GateResult(category=Category.NON_DISCLOSURE, confidence=0.93,
                                                                  reason_is_specific=0.9, fraud_alleged=0.02, is_claim_decision=0.97))
    png = open("samples/sample_moratorium.png", "rb").read()
    r = client.post("/api/extract", files=[("files", ("x.png", png, "image/png"))], data={"cover_type": "private", "consent": "true"})
    assert r.status_code == 200, r.text
    ex = r.json()
    assert ex["facts"]["rejection_category"] == "non_disclosure" and ex["gate"]["needs_user_confirmation"] is False
    assert ex["facts"]["eligible_room_rent_per_day"] == 5000   # 1% of SI from the policy library

    def boom(*a, **k):
        raise gemini.GeminiUnavailable("offline")
    monkeypatch.setattr(gemini, "explain", boom)       # prove the template fallback works
    r = client.post("/api/analyze", json={"facts": ex["facts"], "gate": ex["gate"], "language": "kn"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["verdict"]["tier"] == "strong_case"
    assert any(f["id"] == "moratorium_reached" for f in out["verdict"]["findings"])
    assert out["letter_source"] == "template" and "Ombudsman" in out["letter"]
    assert client.get("/api/insights").json()["cases"] >= 1


def test_consent_required():
    r = client.post("/api/extract", files=[("files", ("x.png", b"123", "image/png"))], data={"cover_type": "private"})
    assert r.status_code == 400


def test_bad_file_type():
    r = client.post("/api/extract", files=[("files", ("x.exe", b"123", "application/octet-stream"))],
                    data={"cover_type": "private", "consent": "true"})
    assert r.status_code == 415


def test_health_and_rules():
    assert client.get("/api/health").json()["ok"] is True
    assert "MORATORIUM_60M" in client.get("/api/rules").json()
    assert "CAUSAL_NEXUS_PED" in client.get("/api/rules").json()
    assert len(client.get("/api/ombudsman-offices").json()) == 18
    assert client.get("/").status_code == 200


def test_pii_redacted_before_explain_and_insights_deduped(monkeypatch):
    seen_payloads = []

    def fake_explain(payload, language):
        seen_payloads.append(payload)
        return {
            "summary_en": "Strong case for [PATIENT_NAME].",
            "summary_local": "Strong case for [PATIENT_NAME].",
            "appeal_letter": "Dear GRO, claim [CLAIM_NUMBER] policy [POLICY_NUMBER] for [PATIENT_NAME].",
            "missing_info": [],
        }

    monkeypatch.setattr(gemini, "explain", fake_explain)
    monkeypatch.setattr(gemini, "lookup_policy_live", lambda *a, **k: {})
    req = {"facts": {**EXTRACTED, "insurer": "ICICI Lombard General Insurance Co. Ltd."}, "language": "en"}
    r1 = client.post("/api/analyze", json=req)
    assert r1.status_code == 200, r1.text
    j1 = r1.json()
    # PII must NOT have reached Gemini, yet MUST be restored in the final letter
    assert "Ramesh Kumar" not in str(seen_payloads[0])
    assert "CLM-26-118734" not in str(seen_payloads[0])
    assert "Ramesh Kumar" in j1["letter"] and "CLM-26-118734" in j1["letter"]
    assert j1["gro_email"] == "customersupport@icicilombard.com"
    assert len(j1["calendar_links"]) >= 1

    # Re-submitting identical case must deduplicate insights
    before = client.get("/api/insights").json()["cases"]
    r2 = client.post("/api/analyze", json=req)
    assert r2.status_code == 200
    after = client.get("/api/insights").json()["cases"]
    assert after == before


def test_translate_endpoint(monkeypatch):
    monkeypatch.setattr(gemini, "translate_verdict", lambda p, lang: {**p, "headline": "ಕನ್ನಡ ತೀರ್ಮಾನ"})
    r = client.post("/api/translate", json={"language": "kn", "headline": "Strong case", "summary": "Test"})
    assert r.status_code == 200 and r.json()["headline"] == "ಕನ್ನಡ ತೀರ್ಮಾನ"


def test_text_upload_and_renamed_pdf_fallback(monkeypatch):
    seen_parts = []

    def fake_extract(parts):
        seen_parts.append(parts)
        return dict(EXTRACTED)

    monkeypatch.setattr(gemini, "extract", fake_extract)
    monkeypatch.setattr(gemini, "gate", lambda parts: GateResult(category=Category.DEDUCTION, confidence=0.9))

    # Plain .txt works
    r1 = client.post("/api/extract", files=[("files", ("case.txt", b"Claim rejected under clause 4.1", "text/plain"))],
                     data={"cover_type": "private", "consent": "true"})
    assert r1.status_code == 200
    assert seen_parts[-1][0]["type"] == "text"

    # Text renamed to .pdf works instead of crashing Gemini with 400
    r2 = client.post("/api/extract", files=[("files", ("policy.pdf", b"Complaint No. GI-1634/2011-2012", "application/pdf"))],
                     data={"cover_type": "private", "consent": "true"})
    assert r2.status_code == 200
    assert seen_parts[-1][0]["type"] == "text"

    # Truly corrupt binary PDF gets clean 400
    r3 = client.post("/api/extract", files=[("files", ("broken.pdf", b"\x00\x01\x02corrupt", "application/pdf"))],
                     data={"cover_type": "private", "consent": "true"})
    assert r3.status_code == 400
