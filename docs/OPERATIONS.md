# MDF Agent 2: Operations Runbook

This document provides operational procedures for the Troubled Loan Notice Agent. For system architecture, see [ARCHITECTURE.md](ARCHITECTURE.md). For technical decision rationale, see [DECISIONS.md](DECISIONS.md).

---

## Quick Reference

### Service URLs

| Service | URL |
|---------|-----|
| API Gateway | `https://mdf-notice-gateway-7gd2yddj.uc.gateway.dev` |
| Cloud Run (direct) | `https://mdf-notice-api-584168689207.us-central1.run.app` |
| Health Check | `GET /api/health` |

### GCP Resources

| Resource | Value |
|----------|-------|
| Project | `deskmates-platform` |
| Region | `us-central1` |
| Cloud Run Service | `mdf-notice-api` |
| API Gateway | `mdf-notice-gateway` |
| API | `mdf-notice-api` |
| Current API Config | `mdf-notice-config-v3` |

### Quick Commands

```bash
# Health check
curl https://mdf-notice-gateway-7gd2yddj.uc.gateway.dev/api/health

# View recent logs
gcloud run logs read mdf-notice-api --region us-central1 --limit 50

# Tail logs in real-time
gcloud run logs tail mdf-notice-api --region us-central1

# Check service status
gcloud run services describe mdf-notice-api --region us-central1
```

---

## Deployment Operations

### Standard Redeployment (From Source)

Use this for code changes, bug fixes, or dependency updates.

```bash
cd ~/Projects/mdf-notice-agent

# Deploy from source (builds container automatically)
gcloud run deploy mdf-notice-api \
  --source . \
  --project deskmates-platform \
  --region us-central1 \
  --allow-unauthenticated

# Verify deployment
curl https://mdf-notice-api-584168689207.us-central1.run.app/api/health
```

**Expected time:** ~5 minutes (build + deploy)

### Updating API Gateway Timeout

The API Gateway timeout is configured in `openapi-gateway.yaml` via the `deadline` field. Current setting: **300 seconds**.

To change the timeout:

```bash
cd ~/Projects/mdf-notice-agent

# 1. Edit openapi-gateway.yaml and update the deadline value
#    x-google-backend:
#      deadline: 300.0  # Change this value

# 2. Create new API config
gcloud api-gateway api-configs create mdf-notice-config-v4 \
  --api=mdf-notice-api \
  --openapi-spec=openapi-gateway.yaml \
  --project=deskmates-platform \
  --backend-auth-service-account=584168689207-compute@developer.gserviceaccount.com

# 3. Update gateway to use new config
gcloud api-gateway gateways update mdf-notice-gateway \
  --api=mdf-notice-api \
  --api-config=mdf-notice-config-v4 \
  --location=us-central1 \
  --project=deskmates-platform
```

### Updating Notice Templates

Templates are baked into the container image. To update:

1. Replace the `.docx` template file(s) in the repository root:
   - `templates/Template_Notice of Breach (#1).docx`
   - `templates/Template_Notice of Default (#2).docx`
   - `templates/Template_Final Notice of Default (#3).docx`

2. Rebuild and redeploy:
   ```bash
   gcloud run deploy mdf-notice-api --source . --project deskmates-platform --region us-central1
   ```

---

## Troubleshooting Guide

### Issue 1: PDF Conversion Fails in Cloud Run

**Symptoms:**
- API returns `pdfs_created: 0` but `documents_created > 0`
- Word documents are generated but PDFs are not
- No error message (silent failure)

**Root Cause:**
LibreOffice is installed at `/usr/bin/soffice` in the Linux container (via `apt-get`), but the application was only checking macOS paths.

**Resolution:**
The fix has been applied in `notices/pdf_conversion.py`. The `soffice_paths` list now includes:
```python
soffice_paths = [
    '/Applications/LibreOffice.app/Contents/MacOS/soffice',  # macOS app
    '/usr/bin/soffice',  # Linux (apt-get install) <-- Added this
    '/usr/local/bin/soffice',  # Homebrew
]
```

