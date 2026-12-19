#!/usr/bin/env bash
# One-command deployment for CareLedger -> BigQuery GIS + Cloud Run (Google Cloud Agents for Impact)
# Usage:
#   GOOGLE_CLOUD_PROJECT=<your-gcp-project> GOOGLE_API_KEY=<your-key> bash scripts/deploy_cloud_run.sh

set -euo pipefail

PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-${BIGQUERY_PROJECT:-}}"
REGION="${GOOGLE_CLOUD_LOCATION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-careledger}"
DATASET="${BIGQUERY_DATASET:-careledger}"
GEMINI_MODEL="${GEMINI_MODEL:-gemini-3.5-flash-lite}"

if [[ -z "${PROJECT_ID}" ]]; then
  echo "ERROR: Set GOOGLE_CLOUD_PROJECT (or BIGQUERY_PROJECT) before running." >&2
  exit 1
fi

echo "==> Configuring gcloud project: ${PROJECT_ID} (${REGION})"
gcloud config set project "${PROJECT_ID}"

echo "==> Enabling Google Cloud APIs (BigQuery, Cloud Run, Cloud Build, Vertex AI, Artifact Registry)..."
gcloud services enable \
  bigquery.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  aiplatform.googleapis.com \
  artifactregistry.googleapis.com

echo "==> Deploying CareLedger BigQuery GIS tables (live USAspending.gov + AFCARS + CDC SVI + SAMHSA)..."
BIGQUERY_PROJECT="${PROJECT_ID}" BIGQUERY_DATASET="${DATASET}" uv run python scripts/deploy_bigquery.py

echo "==> Building and deploying CareLedger to Cloud Run..."
ENV_VARS="DATA_BACKEND=bigquery,BIGQUERY_PROJECT=${PROJECT_ID},BIGQUERY_DATASET=${DATASET},GEMINI_MODEL=${GEMINI_MODEL}"
if [[ -n "${GOOGLE_API_KEY:-}" ]]; then
  ENV_VARS="${ENV_VARS},GOOGLE_API_KEY=${GOOGLE_API_KEY},GOOGLE_GENAI_USE_VERTEXAI=FALSE"
else
  ENV_VARS="${ENV_VARS},GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=${PROJECT_ID},GOOGLE_CLOUD_LOCATION=${REGION}"
fi

gcloud run deploy "${SERVICE_NAME}" \
  --source . \
  --region "${REGION}" \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --set-env-vars "${ENV_VARS}"

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" --region "${REGION}" --format='value(status.url)')"
echo ""
echo "CareLedger deployed live at: ${SERVICE_URL}"
echo "Verify health: ${SERVICE_URL}/api/health"
