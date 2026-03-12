# MDF Agent 2: Troubled Loan Notice Agent - Architecture Documentation

## Overview

The Troubled Loan Notice Agent automates the generation of collection notices for delinquent loans at Mission Driven Finance (MDF). It processes loan payment data, identifies loans requiring notices based on days-past-due (DPD), generates legally-compliant notice documents, and creates Gmail drafts for human review before sending.

**Key Design Principle:** Human-in-the-loop at critical decision points. The agent automates document generation but requires explicit human approval before any communication is sent to borrowers.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERACTION LAYER                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌──────────────┐         ┌──────────────┐         ┌──────────────┐           │
│   │    Slack     │         │Google Sheets │         │    Gmail     │           │
│   │  (Trigger)   │         │(Review Queue)│         │  (Drafts)    │           │
│   └──────┬───────┘         └──────┬───────┘         └──────▲───────┘           │
│          │                        │                        │                    │
└──────────┼────────────────────────┼────────────────────────┼────────────────────┘
           │                        │                        │
           ▼                        ▼                        │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            ORCHESTRATION LAYER (n8n)                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌────────────────────────────┐    ┌────────────────────────────┐             │
│   │  Workflow 1: Process CSV   │    │  Workflow 2: Generate Drafts│             │
│   │  (Slack file upload)       │    │  (Slack button click)       │             │
│   └────────────┬───────────────┘    └────────────┬───────────────┘             │
│                │                                  │                             │
└────────────────┼──────────────────────────────────┼─────────────────────────────┘
                 │                                  │
                 ▼                                  ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              API GATEWAY LAYER                                   │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  Google API Gateway (mdf-notice-gateway-7gd2yddj.uc.gateway.dev)    │       │
│   │  - Rate limiting                                                      │       │
│   │  - GCP API key validation                                            │       │
│   │  - Request routing                                                   │       │
│   │  - 300s timeout (configured for cold starts)                         │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            COMPUTE LAYER (Cloud Run)                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  mdf-notice-api (FastAPI Application)                                │       │
│   │                                                                      │       │
│   │  Endpoints:                                                          │       │
│   │  ├── POST /api/process-csv      → Parse CSV, detect anomalies       │       │
│   │  ├── POST /api/create-drafts    → Generate docs, create drafts      │       │
│   │  └── GET  /api/health           → Health check                      │       │
│   │                                                                      │       │
│   │  Dependencies:                                                       │       │
│   │  ├── LibreOffice (PDF conversion)                                   │       │
│   │  ├── python-docx (Word generation)                                  │       │
│   │  └── Google APIs (Sheets, Gmail)                                    │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              DATA & STORAGE LAYER                               │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐             │
│   │  Google Sheets   │  │  Word Templates  │  │  Generated Files │             │
│   │  - Review Queue  │  │  - Type 1 Breach │  │  - .docx notices │             │
│   │  - Audit Log     │  │  - Type 2 Default│  │  - .pdf notices  │             │
│   │                  │  │  - Type 3 Final  │  │                  │             │
│   └──────────────────┘  └──────────────────┘  └──────────────────┘             │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Component Details

### 1. Slack Integration

**Purpose:** Primary user interface for triggering workflows and receiving status updates.

**Channel:** Dedicated processing channel (e.g., `#mdf-notice-processing`)

**Interactions:**
- **File Upload Trigger:** User uploads CSV loan tape → triggers Workflow 1
- **Button Interaction:** User clicks "Generate Drafts" → triggers Workflow 2
- **Status Messages:** Bot posts processing results with Block Kit formatting

**Slack App Configuration:**
- Bot Token Scopes: `files:read`, `chat:write`, `channels:history`
- Interactivity enabled with webhook URL pointing to n8n

### 2. n8n Orchestration

**Platform:** n8n Cloud (nudesk.app.n8n.cloud)

**Workflow 1: MDF Slack File Upload**
```
Slack Trigger → Get File Info → Download File → Base64 Encode → HTTP Request (API) → Post Results with Button
```

**Workflow 2: MDF Generate Drafts (Button Handler)**
```
Webhook (Slack button) → HTTP Request (/api/create-drafts) → Post Results to Slack
```

**Key Configuration:**
- Slack credentials stored in n8n
- API keys passed via headers (X-API-Key, GCP API key in URL)
- Block Kit JSON for rich message formatting

### 3. Google API Gateway

**URL:** `https://mdf-notice-gateway-7gd2yddj.uc.gateway.dev`

**Purpose:** 
- Centralized API management
- Authentication layer (GCP API key validation)
- Rate limiting
- Request timeout handling (300s)

**Authentication:**
- GCP API Key: Passed as `?key=` query parameter
- Application API Key: Passed as `X-API-Key` header

### 4. Cloud Run API

**Service:** `mdf-notice-api`
**Region:** `us-central1`
**Project:** `deskmates-platform`

**URL:** `https://mdf-notice-api-584168689207.us-central1.run.app`

**Container:**
- Base: `python:3.11-slim`
- Includes: LibreOffice Writer for PDF conversion
- Framework: FastAPI with Uvicorn

