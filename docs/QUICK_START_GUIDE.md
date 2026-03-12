# Troubled Loan Notice Agent - Quick Start Guide

## 🚀 Run the Complete Pipeline

### Single Command
```bash
cd "Claude Code Repository"
python3 scripts/run_notice_agent.py
```

That's it! The pipeline will:
1. Parse your CSV
2. Detect anomalies
3. Generate all notices
4. Create audit log
5. Show comprehensive summary

---

## 📋 Prerequisites

### Required Files
- ✅ `MDF Troubled Loan Schedule_1.csv` (or your CSV file)
- ✅ `templates/Template_Notice of Breach (#1).docx`
- ✅ `templates/Template_Notice of Default (#2).docx`
- ✅ `templates/Template_Final Notice of Default (#3).docx`

### Required Python Packages
```bash
pip3 install python-docx
```

---

## 📂 What You'll Get

### Output Files
```
output/notices/
├── Borrower 1 - Loan 1068 - Notice 1 - 2026-01-18.docx
├── Borrower 2 - Loan 5616 - Notice 2 - 2026-01-18.docx
├── Borrower 3 - Loan 3504 - Notice 3 - 2026-01-18.docx
└── ... (all other notices)

Review_Queue_Output.csv
Notice_Audit_Log.csv
```

---

## 🎯 Expected Results

### Summary Report Shows
- **Total Records Processed:** 24
- **Notice Type Distribution:**
  - Type 1 (Breach): 10
  - Type 2 (Default): 2
  - Type 3 (Final): 12
- **Anomalies Detected:** All flagged appropriately
- **Success Rate:** 100% (24/24 generated)

---

## 🔍 Verify Results

### Check Generated Notices
```bash
ls -l output/notices/
```
Should show 24 .docx files

### Check Audit Log
```bash
cat Notice_Audit_Log.csv | wc -l
```
Should show increasing record count

### Check Review Queue
```bash
head Review_Queue_Output.csv
```
Shows all loans with AI flags

---

## 🛠️ Custom CSV File

```bash
python3 scripts/run_notice_agent.py "path/to/your/file.csv"
```

---

## ⚠️ Troubleshooting

### Error: "CSV file not found"
- Check filename matches exactly (including spaces)
- Use full path if not in current directory

### Error: "Missing template files"
- Ensure all 3 template .docx files are present
- Check filenames match exactly

### Import Errors
- Install python-docx: `pip3 install python-docx`

---

## 📊 Understanding the Output

### Review Queue CSV
Contains all loans with:
- AI flags (MISSING_EMAIL, FUND_EXCLUSION, etc.)
- Status (PENDING by default)
- Notice type classification

### Generated Notices
Word documents with:
- All placeholders replaced
- Formatted addresses and dates
- Notice Type 3 includes prior notice dates

### Audit Log
Permanent record of:
- What was generated
- When it was generated
- Which batch it belongs to
- AI flags detected

---

## 🔄 Re-Running the Pipeline

You can run the pipeline multiple times:
- Review Queue: **Overwritten** each time
- Generated Notices: **Replaced** (same filenames)
- Audit Log: **Appended** (history preserved)

Each run gets a unique Batch ID (e.g., `BATCH-20260118-160445`)

---

## 📈 What Happens with Prior Notices

### First Run
- Notice Type 3 gets flagged: `NO_PRIOR_NOTICE_2`
- Placeholder text remains: "**SEE AUDIT LOG**"
- This is expected!

### Subsequent Runs (Same Loans)
- If Notice 2 was previously generated, Notice 3 will find it
- Prior notice dates automatically populated
- No manual intervention needed

---

## 💡 Tips

1. **Always check the final summary** - it shows everything that happened
2. **Review AI flags** - they indicate records needing human review
3. **Audit log preserves history** - you can track all notice generations
4. **Notice Type 3** - will find prior notices if they exist in audit log

---

## 📞 Need Help?

### Check Documentation
- `docs/PHASE_4_CONSOLIDATED_PIPELINE_SUMMARY.md` - Full pipeline details
- `docs/PHASE_3B_PRIOR_NOTICE_LOOKUP_SUMMARY.md` - Prior notice feature

### Common Issues
- Missing files → Check prerequisites
- Python errors → Install python-docx package
- Import errors → Ensure all phase*.py files present

---

## ✅ Success Checklist

After running, you should have:
- [ ] Console shows "✓ PIPELINE COMPLETE"
- [ ] Review_Queue_Output.csv created
- [ ] output/notices/ folder has 24 .docx files
- [ ] Notice_Audit_Log.csv updated
- [ ] Final summary shows 100% success rate

---

## 🎉 You're Done!

Your notices are ready for review in the `output/notices/` folder!

Review the `Review_Queue_Output.csv` to see which records have AI flags requiring human attention.