**Verification:**
```bash
curl -X POST https://mdf-notice-gateway-7gd2yddj.uc.gateway.dev/api/create-drafts \
  -H "Content-Type: application/json" \
  -d '{"dry_run": false}'

# Response should show pdfs_created > 0
```

**If issue recurs:**
1. Check Cloud Run logs for LibreOffice errors
2. Verify Dockerfile still includes `libreoffice` and `libreoffice-writer`
3. Confirm `notices/pdf_conversion.py` has the `/usr/bin/soffice` path

---

### Issue 2: API Gateway Timeout (504 Errors)

**Symptoms:**
- Request returns `504 Gateway Timeout` after ~30 seconds
- Cloud Run logs show request completed successfully (but after timeout)
- Happens especially on first request after idle period (cold start)

**Root Cause:**
API Gateway default timeout is 15-30 seconds, which is insufficient for:
- Cold start (container spin-up): 10-30 seconds
- PDF conversion: 5-15 seconds per document
- Large batch processing

**Resolution:**
API Gateway timeout is configured via `openapi-gateway.yaml`:
```yaml
x-google-backend:
  address: https://mdf-notice-api-584168689207.us-central1.run.app
  deadline: 300.0  # 300 seconds = 5 minutes
```

**Current configuration:** 300 seconds (as of config v3)

**To verify current timeout:**
```bash
gcloud api-gateway api-configs describe mdf-notice-config-v3 \
  --api=mdf-notice-api \
  --project=deskmates-platform
```

**To update timeout:** See "Updating API Gateway Timeout" section above.

---

### Issue 3: Import Errors After Deployment

**Symptoms:**
```json
{"error": "cannot import name 'parse_csv_file' from 'notices.parser'"}
```

**Root Cause:**
Container image is outdated and contains old code with incorrect imports.

**Resolution:**
Rebuild and redeploy from current source:
```bash
cd ~/Projects/mdf-notice-agent
gcloud run deploy mdf-notice-api --source . --project deskmates-platform --region us-central1
```

**Prevention:**
Always deploy from source (not from cached images) after code changes.

---

### Issue 4: Google API Authentication Failures

**Symptoms:**
- `403 Forbidden` or `401 Unauthorized` from Google Sheets/Gmail APIs
- "Could not load credentials" errors in logs

**Diagnosis:**
```bash
# Check if secrets exist
gcloud secrets list --project=deskmates-platform

# Verify secret versions
gcloud secrets versions list service-account-key --project=deskmates-platform
gcloud secrets versions list oauth-credentials --project=deskmates-platform
gcloud secrets versions list gmail-token --project=deskmates-platform
```

**Resolution:**
Ensure secrets are mounted during deployment:
```bash
gcloud run deploy mdf-notice-api \
  --source . \
  --project deskmates-platform \
  --region us-central1 \
  --set-secrets="/app/credentials/service-account-key.json=service-account-key:latest,/app/credentials/oauth_credentials.json=oauth-credentials:latest,/app/credentials/gmail_token.pickle=gmail-token:latest"
```

---

### Issue 5: Cold Start Latency

**Symptoms:**
- First request after idle period takes 10-30 seconds
- Subsequent requests are fast (~1-2 seconds)

**Root Cause:**
Cloud Run scales to zero when idle. First request triggers container startup, which includes:
- Container image pull
- Python interpreter startup
- LibreOffice initialization

**Mitigation Options:**

1. **Keep warm with scheduled health checks** (recommended):
   Set up Cloud Scheduler to ping `/api/health` every 5 minutes.

2. **Set minimum instances** (increases cost):
   ```bash
   gcloud run services update mdf-notice-api \
     --min-instances=1 \
     --region=us-central1
   ```