**API Endpoints:**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/health` | GET | Health check, container warm-up |
| `/api/process-csv` | POST | Process loan CSV, create review queue |
| `/api/create-drafts` | POST | Generate documents for approved records |

### 5. Core Processing Logic

**CSV Processing (`/api/process-csv`):**
1. Parse CSV loan payment data
2. Map fields to internal schema
3. Run anomaly detection (5 types):
   - Missing required fields
   - Invalid date formats
   - Negative payment amounts
   - Duplicate loan IDs
   - Inconsistent borrower data
4. Classify notices by DPD:
   - 30-59 DPD → Type 1 (Breach Notice)
   - 60-89 DPD → Type 2 (Default Notice)
   - 90+ DPD → Type 3 (Final Notice)
5. Check for prior notices (escalation logic)
6. Write to Google Sheets Review Queue
7. Return batch summary

**Draft Creation (`/api/create-drafts`):**
1. Read approved records from Google Sheets
2. For each approved record:
   - Load appropriate Word template
   - Populate template with loan/borrower data
   - Save as .docx
   - Convert to PDF via LibreOffice
   - Create Gmail draft with PDF attachment
   - Update Audit Log
3. Return processing summary

### 6. Google Sheets Structure

**Spreadsheet ID:** `1grpZ93PwzyNrCG54080qv27JUrHgVFrYiLrHwTHqLNo`

**Review Queue Tab:**
| Column | Purpose |
|--------|---------|
| Batch ID | Links records to processing batch |
| Loan ID | Unique loan identifier |
| Borrower Name | For document generation |
| DPD | Days past due |
| Notice Type | 1, 2, or 3 |
| Anomalies | Any detected issues |
| Status | PENDING → APPROVED/REJECTED |
| Reviewer | Who approved/rejected |
| Review Date | Timestamp |

**Audit Log Tab:**
| Column | Purpose |
|--------|---------|
| Timestamp | When action occurred |
| Batch ID | Processing batch |
| Loan ID | Affected loan |
| Action | DRAFT_CREATED, SENT, etc. |
| Details | Additional context |

---

## Data Flow

### Step 1: CSV Upload & Processing

```
1. User uploads CSV to Slack channel
2. n8n Workflow 1 triggers:
   a. Downloads file from Slack
   b. Base64 encodes content
   c. POSTs to /api/process-csv
3. Cloud Run processes:
   a. Parses CSV
   b. Runs anomaly detection
   c. Classifies notices
   d. Writes to Review Queue
4. n8n posts results to Slack with "Generate Drafts" button
```

### Step 2: Human Review

```
1. User opens Google Sheets Review Queue
2. Reviews each flagged loan
3. Sets Status to APPROVED or REJECTED
4. Optionally adds notes
```

### Step 3: Draft Generation

```
1. User clicks "Generate Drafts" button in Slack
2. n8n Workflow 2 triggers:
   a. POSTs to /api/create-drafts
3. Cloud Run processes:
   a. Reads APPROVED records from Sheets
   b. Generates Word documents
   c. Converts to PDF
   d. Creates Gmail drafts
   e. Updates Audit Log
4. n8n posts results to Slack
```

### Step 4: Final Review & Send

```
1. User opens Gmail Drafts folder
2. Reviews each draft
3. Makes any final edits
4. Sends to borrower
```

---

## Security Model

### Authentication Layers

1. **Slack:** Bot token authentication, workspace membership required
2. **API Gateway:** GCP API key validation
3. **Cloud Run:** Application API key (X-API-Key header)
4. **Google APIs:** Service account with scoped permissions

### Data Handling

- **Sensitive Data:** Loan and borrower information processed in memory only
- **Storage:** Google Sheets (MDF's existing security controls)
- **Transmission:** All HTTPS, no data logged to external services
- **Credentials:** Stored in Cloud Run environment variables, not in code

### Access Control

- **Slack Channel:** Restricted to authorized MDF staff
- **Google Sheet:** Shared with specific MDF team members
- **Gmail Drafts:** Created in designated MDF account
- **API:** Key-based access, no public endpoints

---

## Infrastructure Details

### Cloud Run Configuration

```yaml
Service: mdf-notice-api
Region: us-central1
Memory: 512Mi (minimum for LibreOffice)
CPU: 1
Timeout: 300s
Min Instances: 0 (scales to zero)
Max Instances: 10
Concurrency: 80
```

### Container Dependencies

```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y \
    libreoffice \
    libreoffice-writer
```

### Environment Variables

| Variable | Purpose |
|----------|---------|
| `GOOGLE_SHEETS_ID` | Target spreadsheet |
| `GOOGLE_CREDENTIALS` | Service account JSON |
| `API_KEY` | Application authentication |
| `GMAIL_USER` | Account for drafts |

---

## Monitoring & Observability

### Health Checks

- **Endpoint:** `GET /api/health`
- **Cloud Run:** Built-in health check every 30s
- **API Gateway:** Automatic health routing

### Logging

- **Cloud Run Logs:** Available in GCP Console
- **n8n Executions:** Visible in n8n workflow history
- **Audit Log:** Google Sheets tab for business-level tracking

### Alerting (Recommended)

- Cloud Run error rate > 5%
- API response time > 60s
- Failed workflow executions in n8n

---

## Limitations & Known Issues

1. **Cold Start Latency:** First request after idle period takes 10-30s (Cloud Run scales from zero)
2. **Batch Size:** Recommend <100 records per CSV to avoid timeout
3. **PDF Conversion:** LibreOffice path must be `/usr/bin/soffice` in Linux container
4. **Slack History:** All messages persist; use dedicated channel to manage clutter

---

## Future Enhancements (Backlog)

1. **Scheduled Processing:** Automatic daily/weekly runs instead of manual upload
2. **LoanWell Integration:** Direct API connection instead of CSV export
3. **Email Tracking:** Monitor if notices are opened/delivered
4. **Escalation Automation:** Auto-generate next notice type based on response time
5. **Custom UI:** Dedicated web interface instead of Slack (evaluated, deferred)

---

## Related Documentation

- `OPERATIONS.md` - Runbook for common tasks and troubleshooting
- `DECISIONS.md` - Technical decision records (ADRs)
- `../README.md` - Quick start guide

---

*Last Updated: February 2026*
*Maintained by: nuDesk (sean@nudesk.ai)*
