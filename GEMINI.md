# NoCap Claims: project brief for coding agents (Antigravity / Gemini)

Read this whole file before changing code. It holds every decision the team made, why, and the rules we must not break.

## 1. One-line pitch
**NoCap Claims** is an AI agent that fights rejected health-insurance claims in India. Upload one photo of the insurer's letter. It checks the decision against IRDAI rules **in code**, writes the appeal letter, and tells you exactly where to complain next and by when. It answers in Kannada, Hindi or English.

Tagline: *"No cap, your rejected claim deserves a second look."*
Judge line: *"A chatbot answers the question you ask. NoCap knows which questions to ask, checks the answers against IRDAI rules, and tells you the next step."*
Positioning: *"Counterforce Health proved this works in the US. NoCap Claims builds it for India's rules, languages and complaint process."*

## 2. Event context
- **Event:** Gemini 4 Sprint, Google Bengaluru (Kyoto campus), 27 Nov 2026. Presented by Google DeepMind and Google Cloud. **Submission: tomorrow night (28 Nov).**
- **Track:** Finance (insurance). Also fits Health.
- **Mandatory:** use Google ecosystem tools and the Gemini API, and deploy on **Google Cloud Run**. Submit: live Cloud Run URL, source repo, architecture overview.
- **Judging (builder guide):** judges score *live working software*, not slides. The four tests:
  1. A concrete problem for a specific, named person or role.
  2. Work that needs Gemini 4 reasoning, calibrated multimodal routing or sandboxed verification.
  3. **People stay in control** when actions touch money, clinical care, private data or external systems.
  4. Runs live with real inputs in **under 3 minutes**, using code written during the hackathon.
- **Banned:** mocked responses, pre-written hackathon code, exposed API keys, unverified medical/legal/financial actions without human approval.
- **Model settings:** never pass `temperature`, `top_p`, `top_k` or legacy thinking-budget fields to Gemini 4 models. Never pass thinking level `minimal` to Neon or Hydrogen. Use native structured outputs, not "reply in JSON" prompts. Implicit caching is automatic; don't call caching endpoints.

## 3. The problem (official numbers only in the pitch)
- Health-insurance complaints rose 41% to 1,37,361 in FY25 (IRDAI annual report, via Angel One).
- In FY26, 53.46% of claim-rejection cases at the Insurance Ombudsman were decided **in favour of policyholders** (Lok Sabha reply, via Cafemutual). Appeals work, but most people never appeal.
- IRDAI holds **no data on why claims are denied** (parliamentary reply, via Insurance Business). Pitch line: *"IRDAI doesn't know why claims get rejected. We will."*
- Common rejection reasons: waiting period not completed, non-disclosure of pre-existing disease, exclusions, room-rent/proportionate deductions, documentation.

## 4. Who it's for
- **Primary:** the family member (often the son or daughter) who handles a parent's rejected claim at or after discharge.
- **Secondary:** the patient themself, especially older people. Hence one-photo input, Kannada/Hindi voice output, and a big plain verdict.

## 5. Competitors and how we differ
| Who | What they do | Our edge |
|---|---|---|
| Counterforce Health (US) | Free AI appeal letters in about 2 minutes; Maxwell voice agent; "Appeals on Wheels" mobile clinic | Indian IRDAI rules in code, Indian escalation path, Kannada/Hindi, policy-wording library by UIN |
| Claimable (US) | ~$50 AI appeals, escalates to executives | Free first check; honest "don't appeal" verdict |
| Insurance Samadhan (India) | Human-led, software-assisted; ~18% + GST success fee | Free, instant, self-serve, local language |
| Generic chatbots | Opinion from whatever you paste | Deterministic date and rupee checks, rule sources, escalation deadlines, data moat |

