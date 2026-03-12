# Demo Guide - Troubled Loan Notice Agent

## 🎬 Live Demo Setup

This guide shows you how to run a clean demo of the Troubled Loan Notice Agent from start to finish.

---

## 📋 Prerequisites

Before starting the demo:

1. **Navigate to the project directory**
```bash
cd "/Users/seansalas/Library/CloudStorage/GoogleDrive-sean@nudesk.ai/Shared drives/Clients/Mission Driven Finance (MDF)/AI Development/Troubled Loan Notice Agent/Claude Code Repository"
```

2. **Verify you have:**
- ✅ Python 3 installed
- ✅ python-docx package (`pip3 install python-docx`)
- ✅ Template files (3 .docx files)
- ✅ A troubled loan CSV file

---

## 🎯 Demo Commands

### Option A: Quick Demo (Using Existing CSV)

```bash
# Step 1: Reset environment (clean slate)
python3 scripts/reset_for_demo.py

# Step 2: Run the pipeline
python3 scripts/run_notice_agent.py "MDF Troubled Loan Schedule_1.csv"
```

### Option B: List Available CSV Files First

```bash
# Step 1: Reset environment
python3 scripts/reset_for_demo.py

# Step 2: See what CSV files are available
python3 scripts/run_notice_agent.py

# Step 3: Run with chosen file
python3 scripts/run_notice_agent.py "Your_Chosen_File.csv"
```

---

## 📝 Detailed Demo Steps

### Step 1: Reset Environment

```bash
python3 scripts/reset_for_demo.py
```

**What this does:**
- Deletes all .docx files in `output/notices/`
- Deletes `Review_Queue_Output.csv`
- Deletes `Notice_Audit_Log.csv`
- Preserves templates and source CSV files

**Expected Output:**
```
======================================================================
RESET ENVIRONMENT FOR DEMO
======================================================================

This will delete:
  • All files in output/notices/
  • Review_Queue_Output.csv
  • Notice_Audit_Log.csv

Template files and source CSV files will be preserved.

Proceed with reset? (yes/no): yes

──────────────────────────────────────────────────────────────────────
Starting cleanup...
──────────────────────────────────────────────────────────────────────

📁 output/notices/
   ✓ Deleted: Obran Health - Loan 3504 - Notice 3 - 2026-01-18.docx
   ✓ Deleted: RORE, Inc. - Loan 1068 - Notice 1 - 2026-01-18.docx
   ... (more files)
   Total: 24 files deleted

📄 Review_Queue_Output.csv
   ✓ Deleted

📄 Notice_Audit_Log.csv
   ✓ Deleted

======================================================================
✅ ENVIRONMENT RESET COMPLETE
======================================================================

Total items deleted: 26
```

---

### Step 2: Check Available CSV Files (Optional)

```bash
python3 scripts/run_notice_agent.py
```

**What this does:**
- Lists all CSV files in the current directory
- Shows file sizes
- Provides example command to run

**Expected Output:**
```
======================================================================
TROUBLED LOAN NOTICE AGENT - CSV FILE REQUIRED
======================================================================

Found 1 CSV file(s) in current directory:
  1. MDF Troubled Loan Schedule_1.csv (45.2 KB)

Usage: python3 scripts/run_notice_agent.py "CSV_FILENAME"

Example:
  python3 scripts/run_notice_agent.py "MDF Troubled Loan Schedule_1.csv"

======================================================================
```

---

### Step 3: Run the Pipeline

```bash
python3 scripts/run_notice_agent.py "MDF Troubled Loan Schedule_1.csv"
```

**What this does:**
- Runs all 3 phases in sequence
- Shows real-time progress
- Generates comprehensive summary

**Expected Output:**

