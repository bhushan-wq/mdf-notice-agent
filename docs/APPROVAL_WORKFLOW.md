# Two-Step Approval Workflow

This workflow allows you to review and approve notices **before** generating documents, ensuring you only create files for approved records.

---

## Overview

```
Step 1: Generate Review Queue  →  Step 2: Approve in Google Sheets  →  Step 3: Generate Documents for Approved
```

### Benefits
- ✅ Review all records before generating any documents
- ✅ Only generate documents for approved records (no wasted files)
- ✅ Reject problematic records without creating documents
- ✅ Add reviewer notes and flags before document generation
- ✅ Complete audit trail of review decisions

---

## Step-by-Step Instructions

### Step 1: Generate Review Queue

Run the review queue generator to parse the CSV and populate Google Sheets:

```bash
python3 scripts/run_review_queue.py "MDF Troubled Loan Schedule_1.csv"
```

**What this does:**
- Parses CSV file
- Classifies notice types (Type 1, 2, or 3)
- Detects anomalies (missing data, outliers, etc.)
- Writes all records to Google Sheets Review Queue
- **Does NOT generate any Word documents or PDFs**

**Output:**
```
======================================================================
MDF TROUBLED LOAN NOTICE AGENT - REVIEW QUEUE GENERATOR
======================================================================

Batch ID: BATCH-20260128-123456
Input file: MDF Troubled Loan Schedule_1.csv
Timestamp: 2026-01-28 12:34:56

----------------------------------------------------------------------
STEP 0: Testing Google Sheets Connection
----------------------------------------------------------------------

Testing Google Sheets connection...
  ✓ Connected successfully!

----------------------------------------------------------------------
STEP 1: Parsing CSV & Detecting Anomalies
----------------------------------------------------------------------

  ✓ Parsed 24 records from CSV
  Notice Type 1 (Breach):  10
  Notice Type 2 (Default): 2
  Notice Type 3 (Final):   12
  Anomalies detected:      24/24 records flagged

----------------------------------------------------------------------
STEP 2: Writing Review Queue to Google Sheets
----------------------------------------------------------------------

  ✓ Wrote 24 records to Google Sheets

======================================================================
REVIEW QUEUE GENERATED
======================================================================
  Batch ID:           BATCH-20260128-123456
  Records processed:  24
  Records flagged:    24

Next steps:
  1. Open the Google Sheets Review Queue
  2. Review each record and AI flags
  3. Set Status to 'APPROVED' for records to process
  4. Set Status to 'REJECTED' for records to skip
  5. Run scripts/create_approved_drafts.py to generate documents

Spreadsheet URL:
  https://docs.google.com/spreadsheets/d/1grpZ93PwzyNrCG54080qv27JUrHgVFrYiLrHwTHqLNo/edit
```

---

### Step 2: Review and Approve in Google Sheets

1. **Open the Review Queue spreadsheet:**
   - https://docs.google.com/spreadsheets/d/1grpZ93PwzyNrCG54080qv27JUrHgVFrYiLrHwTHqLNo/edit

2. **Review each record:**
   - Check **AI Flags** column for anomalies
   - Review loan details (amount, delinquency status, etc.)
   - Verify borrower information is complete

3. **Set Status column:**
   - Set to **`APPROVED`** for records you want to process
   - Set to **`REJECTED`** for records you want to skip
   - Leave as **`PENDING`** for records needing more review

4. **Optional: Add notes:**
   - Fill in **Reviewer** column with your name
   - Add **Review Notes** with any important information

5. **Common reasons to reject:**
   - Missing required contact information
   - Incorrect loan data
   - Borrower already contacted by other means
   - Loan resolved since CSV was generated
   - Duplicate entry

---

### Step 3: Generate Documents for Approved Records

#### Option A: Preview First (Recommended)

Preview what will be created without actually creating anything:

```bash
python3 scripts/create_approved_drafts.py --dry-run
```