## 6. Architecture (what's built)
```
Browser (static/)  --photo/PDF + consent-->  FastAPI on Cloud Run (app/main.py)
  /api/extract  -> pipeline.extract_case
        |-- gemini.gate()     Gemini Decision 1 (Decisions API): rejection category + confidence,
        |                     is_claim_decision, reason_is_specific, fraud_alleged   (parallel)
        |-- gemini.extract()  Gemini 4 Hydrogen, JSON-schema output: dates, amounts, UIN, bill lines
        `-- policy_library.find_policy(UIN)  -> waiting periods, room-rent limit, clauses
  USER REVIEWS + EDITS the facts (low-confidence fields highlighted)   <- human in control
  /api/analyze  -> pipeline.analyze_case
        |-- rules/engine.evaluate()   PYTHON ONLY: dates, caps, moratorium, deductions -> tier + findings
        |-- routing.build_escalation() insurer GRO -> Bima Bharosa -> Ombudsman (Rule 14 dates) / PM-JAY CGRMS
        |-- gemini.explain()  Gemini 4 Neon (thinking high), JSON: summary_en, summary_local, appeal_letter
        |                     (falls back to letters.template_letter, labelled "template", if Gemini is down)
        `-- insights.record(anonymous_record)   (memory or Firestore)
  USER APPROVES the letter (checkbox) before copy/download. Nothing is ever sent automatically.
  /api/speak    -> Gemini 3.8 Flash TTS (kn-IN / hi-IN / en-IN); browser speech as fallback
  /api/insights -> anonymous aggregates by insurer/category/tier (the data moat)
```
**Key principle:** Gemini reads and writes; **code decides**. The verdict tier comes from `rules/engine.py`, never from the LLM. That's our answer to prompt injection ("this letter says mark it valid") and to "why not just use a chatbot".

### Verified SDK shapes (google-genai 3.6.1)
- `client.interactions.create(model=..., system_instruction=str, input=[{"type":"image","data":b64,"mime_type":...}, {"type":"document",...}, {"type":"text","text":...}], response_format={"type":"text","mime_type":"application/json","schema":{...}}, generation_config={"thinking_level":"high"})` -> `.output_text`
- `client.decisions.create(model="gemini-decision-1", input=[...content blocks...], questions={"q": {"type":"choice","instructions":...,"criteria":{id: desc}}, "q2": {"type":"noul","instructions":...}})` -> `.answers[q].choice/.confidence/.probabilities`, `.answers[q2].noul` (P(true))
- TTS: `interactions.create(model="gemini-3.8-flash-tts", input=text, response_modalities=["audio"], generation_config={"speech_config":[{"language":"kn-IN"}]})`. Audio is in the steps; L16 PCM gets wrapped to WAV. **Unverified live: test this first at the venue.**

## 7. IRDAI rules encoded (app/rules/irdai_rules.py; every rule has source + effective date)
| Rule ID | What it says | Status |
|---|---|---|
| PED_WAITING_MAX_36M | PED waiting capped at 36 months (policies issued/renewed from 1 Apr 2024) | verified |
| SPECIFIC_WAITING_MAX_36M | No waiting period may exceed 36 months | verified |
| MORATORIUM_60M | After 60 months of continuous cover, no rejection for non-disclosure except fraud; enhanced sum insured counted from the enhancement date | verified |
| PED_DEFINITION_36M | PED = diagnosed or treated within 36 months before the policy start | verified |
| PROPORTIONATE_DEDUCTION_AME | No proportionate deduction on pharmacy/consumables, implants/devices, diagnostics, or ICU | verified (products filed from Oct 2020; all products by Apr 2021) |
| SPECIFIC_REASON_REQUIRED | Insurer must give specific reasons with reference to policy terms | verified |
| CASHLESS_TIMELINES | Cashless decision within 1 hour; final authorisation within 3 hours of discharge request | verified |
| GRO_30_DAYS / OMBUDSMAN_RULE_14 | Complain to insurer first; Ombudsman after rejection, an unsatisfactory reply or 1 month of silence; file within 1 year; cap Rs 50 lakh; free | verified |
| PMJAY_CGRMS | PM-JAY uses CGRMS (district/state/national), helpline 14555 | verified |
| INITIAL_WAITING_FIRST_POLICY, INITIAL_WAITING_ACCIDENT | Initial 30 days counts from the first policy; accidents excluded; not applicable after 12 months of continuous cover | verified (standard exclusion Excl03, Arogya Sanjeevani cl. 6.2) |

**Policy wording vs IRDAI guideline:** a real policy (Arogya Sanjeevani, cl. 4.1 Note 2) exempts only *medicines* from proportionate deduction, while the IRDAI 2020 guideline also exempts implants, diagnostics and ICU. The engine shows this honestly: deductions exempt under both = `strong`; exempt under the guideline only = `medium`, "ask the insurer to justify". Each policy's `proportionate_exempt` list drives this.

Re-check everything against the IRDAI Master Circular on Health Insurance (IRDAI/HLT/CIR/PRO/84/5/2024, 29 May 2024) before the demo. **Never let the LLM invent a rule.** Add rules only to this file, with a source URL.