```
======================================================================
TROUBLED LOAN NOTICE AGENT - CONSOLIDATED PIPELINE
======================================================================

Configuration:
  Input CSV:         MDF Troubled Loan Schedule_1.csv
  Review Queue:      Review_Queue_Output.csv
  Notices Output:    output/notices/
  Audit Log:         Notice_Audit_Log.csv

Verifying template files...
✓ All template files found

Generated Batch ID: BATCH-20260118-XXXXXX

======================================================================
PHASE 1: CSV PARSING & ANOMALY DETECTION
======================================================================

Reading CSV file: MDF Troubled Loan Schedule_1.csv
✓ Parsed 24 records

Classifying notice types...
Running anomaly detection...

Exporting Review Queue to: Review_Queue_Output.csv
✓ Phase 1 Complete

======================================================================
PHASE 2: NOTICE DOCUMENT GENERATION
======================================================================

Loading review queue: Review_Queue_Output.csv
✓ Found 24 PENDING records

Notice Type Distribution:
  Type 1 (Breach):  10
  Type 2 (Default): 2
  Type 3 (Final):   12

Generating notices...

  Processing Notice Type 1 (10 records)...
    [1/10] 1068 - ✓
    [2/10] 1081 - ✓
    ... (more)
    [10/10] 96001 - ✓

  Processing Notice Type 2 (2 records)...
    [1/2] 5616 - ✓
    [2/2] 8502 - ✓

  Processing Notice Type 3 (12 records)...
    [1/12] 3504 - ✓ (Flags: NO_PRIOR_NOTICES)
    [2/12] 1051-1 - ✓ (Flags: NO_PRIOR_NOTICES)
    ... (more)
    [12/12] 1035 - ✓ (Flags: NO_PRIOR_NOTICES)

✓ Phase 2 Complete
  Successfully generated: 24 notices

======================================================================
PHASE 3: AUDIT LOG GENERATION
======================================================================

Loading review queue: Review_Queue_Output.csv
Scanning generated notices: output/notices
✓ Found 24 generated notice files
Built 24 audit records

Appending to audit log: Notice_Audit_Log.csv
✓ Phase 3 Complete


======================================================================
TROUBLED LOAN NOTICE AGENT - FINAL SUMMARY
======================================================================

Run Information:
  Input File:        MDF Troubled Loan Schedule_1.csv
  Batch ID:          BATCH-20260118-XXXXXX
  Timestamp:         2026-01-18 XX:XX:XX

──────────────────────────────────────────────────────────────────────
PHASE 1: CSV Parsing & Anomaly Detection
──────────────────────────────────────────────────────────────────────
  Total Records:     24

  Notice Type Distribution:
    Type 1 (Breach):     10
    Type 2 (Default):    2
    Type 3 (Final):      12
    Manual Review:       0

  Anomaly Detection:
    Records Flagged:     24/24
    Anomaly Breakdown:
      FUND_EXCLUSION: 20
      MISSING_EMAIL: 24
      MISSING_REQUIRED: 1
      OUTLIER_AMOUNT: 3

──────────────────────────────────────────────────────────────────────
PHASE 2: Notice Document Generation
──────────────────────────────────────────────────────────────────────
  Successfully Generated: 24 notices
    Type 1: 10 notices
    Type 2: 2 notices
    Type 3: 12 notices

  Failed Generation:      0 records

──────────────────────────────────────────────────────────────────────
PHASE 3: Audit Log
──────────────────────────────────────────────────────────────────────
  Records Logged:        24

──────────────────────────────────────────────────────────────────────
Output Files Created
──────────────────────────────────────────────────────────────────────
  Review Queue:          Review_Queue_Output.csv
  Generated Notices:     output/notices/ (24 files)
  Audit Log:             Notice_Audit_Log.csv

  Verified Files:
    Notices:             24 .docx files
    Audit Log:           24 total records (all batches)

======================================================================
✓ PIPELINE COMPLETE
======================================================================
```

---

## 📊 Verify Results

### Check Generated Notices
```bash
ls -l output/notices/
```

Expected: 24 .docx files with timestamped names

### Check Review Queue
```bash
head -5 Review_Queue_Output.csv
```

Expected: CSV with loan details and AI flags

### Check Audit Log
```bash
cat Notice_Audit_Log.csv | wc -l
```

Expected: 25 lines (1 header + 24 records)

### Open a Sample Notice
```bash
open "output/notices/RORE, Inc. - Loan 1068 - Notice 1 - 2026-01-18.docx"
```

Expected: Word document with all placeholders filled in

---

## 🎭 Demo Talking Points

### Phase 1: Intelligent Parsing
- **Automated Classification:** Loans automatically sorted into Notice Types 1, 2, or 3 based on delinquency
- **5 Anomaly Detectors:** Catches missing data, fund exclusions, duplicates, and outliers
- **Review Queue:** Human-readable CSV for oversight

