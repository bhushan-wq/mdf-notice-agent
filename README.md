# MDF Notice Agent

Backend API for Mission Driven Finance automated workflows:
- **Troubled Loan Notices** — AI-powered anomaly detection and two-step approval workflow
- **Investor Statements** — PDF generation with fuzzy name matching and audit logging (v3.0.0)

## Features

✅ **Two-Step Approval Workflow**
- Generate review queue with AI-flagged anomalies
- Human review and approval in Google Sheets
- Process only approved records

✅ **Integrations**
- Google Sheets for review queue and audit log
- Gmail for draft email creation
- Microsoft Word / LibreOffice for PDF conversion

✅ **Notice Types**
- Type 1: Notice of Breach (30 days)
- Type 2: Notice of Default (60 days)
- Type 3: Final Notice of Default (90/120 days)

✅ **AI Anomaly Detection**
- Missing required fields
- Missing email addresses
- Fund exclusions
- Duplicate entries
- Outlier amounts

✅ **REST API**
- FastAPI endpoints for workflow automation
- Health checks and monitoring
- Docker and Cloud Run deployment

## Quick Start

### Prerequisites

- Python 3.11+
- Google Cloud service account (for Sheets)
- Gmail OAuth credentials
- LibreOffice or Microsoft Word (for PDF conversion)

### Installation

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/mdf-notice-agent.git
cd mdf-notice-agent

# Install dependencies
pip install -r requirements.txt

# Add credential files to credentials/ directory (not in git)
# - credentials/service-account-key.json
# - credentials/oauth_credentials.json
# - credentials/gmail_token.pickle
```

### Usage

**Step 1: Generate Review Queue**
```bash
python3 scripts/run_review_queue.py "MDF Troubled Loan Schedule_1.csv"
```

**Step 2: Review and Approve in Google Sheets**
- Open the generated Google Sheets URL
- Set `Status` column to `APPROVED` for records to process

**Step 3: Create Documents and Drafts**
```bash
python3 scripts/create_approved_drafts.py
```

### API Usage

```bash
# Start API server
python3 api/main.py

# Health check
curl http://localhost:8080/api/health

# Generate review queue
curl -X POST http://localhost:8080/api/review-queue \
  -H "Content-Type: application/json" \
  -d '{"csv_filename": "MDF Troubled Loan Schedule_1.csv"}'
```

## Documentation

- [Approval Workflow Guide](docs/APPROVAL_WORKFLOW.md) - Complete two-step workflow
- [API Quick Start](docs/API_QUICKSTART.md) - REST API documentation
- [Cloud Run Deployment](docs/CLOUD_RUN_REDEPLOY.md) - Google Cloud deployment
- [Demo Guide](docs/DEMO_GUIDE.md) - Quick demonstration guide

## Project Structure

```
mdf-notice-agent/
├── config.py                             # Centralized path configuration
├── README.md
├── requirements.txt                      # Consolidated dependencies
├── Dockerfile
├── deploy_to_cloud_run.sh
├── openapi-gateway.yaml
│
├── api/                                  # FastAPI REST API
├── investor_statements/                  # Investor statement generation
│
├── notices/                              # Core pipeline modules
│   ├── parser.py                         # CSV parser & anomaly detection
│   ├── generator.py                      # Notice document generation
│   ├── audit_log.py                      # Audit logging
│   └── pdf_conversion.py                 # DOCX to PDF conversion
│
├── integrations/                         # External service integrations
│   ├── google_sheets.py                  # Google Sheets API
│   └── gmail.py                          # Gmail API
│
├── scripts/                              # Runner/pipeline scripts
│   ├── run_notice_agent.py
│   ├── run_notice_agent_full.py
│   ├── run_notice_agent_sheets.py
│   ├── run_review_queue.py
│   ├── create_approved_drafts.py
│   └── reset_for_demo.py
│
├── templates/                            # .docx notice templates
├── data/                                 # Input data files
├── credentials/                          # Service account keys (gitignored)
├── output/                               # Generated output (gitignored)
│   ├── notices/                          # Generated .docx files
│   ├── pdf/                              # Generated PDFs
│   └── test/                             # Test output
├── docs/                                 # Documentation
├── tests/                                # Test files
└── n8n/                                  # n8n workflow configs
```

## Workflow

```
CSV Input
    ↓
Generate Review Queue (AI flags anomalies)
    ↓
Human Review in Google Sheets
    ↓
Approve/Reject Records
    ↓
Generate Documents (approved only)
    ↓
Convert to PDF
    ↓
Create Gmail Drafts
    ↓
Human Review & Send
```

## Security

**Credential files are excluded from git:**
- `credentials/service-account-key.json` - Google Sheets service account
- `credentials/oauth_credentials.json` - Gmail OAuth credentials
- `credentials/gmail_token.pickle` - Gmail OAuth token

**These files must be obtained separately and placed in the `credentials/` directory.**

## Deployment

### Local Development
```bash
python3 api/main.py
```

### Docker
```bash
docker build -t mdf-notice-agent .
docker run -p 8080:8080 mdf-notice-agent
```

### Google Cloud Run
```bash
./deploy_to_cloud_run.sh YOUR_PROJECT_ID us-central1
```

## Requirements

**Python Packages:**
- fastapi - REST API framework
- uvicorn - ASGI server
- python-docx - Word document generation
- google-api-python-client - Google APIs
- google-auth - Google authentication
- gspread - Google Sheets

**System Requirements:**
- LibreOffice (for PDF conversion)
- Python 3.11 or higher

## Contributing

This is a private project for Mission Driven Finance. Contact the project owner for access.

## License

Proprietary - Mission Driven Finance

## Support

For issues or questions, please contact:
- Email: sean@nudesk.ai
- Project Owner: Sean Salas

## Changelog

### v2.0.0 (2026-02-09)
- Added investor statement generation backend (`investor_statements/` package)
- 8 Python modules: matching, PDF generation, audit logging, config loading
- `POST /api/generate-statements` endpoint
- Hybrid fuzzy matching (Jaccard + Token Coverage + Fuzzy)
- Dynamic configuration from Google Sheets
- String row parsing for Gemini LLM output compatibility
- See [mdf-investor-statement-agent](https://github.com/nuDesk/mdf-investor-statement-agent) for full documentation

### v1.0.0 (2026-01-31)
- Initial release
- Two-step approval workflow
- Google Sheets and Gmail integration
- REST API with FastAPI
- Docker and Cloud Run support
- Complete documentation
