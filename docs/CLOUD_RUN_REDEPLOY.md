# Cloud Run Redeployment Guide

## Issue Fixed
The deployed version had an incorrect import: `parse_csv_file` instead of `parse_csv`.

The current codebase has the correct imports:
```python
from notices.parser import parse_csv, detect_anomalies, classify_notice_type
```

## Deployment Information
- **Project:** deskmates-platform
- **Region:** us-central1
- **Service:** mdf-notice-api
- **Image:** us-central1-docker.pkg.dev/deskmates-platform/mdf-agent/mdf-notice-api:latest

## Redeploy Commands

### Option 1: Deploy from Local Machine

```bash
# 1. Navigate to repository
cd "/Users/seansalas/Library/CloudStorage/GoogleDrive-sean@nudesk.ai/Shared drives/Clients/Mission Driven Finance (MDF)/AI Development/Troubled Loan Notice Agent/Claude Code Repository"

# 2. Set project
gcloud config set project deskmates-platform

# 3. Build and push new image
gcloud builds submit --tag us-central1-docker.pkg.dev/deskmates-platform/mdf-agent/mdf-notice-api:latest

# 4. Deploy to Cloud Run
gcloud run deploy mdf-notice-api \
  --image us-central1-docker.pkg.dev/deskmates-platform/mdf-agent/mdf-notice-api:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 900 \
  --set-secrets="/app/credentials/service-account-key.json=service-account-key:latest,/app/credentials/oauth_credentials.json=oauth-credentials:latest,/app/credentials/gmail_token.pickle=gmail-token:latest"

# 5. Get service URL
gcloud run services describe mdf-notice-api --region us-central1 --format 'value(status.url)'
```

### Option 2: Deploy from Zip File

If deploying from another machine:

```bash
# 1. Extract the zip
unzip cloud-run-deploy.zip -d mdf-deploy
cd mdf-deploy

# 2. Set project
gcloud config set project deskmates-platform

# 3. Build and push
gcloud builds submit --tag us-central1-docker.pkg.dev/deskmates-platform/mdf-agent/mdf-notice-api:latest

# 4. Deploy (same command as above)
gcloud run deploy mdf-notice-api \
  --image us-central1-docker.pkg.dev/deskmates-platform/mdf-agent/mdf-notice-api:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 900 \
  --set-secrets="/app/credentials/service-account-key.json=service-account-key:latest,/app/credentials/oauth_credentials.json=oauth-credentials:latest,/app/credentials/gmail_token.pickle=gmail-token:latest"
```

## Test After Deployment

```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe mdf-notice-api --region us-central1 --format 'value(status.url)')

# Test health endpoint
curl $SERVICE_URL/api/health

# Test review queue endpoint (if you have the CSV file deployed)
curl -X POST $SERVICE_URL/api/review-queue \
  -H "Content-Type: application/json" \
  -d '{"csv_filename": "MDF Troubled Loan Schedule_1.csv"}'
```

## Verify Import Fix

After deployment, the API should no longer show the error:
```
{"error":"cannot import name 'parse_csv_file' from 'notices.parser'"}
```

Instead, it should either:
- Return a 404 if CSV file doesn't exist (expected in Cloud Run)
- Successfully process the CSV if file is available

## Troubleshooting

### View Logs
```bash
gcloud run logs read mdf-notice-api --region us-central1 --limit 50
```

### Tail Logs
```bash
gcloud run logs tail mdf-notice-api --region us-central1
```

### Check Service Status
```bash
gcloud run services describe mdf-notice-api --region us-central1
```

### Common Issues

**Issue:** CSV file not found
- **Solution:** The CSV needs to be uploaded or mounted. Cloud Run is stateless, so files aren't persisted.
- **Alternative:** Modify the API to accept CSV content in the request body instead of a filename.

**Issue:** Secrets not mounted
- **Solution:** Verify secrets exist in Secret Manager:
  ```bash
  gcloud secrets list
  gcloud secrets versions access latest --secret=service-account-key
  ```

**Issue:** Build fails
- **Solution:** Check Docker build logs and ensure all files are present in build context

## Expected Build Time
- Build: 2-3 minutes
- Deploy: 1-2 minutes
- **Total:** ~5 minutes

## Post-Deployment

The correct imports are now in place:
```python
# api/main.py line 20
from notices.parser import parse_csv, detect_anomalies, classify_notice_type
```

This matches the available functions in `notices/parser.py`:
- `parse_csv(file_path: str) -> List[LoanRecord]`
- `classify_notice_type(delinquency_status: str) -> Optional[int]`
- `detect_anomalies(records: List[LoanRecord]) -> None`
