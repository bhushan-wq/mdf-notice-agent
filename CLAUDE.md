# MDF Notice Agent - Project Guide

## Project Overview

Backend API for Mission Driven Finance (MDF) automated troubled loan notice generation. Parses CSV loan data, detects anomalies, generates Word notices from templates, converts to PDF, and sends email notifications.

Owner: Sean Salas (sean@nudesk.ai)

## Architecture

```
mdf-notice-agent/
├── config.py                    # Centralized path config (PROJECT_ROOT, all dirs/files)
├── notices/                     # Core pipeline: parser.py, generator.py, audit_log.py, pdf_conversion.py
├── integrations/                # google_sheets.py, gmail.py
├── scripts/                     # Runner scripts (run_notice_agent.py, create_approved_drafts.py, etc.)
├── api/                         # FastAPI REST API (api/main.py)
├── templates/                   # 3 .docx notice templates
├── data/                        # Input CSV/Excel files
├── credentials/                 # Gitignored: service-account-key.json, oauth_credentials.json, gmail_token.pickle
├── output/                      # Gitignored: notices/, pdf/, test/
├── docs/                        # Documentation files including user guide
├── tests/                       # Test files
└── n8n/                         # n8n workflow configs
```

## Notice Pipeline (3 Phases)

**Phase 1** (`notices/parser.py`): Parse CSV -> classify notice types (1=Breach/30d, 2=Default/60d, 3=Final/90-120d) -> detect anomalies -> export Review Queue CSV

**Phase 2** (`notices/generator.py`): Load review queue -> load loan details from CSV -> replace placeholders in .docx templates -> save generated notices. Notice 3 also does audit log lookup for prior notice dates.

**Phase 3** (`notices/audit_log.py`): Match review queue with generated files -> append to audit log CSV

**Run all 3**: `python3 scripts/run_notice_agent.py "Troubled Loan Notices_Feb 16 2026.csv"`

## Template Placeholders (Standardized)

All templates use unique, self-documenting single-bracket placeholders:

| Placeholder | Source | Notes |
|---|---|---|
| `[Notice Date]` | Google Sheets: Notice Date (user input) | Formatted as MM/DD/YYYY. If blank, placeholder remains literal in document |
| `[Agreement Date]` | CSV: Agreement Date | |
| `[Last Payment Due Date]` | CSV: Last Payment Due Date | Notice 1 & 2 only |
| `[Borrower Legal Name]` | CSV: Borrower Name | |
| `[Full Address]` | CSV: Street/City/State/Zip | Multi-line |
| `[Contact Name]` | Hardcoded: "Borrower" | Per client requirement |
| `[Contact Email]` | CSV: Contact Email | |
| `[Loan Number]` | CSV: Participation Loan ID | |
| `[Originating Fund]` | CSV: Originating Fund | |
| `[Amount Due]` | CSV: Total Past Due | Notice 1 & 2 only |
| `[Current Principal]` | CSV: Current Principal | Notice 3 only |
| `[Prior Notice Dates]` | Audit log lookup | Notice 3 only |
| `[Notice 2 Date]` | Audit log lookup | Notice 3 only |

## Key Field Mapping Decisions

- **Contact Name**: Hardcoded to "Borrower" across all notices and email greeting ("Dear Borrower,"). Column removed from CSV as of Feb 2026.
- **Originating Fund**: First-class CSV field (values: "MDF Fund I, LP", "MDF Capital Partners 2023, LP", "Initiative for Inclusive Entrepreneurship, LLC")
- **Contact Email**: First-class CSV field, populated for all records
- **Notice 3 Amount**: Uses `Current Principal` (not `Total Past Due`). Pending client confirmation on whether Current Principal already includes Total Past Due
- **Notice Date**: Reviewer-supplied via Google Sheets Review Queue. If left blank, `[Notice Date]` remains as a literal placeholder in the generated document. Recorded in Audit Log.
- **NOTICE_DATE_NOTDETECTED**: When prior notice dates can't be found for Notice 3, the notice is NOT generated. File is deleted and record flagged for manual review.

## Anomaly Detection Codes

