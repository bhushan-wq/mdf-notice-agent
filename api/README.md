# MDF Troubled Loan Notice Agent API

FastAPI REST API for the MDF Troubled Loan Notice Agent. This API wraps the existing Python scripts and provides HTTP endpoints for the two-step approval workflow.

## Architecture

```
┌─────────────┐
│  Client     │
│  (Browser,  │
│   Postman,  │
│   etc.)     │
└──────┬──────┘
       │ HTTP/JSON
       ▼
┌─────────────────────────────────────┐
│  FastAPI Application                │
│  ┌─────────────────────────────┐   │
│  │ POST /api/review-queue      │   │
│  │ POST /api/create-drafts     │   │
│  │ GET  /api/health            │   │
│  └─────────────────────────────┘   │
│           │                         │
│  ┌────────▼──────────────────────┐ │
│  │ Existing Python Modules       │ │
│  │ - notices.parser              │ │
│  │ - notices.generator           │ │
│  │ - integrations.google_sheets  │ │
│  │ - integrations.gmail          │ │
│  │ - notices.pdf_conversion      │ │
│  └───────────────────────────────┘ │
└─────────────────────────────────────┘
           │
           ├─────► Google Sheets (Review Queue)
           ├─────► Gmail (Draft Emails)
           └─────► Local Files (DOCX/PDF)
```

## Endpoints

### `GET /api/health`

Health check endpoint. Verifies API and integrations are working.

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2026-01-28T22:00:00",
  "google_sheets_connected": true,
  "gmail_connected": true
}
```

### `POST /api/review-queue`

Generate Review Queue from CSV file (Step 1 of approval workflow).

**Request:**
```json
{
  "csv_filename": "MDF Troubled Loan Schedule_1.csv"
}
```

**Response:**
```json
{
  "success": true,
  "batch_id": "BATCH-20260128-220000",
  "records_processed": 24,
  "notice_type_1": 10,
  "notice_type_2": 2,
  "notice_type_3": 12,
  "records_flagged": 24,
  "spreadsheet_url": "https://docs.google.com/spreadsheets/d/...",
  "message": "Review queue generated successfully. 24 records processed, 24 flagged."
}
```

### `POST /api/create-drafts`

Create documents and Gmail drafts for approved records (Step 2 of approval workflow).

**Request:**
```json
{
  "source_csv": "MDF Troubled Loan Schedule_1.csv",
  "dry_run": false
}
```

**Response:**
```json
{
  "success": true,
  "approved_records": 6,
  "successfully_processed": 6,
  "failed": 0,
  "documents_created": 6,
  "pdfs_created": 5,
  "drafts_created": 6,
  "message": "Processed 6/6 approved records successfully",
  "spreadsheet_url": "https://docs.google.com/spreadsheets/d/..."
}
```

## Running Locally

### Prerequisites

- Python 3.11+
- LibreOffice (for PDF conversion)
- Google Sheets service account key (`credentials/service-account-key.json`)
- Gmail OAuth credentials (`credentials/oauth_credentials.json` and `credentials/gmail_token.pickle`)

### Setup

1. Install dependencies:
```bash
pip install -r api/requirements.txt
```

2. Ensure credential files are in the `credentials/` directory:
- `credentials/service-account-key.json`
- `credentials/oauth_credentials.json`
- `credentials/gmail_token.pickle`

3. Start the server:
```bash
python api/main.py
```

Or with uvicorn:
```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080
```

4. Access the API:
- API: http://localhost:8080
- Interactive docs: http://localhost:8080/docs
- OpenAPI spec: http://localhost:8080/openapi.json

## Docker Deployment

### Build Image

```bash
docker build -t mdf-notice-agent .
```

### Run Container

```bash
docker run -p 8080:8080 \
  -v $(pwd)/credentials/service-account-key.json:/app/credentials/service-account-key.json \
  -v $(pwd)/credentials/oauth_credentials.json:/app/credentials/oauth_credentials.json \
  -v $(pwd)/credentials/gmail_token.pickle:/app/credentials/gmail_token.pickle \
  mdf-notice-agent
```

## Google Cloud Run Deployment

### Prerequisites

- Google Cloud Project with billing enabled
- `gcloud` CLI installed and authenticated
- Docker installed

### Deploy to Cloud Run

1. **Set environment variables:**
```bash
export PROJECT_ID="your-project-id"
export REGION="us-central1"
export SERVICE_NAME="mdf-notice-agent"
```

2. **Build and push container to Artifact Registry:**
```bash
# Enable required APIs
gcloud services enable cloudbuild.googleapis.com run.googleapis.com artifactregistry.googleapis.com

# Create Artifact Registry repository
gcloud artifacts repositories create mdf-agent \
  --repository-format=docker \
  --location=$REGION \
  --project=$PROJECT_ID

# Build and push
gcloud builds submit --tag $REGION-docker.pkg.dev/$PROJECT_ID/mdf-agent/notice-agent:latest
```

3. **Create secrets for credentials:**
```bash
# Create secrets from files
gcloud secrets create service-account-key --data-file=credentials/service-account-key.json
gcloud secrets create oauth-credentials --data-file=credentials/oauth_credentials.json
gcloud secrets create gmail-token --data-file=credentials/gmail_token.pickle
```

4. **Deploy to Cloud Run:**
```bash
gcloud run deploy $SERVICE_NAME \
  --image $REGION-docker.pkg.dev/$PROJECT_ID/mdf-agent/notice-agent:latest \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 900 \
  --set-secrets=/app/credentials/service-account-key.json=service-account-key:latest,/app/credentials/oauth_credentials.json=oauth-credentials:latest,/app/credentials/gmail_token.pickle=gmail-token:latest