3. **Accept latency** (current approach):
   API Gateway timeout is set to 300s to accommodate cold starts.

---

## Monitoring & Logs

### Cloud Run Logs

```bash
# Recent logs (last 50 entries)
gcloud run logs read mdf-notice-api --region us-central1 --limit 50

# Tail logs in real-time
gcloud run logs tail mdf-notice-api --region us-central1

# Filter for errors only
gcloud run logs read mdf-notice-api --region us-central1 --limit 100 \
  --filter="severity>=ERROR"

# Logs from specific time range
gcloud run logs read mdf-notice-api --region us-central1 \
  --filter="timestamp >= \"2026-02-01T00:00:00Z\""
```

### Key Log Patterns

| Pattern | Meaning |
|---------|---------|
| `Starting Uvicorn` | Container startup |
| `POST /api/process-csv` | CSV processing request |
| `POST /api/create-drafts` | Draft generation request |
| `Successfully created draft` | Gmail draft created |
| `PDF conversion failed` | LibreOffice issue |
| `Error reading from Sheets` | Google Sheets API issue |

### Business-Level Audit Log

The Google Sheets "Audit Log" tab tracks:
- Timestamp of each action
- Batch ID for traceability
- Loan ID affected
- Action taken (DRAFT_CREATED, etc.)

**Spreadsheet ID:** `1grpZ93PwzyNrCG54080qv27JUrHgVFrYiLrHwTHqLNo`

---

## Incident Response Playbook

### Step 1: Verify the Issue

```bash
# Check health endpoint
curl https://mdf-notice-gateway-7gd2yddj.uc.gateway.dev/api/health

# Expected response:
# {"status": "healthy", "timestamp": "..."}
```

### Step 2: Check Cloud Run Logs

```bash
gcloud run logs read mdf-notice-api --region us-central1 --limit 100
```

Look for:
- Error messages
- Stack traces
- Failed API calls

### Step 3: Test Direct Cloud Run URL

Bypass API Gateway to isolate the issue:
```bash
curl https://mdf-notice-api-584168689207.us-central1.run.app/api/health
```

- If direct works but gateway fails → API Gateway issue
- If both fail → Cloud Run issue

### Step 4: Check Recent Deployments

```bash
gcloud run revisions list --service=mdf-notice-api --region=us-central1
```

### Step 5: Rollback if Needed

```bash
# List revisions
gcloud run revisions list --service=mdf-notice-api --region=us-central1

# Route traffic to previous revision
gcloud run services update-traffic mdf-notice-api \
  --to-revisions=PREVIOUS_REVISION_NAME=100 \
  --region=us-central1
```

---

## Maintenance Tasks

### Rotating API Keys

1. **GCP API Key** (for API Gateway):
   - Generate new key in GCP Console → APIs & Services → Credentials
   - Update n8n workflows with new key
   - Delete old key after verification

2. **Application API Key** (X-API-Key header):
   - Update in Cloud Run environment variables
   - Update n8n workflows
   - Redeploy

### Clearing Test Data

To reset the Review Queue for a fresh demo:

```bash
# Use the reset script
python scripts/reset_for_demo.py
```

Or manually clear rows in the Google Sheets Review Queue tab.

### Updating Dependencies

```bash
cd ~/Projects/mdf-notice-agent

# Update requirements
pip install --upgrade -r api/requirements.txt

# Update requirements.txt with new versions
pip freeze > api/requirements.txt

# Rebuild and redeploy
gcloud run deploy mdf-notice-api --source . --project deskmates-platform --region us-central1
```

---

## Related Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - System design and component details
- [DECISIONS.md](DECISIONS.md) - Technical decision records (ADRs)
- [README.md](../README.md) - Quick start guide
- [API_QUICKSTART.md](API_QUICKSTART.md) - API endpoint reference

---

*Last Updated: February 2026*
*Maintained by: nuDesk (sean@nudesk.ai)*
