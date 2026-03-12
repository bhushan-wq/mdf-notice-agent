# API Quick Start Guide

Get the MDF Troubled Loan Notice Agent API running in under 5 minutes.

## Option 1: Run Locally (Fastest)

### Prerequisites
- Python 3.11+
- Credential files in repository root

### Steps

1. **Install dependencies:**
```bash
pip install -r api/requirements.txt
```

2. **Start the server:**
```bash
python api/main.py
```

3. **Test the API:**
```bash
# Health check
curl http://localhost:8080/api/health

# Or open in browser
open http://localhost:8080/docs
```

4. **Use the API:**
```bash
# Create review queue
curl -X POST http://localhost:8080/api/review-queue \
  -H "Content-Type: application/json" \
  -d '{"csv_filename": "MDF Troubled Loan Schedule_1.csv"}'

# Create drafts (dry run)
curl -X POST http://localhost:8080/api/create-drafts \
  -H "Content-Type: application/json" \
  -d '{"source_csv": "MDF Troubled Loan Schedule_1.csv", "dry_run": true}'
```

**Done!** ✅ The API is running at http://localhost:8080

---

## Option 2: Run with Docker

### Prerequisites
- Docker installed
- Credential files in repository root

### Steps

1. **Build the image:**
```bash
docker build -t mdf-notice-agent .
```

2. **Run the container:**
```bash
docker run -p 8080:8080 \
  -v $(pwd)/credentials/service-account-key.json:/app/credentials/service-account-key.json \
  -v $(pwd)/credentials/oauth_credentials.json:/app/credentials/oauth_credentials.json \
  -v $(pwd)/credentials/gmail_token.pickle:/app/credentials/gmail_token.pickle \
  -v $(pwd):/app \
  mdf-notice-agent
```

3. **Test the API:**
```bash
curl http://localhost:8080/api/health
```

**Done!** ✅ The API is running in Docker

---

## Option 3: Deploy to Google Cloud Run

### Prerequisites
- Google Cloud Project with billing
- `gcloud` CLI installed
- Credential files in repository root

### Steps

1. **Run deployment script:**
```bash
./deploy_to_cloud_run.sh YOUR_PROJECT_ID us-central1
```

2. **Wait for deployment** (3-5 minutes)

3. **Get service URL:**
```bash
gcloud run services describe mdf-notice-agent --region us-central1 --format 'value(status.url)'
```

4. **Test the API:**
```bash
SERVICE_URL=$(gcloud run services describe mdf-notice-agent --region us-central1 --format 'value(status.url)')
curl $SERVICE_URL/api/health
```

**Done!** ✅ The API is deployed to Cloud Run

---

## Interactive API Documentation

All deployment options include interactive API documentation powered by FastAPI:

**Access at:** http://localhost:8080/docs (or your Cloud Run URL + /docs)

Features:
- 📖 Complete API reference
- 🧪 Test endpoints directly in browser
- 📝 Request/response examples
- 🔍 Schema definitions

---

## API Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check and integration status |
| POST | `/api/review-queue` | Generate review queue from CSV |
| POST | `/api/create-drafts` | Create documents and drafts for approved records |
| GET | `/docs` | Interactive API documentation |

---

## Typical Workflow

### 1. Generate Review Queue
```bash
curl -X POST http://localhost:8080/api/review-queue \
  -H "Content-Type: application/json" \
  -d '{"csv_filename": "MDF Troubled Loan Schedule_1.csv"}'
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

### 2. Approve Records in Google Sheets
- Open the spreadsheet URL from the response
- Set `Status` column to `APPROVED` for records you want to process
- Save the spreadsheet

### 3. Create Documents and Drafts
```bash
curl -X POST http://localhost:8080/api/create-drafts \
  -H "Content-Type: application/json" \
  -d '{"source_csv": "MDF Troubled Loan Schedule_1.csv", "dry_run": false}'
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

---

## Troubleshooting

### API won't start
- Check Python version: `python --version` (need 3.11+)
- Verify dependencies: `pip list | grep fastapi`
- Check port availability: `lsof -i :8080`

### Connection errors
- Verify Google Sheets credentials: Check `credentials/service-account-key.json` exists
- Verify Gmail credentials: Check `credentials/oauth_credentials.json` and `credentials/gmail_token.pickle` exist
- Test integrations: `curl http://localhost:8080/api/health`

### Docker build fails
- Update Docker: `docker --version` (need recent version)
- Check disk space: `docker system df`
- Clear cache: `docker system prune -a`

### Cloud Run deployment fails
- Check project billing: Ensure billing is enabled
- Verify APIs enabled: Run deployment script again
- Check secrets: Secrets must exist in Secret Manager

---

## Next Steps

- 📖 Read full documentation: `api/README.md`
- 🧪 Run test suite: `python api/test_api.py`
- 🔐 Set up authentication for production
- 📊 Monitor with Cloud Run metrics
- 🔄 Set up CI/CD pipeline

---

## Support

For detailed documentation, see:
- `../api/README.md` - Complete API documentation
- `APPROVAL_WORKFLOW.md` - Two-step approval workflow guide
- `/docs` endpoint - Interactive API documentation

For issues:
1. Check API health: `/api/health`
2. Review logs: `docker logs` or `gcloud run logs read`
3. Test integrations individually
4. Verify credential files are valid
