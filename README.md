# NoCap Claims

**An AI agent that fights rejected health-insurance claims in India.** Snap the insurer's letter. NoCap checks it against IRDAI rules in code, drafts the appeal, and shows where to complain next and by when, in Kannada, Hindi or English.

Built with Gemini 4 at the Gemini 4 Sprint, Bengaluru. Agent context: see [`GEMINI.md`](GEMINI.md).

## Run locally (5 minutes)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # paste your GEMINI_API_KEY from Google AI Studio
uvicorn app.main:app --reload --port 8080 --env-file .env
# open http://localhost:8080 and click a sample
```
Run tests: `pytest -q` (24 tests; Gemini is stubbed only in tests).

## Deploy to Cloud Run
```bash
gcloud auth login && gcloud config set project YOUR_PROJECT
./deploy.sh            # stores the key in Secret Manager, deploys to asia-south1, prints the URL
```

## How it works
| Step | Component | Model / tech |
|---|---|---|
| Is this a claim decision? What kind of rejection? How sure? | `gemini.gate` | Gemini Decision 1 (Decisions API, calibrated confidence) |
| Read dates, amounts, UIN, bill lines from photos/PDFs | `gemini.extract` | Gemini 4 Hydrogen, JSON-schema output |
| Look up waiting periods and limits by product UIN | `policy_library` | `data/policies.json` |
| **User confirms or edits facts** | UI step 2 | human in control |
| Waiting-period caps, 5-year rule, illegal deductions, Rule 14 deadlines | `rules/engine.py`, `routing.py` | **plain Python, every number shown** |
| Plain-language summary + appeal letter | `gemini.explain` | Gemini 4 Neon (thinking high) |
| **User approves the letter** | UI step 3 | human in control |
| Read verdict aloud | `gemini.speak` | Gemini 3.8 Flash TTS (kn-IN / hi-IN) |
| Anonymous insights by insurer and reason | `insights.py` | memory or Firestore |

## API
- `POST /api/extract` multipart: `files[]` (1-5 images/PDFs), `cover_type` (private|employer|pmjay), `consent=true`
- `POST /api/analyze` JSON: `{facts, gate, language}` -> verdict, findings, escalation, letter
- `POST /api/speak` JSON: `{text, language}` -> base64 audio
- `GET /api/rules`, `/api/policies`, `/api/insights`, `/api/health`

## Data and helper scripts
- `data/policies.json`: policy library by IRDAI UIN. Includes real **Arogya Sanjeevani** entries (ICICI Lombard verified against its public wording).
- `scripts/add_policy_from_pdf.py wording.pdf --url ...`: Gemini drafts a library entry from any insurer's policy PDF; a human verifies.
- `scripts/ombudsman_eval.py awards/*.pdf`: scores the engine against real Insurance Ombudsman awards (cioins.co.in).

## Samples (fictional, watermarked)
- `samples/sample_moratorium.png`: non-disclosure rejection after 65 months of cover -> strong case (5-year rule)
- `samples/sample_deduction.png`: Rs 31,000 cut from medicines, implants and diagnostics -> illegal proportionate deduction
- `samples/sample_valid_cataract.png`: cataract inside its 24-month waiting period -> looks valid (we say don't appeal)

Not legal or medical advice. Rules and sources are listed at `/api/rules`.