**Output:**
```
======================================================================
CREATE DOCUMENTS AND GMAIL DRAFTS FOR APPROVED NOTICES
======================================================================

🔍 DRY RUN MODE - No files or drafts will be created

Fetching approved records from Google Sheets...
  ✓ Found 20 approved record(s)

----------------------------------------------------------------------
Processing Approved Records
----------------------------------------------------------------------

[1068] RORE, Inc. (Notice Type 1)
  🔍 Would generate Word document
  🔍 Would convert to PDF
  🔍 Would create Gmail draft
  🔍 Would update Review Queue (row 15)
  🔍 Would log to Audit Log

[1081] San Diego Biomedical Research Institute (Notice Type 1)
  🔍 Would generate Word document
  🔍 Would convert to PDF
  🔍 Would create Gmail draft
  🔍 Would update Review Queue (row 16)
  🔍 Would log to Audit Log

... (18 more records)

======================================================================
DRY RUN SUMMARY
======================================================================
  Approved records:       20
  Successfully processed: 20
  Failed:                 0
```

#### Option B: Process Approved Records

Once you're ready, process all approved records:

```bash
python3 scripts/create_approved_drafts.py
```

**What this does for each approved record:**
1. Generates Word document from template
2. Converts Word document to PDF
3. Creates Gmail draft with PDF attached
4. Updates Review Queue: Sets `Draft Created = TRUE` and adds PDF path
5. Logs to Audit Log with draft details

**Output:**
```
======================================================================
CREATE DOCUMENTS AND GMAIL DRAFTS FOR APPROVED NOTICES
======================================================================

Fetching approved records from Google Sheets...
  ✓ Found 20 approved record(s)

----------------------------------------------------------------------
Processing Approved Records
----------------------------------------------------------------------

[1068] RORE, Inc. (Notice Type 1)
  📝 Generating Word document...
  ✓ Document created: RORE, Inc. - Loan 1068 - Notice 1 - 2026-01-28.docx
  📄 Converting to PDF...
  ✓ PDF created: RORE, Inc. - Loan 1068 - Notice 1 - 2026-01-28.pdf
  ✉️  Creating Gmail draft...
  ✓ Draft created (ID: r-1234567890)
  ✓ Updated Review Queue
  ✓ Logged to Audit Log

[1081] San Diego Biomedical Research Institute (Notice Type 1)
  📝 Generating Word document...
  ✓ Document created: San Diego Biomedical Research Institute - Loan 1081 - Notice 1 - 2026-01-28.docx
  📄 Converting to PDF...
  ✓ PDF created: San Diego Biomedical Research Institute - Loan 1081 - Notice 1 - 2026-01-28.pdf
  ✉️  Creating Gmail draft...
  ✓ Draft created (ID: r-1234567891)
  ✓ Updated Review Queue
  ✓ Logged to Audit Log

... (18 more records)

======================================================================
SUMMARY
======================================================================
  Approved records:       20
  Successfully processed: 20
  Failed:                 0

✓ Documents and drafts created successfully

Output locations:
  - Word documents: output/notices/
  - PDF files: output/pdf/
  - Gmail drafts: Gmail Drafts folder

Next steps:
  1. Open Gmail and go to Drafts
  2. Review each draft
  3. Make any necessary edits
  4. Send when ready
```

---

### Step 4: Review and Send Gmail Drafts

1. **Open Gmail** and go to **Drafts**

2. **Review each draft:**
   - Verify borrower name and loan details
   - Check that PDF attachment is correct
   - Make any necessary edits to email body

3. **Send when ready:**
   - Send drafts individually as you review them
   - Or use Gmail's bulk send features

---

## What Gets Created

### Only for APPROVED Records:
- ✅ Word document (.docx) in `output/notices/`
- ✅ PDF file in `output/pdf/`
- ✅ Gmail draft with PDF attached
- ✅ Review Queue updated with `Draft Created = TRUE`
- ✅ Audit Log entry with draft details

### For REJECTED Records:
- ❌ No documents created
- ❌ No Gmail drafts created
- ✅ Still tracked in Review Queue (for audit purposes)