### Phase 2: Smart Document Generation
- **Template-Based:** Uses Word templates with placeholders
- **Prior Notice Lookup:** Notice Type 3 automatically references earlier notices
- **Error Handling:** Continues processing even if individual records fail
- **AI Flags:** Unusual situations flagged for review (e.g., `NO_PRIOR_NOTICES`)

### Phase 3: Permanent Audit Trail
- **Batch Tracking:** Each run gets unique ID
- **Complete History:** Append-only log preserves all operations
- **Traceability:** Links notices back to source data
- **Compliance Ready:** Timestamped records for audit purposes

---

## 🔄 Running Multiple Times

### First Run (Fresh Environment)
- All Notice Type 3s will show `NO_PRIOR_NOTICES` flag
- This is expected since there's no history yet

### Second Run (Same CSV)
- Notice Type 3s will find the previous notices in audit log
- Prior notice dates automatically populated
- Demonstrates the lookup feature working

### Third+ Runs
- Audit log grows with each batch
- Can track history of notice generations over time

---

## 🎯 Key Features to Highlight

### 1. **Single Command Execution**
   - No manual steps between phases
   - Entire pipeline in one command

### 2. **Intelligent CSV Handling**
   - Lists available files if none specified
   - Provides helpful error messages
   - Works with any properly formatted CSV

### 3. **Prior Notice Integration**
   - Notice Type 3 automatically looks up history
   - No manual date entry needed
   - Flags unusual sequences

### 4. **Comprehensive Reporting**
   - Real-time progress updates
   - Detailed final summary
   - Success/failure tracking

### 5. **Production Ready**
   - Robust error handling
   - Complete audit trail
   - Extensible architecture

---

## 💡 Demo Tips

### Before Demo
1. ✅ Run `scripts/reset_for_demo.py` to ensure clean state
2. ✅ Have CSV file ready and accessible
3. ✅ Close unnecessary terminal windows

### During Demo
1. **Show the reset script** - demonstrates clean slate capability
2. **Run without arguments first** - shows CSV file discovery
3. **Run the full pipeline** - emphasize hands-off nature
4. **Open a generated notice** - show quality of output
5. **Show the audit log** - emphasize traceability

### After Demo
1. Show `Review_Queue_Output.csv` - human oversight capability
2. Highlight AI flags - intelligent anomaly detection
3. Discuss extensibility - easy to add new features

---

## 🚨 Troubleshooting During Demo

### If CSV file not found:
```bash
python3 scripts/run_notice_agent.py
# Shows available files
```

### If templates missing:
- Check current directory for template .docx files
- Error message will list which ones are missing

### If python-docx not installed:
```bash
pip3 install python-docx
```

---

## 📈 Demo Metrics to Emphasize

- **100% Success Rate** - All 24 notices generated successfully
- **5 Anomaly Types** - Comprehensive data quality checking
- **3 Notice Types** - Automated classification
- **Complete Audit Trail** - Every operation logged
- **Prior Notice Tracking** - Smart lookup for Notice Type 3

---

## ✅ Demo Checklist

Before starting:
- [ ] Environment reset completed
- [ ] CSV file accessible
- [ ] Templates verified
- [ ] Terminal window clean

During demo:
- [ ] Show reset script functionality
- [ ] Demonstrate CSV file discovery
- [ ] Run full pipeline
- [ ] Show generated notices
- [ ] Display audit log

After demo:
- [ ] Review final summary
- [ ] Highlight key features
- [ ] Discuss production readiness
- [ ] Answer questions

---

## 🎓 What This Demo Shows

This demo demonstrates a **production-ready, end-to-end automated workflow** for:
- Processing troubled loan data
- Generating legal notices
- Maintaining compliance audit trails
- Providing human oversight capabilities

**Key Differentiators:**
- Fully automated pipeline (no manual steps)
- Intelligent anomaly detection
- Prior notice tracking
- Complete traceability
- Extensible architecture

---

**Ready for Demo?** Run these two commands:

```bash
python3 scripts/reset_for_demo.py
python3 scripts/run_notice_agent.py "MDF Troubled Loan Schedule_1.csv"
```

That's it! 🚀
