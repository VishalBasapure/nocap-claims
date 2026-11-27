#!/usr/bin/env bash
# Deploy NoCap Claims to Cloud Run. Prereqs: gcloud auth login; billing enabled on the project.
set -euo pipefail
PROJECT="${PROJECT:-$(gcloud config get-value project)}"
REGION="${REGION:-asia-south1}"     # Mumbai, closest to Bengaluru
SERVICE="${SERVICE:-nocap-claims}"

gcloud services enable run.googleapis.com cloudbuild.googleapis.com secretmanager.googleapis.com firestore.googleapis.com --project "$PROJECT"

# Store the Gemini key in Secret Manager once (prompts for the value):
if ! gcloud secrets describe gemini-api-key --project "$PROJECT" >/dev/null 2>&1; then
  read -rsp "Paste GEMINI_API_KEY: " KEY; echo
  printf "%s" "$KEY" | gcloud secrets create gemini-api-key --data-file=- --project "$PROJECT"
fi
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')
gcloud secrets add-iam-policy-binding gemini-api-key --project "$PROJECT" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor" >/dev/null

gcloud run deploy "$SERVICE" --source . --project "$PROJECT" --region "$REGION" \
  --allow-unauthenticated --memory 1Gi --timeout 120 --max-instances 5 \
  --set-secrets GEMINI_API_KEY=gemini-api-key:latest \
  --set-env-vars NOCAP_USE_FIRESTORE=1

echo "Live URL:"; gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format='value(status.url)'