```

5. **Get service URL:**
```bash
gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)'
```

### Update Deployment

```bash
# Rebuild and redeploy
gcloud builds submit --tag $REGION-docker.pkg.dev/$PROJECT_ID/mdf-agent/notice-agent:latest
gcloud run services update $SERVICE_NAME \
  --image $REGION-docker.pkg.dev/$PROJECT_ID/mdf-agent/notice-agent:latest \
  --region $REGION
```

## Testing the API

### Using curl

**Health check:**
```bash
curl http://localhost:8080/api/health
```

**Create review queue:**
```bash
curl -X POST http://localhost:8080/api/review-queue \
  -H "Content-Type: application/json" \
  -d '{"csv_filename": "MDF Troubled Loan Schedule_1.csv"}'
```

**Create drafts (dry run):**
```bash
curl -X POST http://localhost:8080/api/create-drafts \
  -H "Content-Type: application/json" \
  -d '{"source_csv": "MDF Troubled Loan Schedule_1.csv", "dry_run": true}'
```

**Create drafts (production):**
```bash
curl -X POST http://localhost:8080/api/create-drafts \
  -H "Content-Type: application/json" \
  -d '{"source_csv": "MDF Troubled Loan Schedule_1.csv", "dry_run": false}'
```

### Using Python requests

```python
import requests

BASE_URL = "http://localhost:8080"

# Health check
response = requests.get(f"{BASE_URL}/api/health")
print(response.json())

# Create review queue
response = requests.post(
    f"{BASE_URL}/api/review-queue",
    json={"csv_filename": "MDF Troubled Loan Schedule_1.csv"}
)
print(response.json())

# Create drafts
response = requests.post(
    f"{BASE_URL}/api/create-drafts",
    json={
        "source_csv": "MDF Troubled Loan Schedule_1.csv",
        "dry_run": False
    }
)
print(response.json())
```

## Security Considerations

### Credentials Management

**Local Development:**
- Credentials stored as files in `credentials/` directory
- `.dockerignore` prevents accidental inclusion in image

**Production (Cloud Run):**
- Use Google Cloud Secret Manager
- Mount secrets as files at runtime
- Never commit credentials to version control

### Authentication

Current implementation has no authentication. For production:

1. **Add API key authentication:**
```python
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader

API_KEY_HEADER = APIKeyHeader(name="X-API-Key")

async def verify_api_key(api_key: str = Security(API_KEY_HEADER)):
    if api_key != os.getenv("API_KEY"):
        raise HTTPException(status_code=403, detail="Invalid API key")
    return api_key
```

2. **Or use Cloud Run IAM:**
```bash
# Require authentication
gcloud run services update $SERVICE_NAME \
  --no-allow-unauthenticated \
  --region $REGION

# Grant access to specific service account
gcloud run services add-iam-policy-binding $SERVICE_NAME \
  --member="serviceAccount:invoker@project.iam.gserviceaccount.com" \
  --role="roles/run.invoker" \
  --region $REGION
```

## Monitoring

### Logs

**Cloud Run logs:**
```bash
gcloud run logs read $SERVICE_NAME --region $REGION --limit 50
```

**Tail logs:**
```bash
gcloud run logs tail $SERVICE_NAME --region $REGION
```

### Metrics

Access Cloud Run metrics in Google Cloud Console:
- Request count
- Request latency
- Error rate
- CPU/Memory utilization

## Troubleshooting

### Common Issues

**1. Google Sheets connection fails:**
- Verify `credentials/service-account-key.json` is valid
- Check service account has access to spreadsheet
- Ensure spreadsheet ID is correct

**2. Gmail connection fails:**
- Verify `credentials/oauth_credentials.json` and `credentials/gmail_token.pickle` exist
- Re-authenticate if token expired
- Check OAuth scopes are correct

**3. PDF conversion fails:**
- Ensure LibreOffice is installed
- Check sufficient memory allocated (2Gi recommended)
- Verify template files exist

**4. Container build fails:**
- Check Dockerfile syntax
- Verify all dependencies in requirements.txt
- Ensure credential files copied correctly

## Performance

### Resource Requirements

- **Memory:** 2Gi (for PDF conversion)
- **CPU:** 2 cores
- **Timeout:** 900s (15 minutes for large batches)

### Optimization Tips

1. **Batch processing:** Process approved records in smaller batches
2. **Async operations:** Use async/await for I/O operations
3. **Caching:** Cache Google Sheets connections
4. **Background tasks:** Use FastAPI BackgroundTasks for long operations

## Development

### Project Structure

```
.
├── api/
│   ├── main.py           # FastAPI application
│   ├── requirements.txt  # Python dependencies
│   └── README.md         # This file
├── notices/
│   ├── parser.py         # CSV parsing & anomaly detection
│   ├── generator.py      # Document generation
│   └── pdf_conversion.py # PDF conversion
├── integrations/
│   ├── google_sheets.py  # Google Sheets API
│   └── gmail.py          # Gmail API
├── scripts/              # Runner/pipeline scripts
├── templates/            # .docx notice templates
├── credentials/          # Service account keys (gitignored)
├── Dockerfile            # Container definition
└── .dockerignore         # Docker ignore patterns
```

### Adding New Endpoints

1. Define request/response models:
```python
class MyRequest(BaseModel):
    field: str

class MyResponse(BaseModel):
    result: str
```

2. Create endpoint:
```python
@app.post("/api/my-endpoint", response_model=MyResponse)
async def my_endpoint(request: MyRequest):
    # Implementation
    return MyResponse(result="success")
```

3. Update documentation
4. Add tests

## Support

For issues or questions:
1. Check logs for error details
2. Verify credential files are valid
3. Test integrations individually
4. Review Cloud Run logs in GCP Console

## License

Proprietary - Mission Driven Finance