| Code | Meaning |
|---|---|
| `MISSING_REQUIRED` | Missing critical field (Loan ID, Borrower Name) |
| `MISSING_EMAIL` | No Contact Email |
| `FUND_EXCLUSION` | Fund is on the exclusion list |
| `DUPLICATE_ENTRY` | Same Loan ID appears multiple times |
| `OUTLIER_AMOUNT` | Amount is statistical outlier |
| `NOTICE_DATE_NOTDETECTED` | Prior notice dates not found for Notice 3 |

## Google Sheets Tabs

| Tab | Purpose |
|---|---|
| **Review Queue** | Pipeline output — parsed records with notice types, anomaly flags, and Notice Date for human review. Columns (A:O): Loan ID, Borrower Name, Originating Fund, Contact Email, Delinquency Status, Total Past Due, Notice Type, AI Flags, Status, Notice Date, Reviewer, Review Notes, Draft Created, PDF Path, Batch ID |
| **Audit Log** | Historical record of all generated notices (used for Notice 3 prior-date lookup). Columns (A:O): Timestamp PST, Batch ID, Loan ID, Borrower Name, Originating Fund, Contact Email, Notice Type, AI Flags, Resolution, Notice Date, Reviewer, Review Notes, Draft Created, PDF Path, Email Draft ID |
| **Fund Configuration** | Client-editable list of valid funds. Auto-created with defaults `["Advanced California", "Advanced New Mexico"]`. Changes take effect on next pipeline run. |

## Fund Exclusion (Configurable)

The Fund Configuration tab in Google Sheets controls which funds are valid for the pilot. Any loan whose `Originating Fund` is **not** in the list gets flagged with `FUND_EXCLUSION`. The client can add/remove funds directly in Sheets — no code changes needed. Defaults are seeded automatically on first run.

Implementation: `integrations/google_sheets.py` → `get_valid_funds_from_sheet()`, `seed_fund_configuration()`

## Two-Step Approval Workflow (API)

1. `POST /api/review-queue` - Parse CSV, write to Google Sheets
2. Human reviews in Google Sheets, sets Status = "APPROVED"
3. `POST /api/create-drafts` - Generate docs, PDFs, send notice emails for approved records

## CSV Input Schema

**Standard CSV template**: `Troubled Loan Notices_Feb 16 2026.csv` is the canonical format going forward. The old CSV (`MDF Troubled Loan Schedule_1.csv`) is archived/defunct and uses incompatible column names.

Column order:
`Participation Loan ID`, `Borrower Name`, `Originating Fund`, `Contact Email`, `Agreement Date`, `Street Address`, `City`, `State`, `Zip`, `Current Principal`, `Delinquency Status`, `Total Past Due`, `Payment Status`, `Last Payment Due Date`

## Client Field Mapping Reference

The full field mapping spec is in `data/MDF_Troubled_Loan_Agent_Field_Mapping.xlsx` (6 tabs: Master Field Mapping, CSV Input Schema, Notice Classification, Anomaly Detection, Open Questions, Placeholder Issues).

## Email Sending (Test Mode)

All notice emails are currently sent directly to `sean@nudesk.ai` (hardcoded in `integrations/gmail.py` as `TEST_RECIPIENT_EMAIL`), with `Borrow@missiondrivenfinance.com` CC'd (`TEST_CC_EMAIL`). Emails are **never** sent to borrower contact emails during testing.

Each email includes:
- **To**: `sean@nudesk.ai`
- **CC**: `Borrow@missiondrivenfinance.com`
- Subject prefixed with `[TEST]`
- Body banner: `[TEST EMAIL - This is an automated test. Do not forward.]`
- Original borrower contact email noted in body for reference

To switch to production (Gmail drafts to borrower contact emails), update `integrations/gmail.py` to restore draft creation and use the borrower's `Contact Email`.

## Development Notes

- Python 3.11+ required
- `config.py` is the single source of truth for all file paths
- Scripts in `scripts/` use `sys.path.insert` to find project root
- Google auth uses service account for Sheets/Drive, OAuth for Gmail
- Docker/Cloud Run deployment: credentials mounted as secrets at `/app/credentials/`
- Requirements consolidated in root `requirements.txt`