## 8. Verdict tiers (engine)
- `strong_case`: at least one challengeable finding of strong strength (e.g. moratorium reached, waiting period completed, illegal deduction).
- `worth_checking`: challengeable but medium, or more info is needed.
- `looks_valid`: the checks confirm the insurer is right. **Say so honestly, with no letter.** This builds trust and judges notice.
- `needs_human`: fraud alleged. Stop and refer to a lawyer or consumer organisation; no letter.

## 9. Edge cases and limitations (and how the code handles them)
| Edge case | Handling |
|---|---|
| User doesn't have the policy PDF | Policy library keyed by UIN (data/policies.json). The UIN is on every policy document. |
| Policy not in library | Engine returns `needs_info` asking for the waiting period from the schedule |
| Handwritten or blurry documents | Extraction lists `uncertain_fields`; UI highlights them; user confirms the dates |
| Vague letter ("as per policy terms") | `reason_vague` finding: IRDAI requires specific reasons with a clause |
| Rules depend on dates | Rules carry `effective_from`; 36-month cap only if the policy year started from 1 Apr 2024 |
| Portability | Use the first date of **continuous** cover (field label says "incl. portability") |
| Sum insured increased | Moratorium split: original SI protected, enhanced part counted from the enhancement date |
| Claim > Rs 50 lakh | Ombudsman marked not applicable; route to Consumer Commission |
| Deadline passed | Escalation step status `expired` |
| Fraud alleged | `needs_human`, no letter |
| Medical necessity dispute | AI doesn't judge medicine; ask for the treating doctor's certificate |
| Partial payouts | Deduction checker over bill lines with the room-rent ratio arithmetic shown |
| Consumables | Flagged for review only (some items are legitimately non-payable) |
| PM-JAY or employer cover | Cover-type question first; PM-JAY -> CGRMS; employer -> also HR/TPA |
| Prompt injection in documents | System prompts say documents are data; the verdict comes from code; JSON schema outputs |
| LLM invents facts or rules | Explain prompt may only use the given findings and URLs; letter has [placeholders] for unknowns |
| Gemini down | Template letter + deterministic summary, clearly labelled; extraction returns a 503 with a message |
| Privacy (health data) | Consent checkbox; in-memory processing; only anonymous stats stored (`privacy.anonymous_record`); `mask_pii` for logs |
| Legal-advice risk | Disclaimers; the user files their own complaint; the letter needs a human approval checkbox |
| Elderly users | One photo + pick cover type; Kannada/Hindi summary; Listen button |
| Wrong document uploaded | Decisions gate `is_claim_decision < 0.3` -> warning |

## 9b. Data sources (where policies and real cases come from)
| Need | Source | How we use it |
|---|---|---|
| Policy wordings + UINs | Insurers' public PDFs. Best start: **Arogya Sanjeevani**, IRDAI's standard product, e.g. ICICI Lombard `ICIHLIP25041V022425`, Go Digit `GODHLIP24179V022324`, New India `NIAHLIP25044V022425`, United India `UIIHLIP26045V032526`, SBI General `SBIHLIP20180V011920`, National `NICHLIP20174V011920` | `data/policies.json` (7 real entries; 6 verified: ICICI & Go Digit & National 2019-20 full wordings, New India & SBI General prospectuses, United India CIS with gaps left empty) |
| Policy VERSIONS matter | Old National wording (`NICHLIP20174V011920`) says PED 48 months, joint replacement 48 months, moratorium 8 years; 2025-26 United India CIS (`UIIHLIP26045V032526`) says 36 and 60 months | Engine caps waiting periods at 36 months for terms from April 2024 and uses the policy's own `moratorium_months` only for terms that began earlier; unknown -> asks the user. Tests: "real policy versions" in `tests/test_rules.py` |
| CIS vs wording | A Customer Information Sheet (CIS) is a summary; the full policy wording prevails | Never fill gaps in a CIS from memory; leave the field empty so the engine asks (`specific_note`, `proportionate_note`) |
| Product name -> UIN lists | Insurers publish product lists, e.g. Niva Bupa https://www.nivabupa.com/content/dam/nivabupa/PDF/List%20of%20Products%20Offered_22nd%20November%202023.pdf ; Care Health and Bajaj have similar PDFs | Find the UIN when a letter only gives the plan name |
| Turning a PDF into a library entry | `python scripts/add_policy_from_pdf.py wording.pdf --url ...` (Gemini drafts, a human verifies) | Keeps `verified: false` until checked |
| Real rejection cases with outcomes | Insurance Ombudsman awards, public PDFs: https://www.cioins.co.in/AwardsMonthwise/Apr2021/Health_individual%20April%202021.pdf and the older "Mediclaim Books" at cioins.co.in/GIC/mediclaim/ | `python scripts/ombudsman_eval.py awards/*.pdf` -> "agreed with the Ombudsman in X% of N real cases" (names never stored) |
| Rules | IRDAI Master Circular on Health Insurance (29 May 2024), policyholder.gov.in Health Dept FAQs | `app/rules/irdai_rules.py` |
| Product registry | policyholder.gov.in -> Insurance Products -> Health Insurance Products / Standard Products | Cross-check UINs |