---

## Key Features

### Anomaly Detection
The system automatically flags records with potential issues:

| Flag | Description |
|------|-------------|
| `MISSING_REQUIRED` | Missing required fields (name, address, etc.) |
| `MISSING_EMAIL` | No email address for contact |
| `FUND_EXCLUSION` | Loan from excluded fund |
| `DUPLICATE` | Duplicate loan ID in CSV |
| `OUTLIER_AMOUNT` | Unusually high or low past due amount |

### Prior Notice Tracking
For Notice Type 3 (Final Notices):
- Automatically looks up prior notices from Audit Log
- Includes dates of prior notices in document
- Flags if no prior notices found: `NO_PRIOR_NOTICES`
- Flags if Notice 2 missing: `NO_PRIOR_NOTICE_2`

---

## Example Workflow

```bash
# 1. Reset environment (optional - for clean demo)
python3 scripts/reset_for_demo.py

# 2. Generate review queue
python3 scripts/run_review_queue.py "MDF Troubled Loan Schedule_1.csv"

# 3. Open Google Sheets and approve records
#    (Manual step - set Status to APPROVED)

# 4. Preview what will be created (optional)
python3 scripts/create_approved_drafts.py --dry-run

# 5. Process approved records
python3 scripts/create_approved_drafts.py

# 6. Review drafts in Gmail and send
#    (Manual step)
```

---

## Comparison: Old vs New Workflow

### Old Workflow (Single Step)
```
CSV → Generate ALL documents → Review → Delete unwanted → Send
```
- ❌ Generates documents for ALL records (including rejected ones)
- ❌ Wastes time creating files you'll delete
- ❌ No review before document generation

### New Workflow (Two-Step Approval)
```
CSV → Review Queue → Approve → Generate ONLY approved → Send
```
- ✅ Review before generating any documents
- ✅ Only creates documents for approved records
- ✅ Clean output folders (no rejected files)
- ✅ Better audit trail with approval decisions

---

## Troubleshooting

### No approved records found?
Make sure you:
1. Opened the Google Sheets Review Queue
2. Set `Status` column to `APPROVED` (must be exact, case-insensitive)
3. Saved the spreadsheet (auto-saves in Google Sheets)

### Record already has Draft Created = TRUE?
The script only processes records where `Draft Created != TRUE`. If you need to regenerate:
1. Open Google Sheets Review Queue
2. Find the record
3. Change `Draft Created` to `FALSE`
4. Run `scripts/create_approved_drafts.py` again

### PDF conversion failed?
If PDF conversion fails, the script will:
1. Attach the .docx file instead
2. Continue processing other records
3. Show a warning in the output

To fix PDF conversion issues:
```bash
# Install LibreOffice as fallback
brew install --cask libreoffice
```

---

## File Structure

```
output/notices/                 # Word documents (only approved)
output/pdf/                     # PDF files (only approved)
Google Sheets:
  - Review Queue tab            # All records with approval status
  - Audit Log tab              # Historical record of all operations
Gmail Drafts/                   # Email drafts (only approved)
```

---

## Security & Compliance

- **Service Account:** Uses `credentials/service-account-key.json` for Google Sheets access
- **OAuth2:** Uses `credentials/oauth_credentials.json` for Gmail access (requires user approval)
- **Audit Trail:** Every operation logged with timestamp, batch ID, and reviewer
- **Version Control:** Batch IDs track which records belong to which run
- **No Auto-Send:** All emails remain as drafts for final human review

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `python3 scripts/run_review_queue.py "file.csv"` | Generate review queue (Step 1) |
| `python3 scripts/create_approved_drafts.py --dry-run` | Preview approved records (Step 3) |
| `python3 scripts/create_approved_drafts.py` | Process approved records (Step 3) |
| `python3 scripts/reset_for_demo.py` | Clean up generated files |

---

**Ready to get started?** Run Step 1 to generate your review queue!