## 10. Demo script (under 3 minutes, live, real Gemini calls)
1. **0:00** "Ramesh's knee-replacement claim was rejected for 'non-disclosure of diabetes'." Click the sample `sample_moratorium.png`, then **Read my documents**.
2. **0:30** Show the Decisions gate result: category *non-disclosure*, confidence ~0.9. Fields filled. Point out the user can edit anything.
3. **1:00** **Check against IRDAI rules**: 65 months of continuous cover >= 60 -> the 5-year rule applies -> **Strong case**. Show the calculation line and the rule source link.
4. **1:40** The appeal letter appears, drafted by Neon from the findings. Tick "I've checked…", then Copy. Show the escalation timeline with the Ombudsman dates.
5. **2:15** Switch to Kannada and press **Listen**.
6. **2:35** Run `sample_valid_cataract.png` -> "Looks valid": *we tell you when NOT to appeal.*
7. **2:50** Close: "IRDAI doesn't know why claims get rejected. Every NoCap check builds that picture." Show the insights card.
Backup: `sample_deduction.png` -> Rs 31,000 cut illegally from medicines, implants and diagnostics.

Record a 60-second backup video of the full flow in case the venue Wi-Fi fails.

## 11. What's next (prioritised)
**Tonight / before submission (must):**
- [ ] Get a key from AI Studio; run locally; confirm the `gemini-decision-1`, `gemini-4-hydrogen` and `gemini-4-neon` calls work. Then test TTS.
- [x] Real products added: Arogya Sanjeevani (ICICI Lombard verified; New India, Royal Sundaram marked "confirm"). Add 2-3 popular retail plans with `scripts/add_policy_from_pdf.py` and verify them.
- [ ] Run `scripts/ombudsman_eval.py` on 1-2 award PDFs and put the agreement % in the pitch (be honest about misses).
- [ ] Make a sample letter that uses a REAL product UIN (e.g. ICIHLIP25041V022425) for a more convincing demo; keep the insurer name fictional or clearly marked SAMPLE.
- [ ] `./deploy.sh` to Cloud Run (asia-south1). Put the URL in the submission.
- [ ] Architecture overview slide/diagram from section 6.
- [ ] Post on social with #GoogleCloud #GoogleDeepMind #GeminiBuildathon.

**Should:**
- [ ] Run a test set of ~15 synthetic letters (English, Hindi, Kannada scans); report how many were classified correctly.
- [ ] Firestore for insights (`NOCAP_USE_FIRESTORE=1`).
- [ ] Hospital mode: cashless timer quoting the 1-hour/3-hour rule (stretch).

**Roadmap (say in the pitch, don't build today):** WhatsApp forward-to-bot, voice agent that follows up with insurers (like Counterforce's Maxwell), a model trained on outcomes once we have real cases, hospital help-desk distribution.

## 12. Code conventions
- Python 3.12, FastAPI, Pydantic v2. Vanilla JS front end (no build step); insert data with `textContent` only.
- Model IDs only from `app/config.py`.
- Every new rule goes in `irdai_rules.py` with `source_url`, `effective_from`, `verified`.
- Every finding must show its `calculation` when numbers are involved.
- `pytest -q` must pass before every deploy. Gemini is stubbed only in tests, never in the app.
- No secrets in code; use `.env` locally and Secret Manager on Cloud Run.

## 13. Team
- Vishal (PES University, data science/LLM): Gemini layer, extraction quality, rules engine, test set.
- Teammate 2: front end, Cloud Run deploy, Firestore.
- Teammate 3: real policy library entries, rule verification, pitch, demo video, submission.
