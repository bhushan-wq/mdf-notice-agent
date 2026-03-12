# Demo Quick Reference Card

## 🚀 Two-Command Demo

```bash
# 1. Reset environment (clean slate)
python3 scripts/reset_for_demo.py

# 2. Run the pipeline
python3 scripts/run_notice_agent.py "MDF Troubled Loan Schedule_1.csv"
```

---

## 📝 Alternative Flows

### If you don't remember the CSV filename:
```bash
python3 scripts/run_notice_agent.py
# Shows available CSV files with sizes
```

### If CSV file has spaces in name:
```bash
python3 scripts/run_notice_agent.py "My File Name.csv"
# Use quotes!
```

### If you want to skip the reset confirmation:
```bash
echo "yes" | python3 scripts/reset_for_demo.py
```

---

## ✅ Expected Outcomes

### After reset_for_demo.py:
- ✓ output/notices/ folder cleared (24 files deleted)
- ✓ Review_Queue_Output.csv deleted
- ✓ Notice_Audit_Log.csv deleted
- ✓ Templates preserved
- ✓ Source CSV preserved

### After run_notice_agent.py:
- ✓ Review_Queue_Output.csv created (24 records)
- ✓ output/notices/ has 24 .docx files
- ✓ Notice_Audit_Log.csv created (24 records)
- ✓ 100% success rate
- ✓ Console shows comprehensive summary

---

## 📊 Key Numbers to Mention

| Metric | Value |
|--------|-------|
| Total Records | 24 |
| Notice Type 1 | 10 |
| Notice Type 2 | 2 |
| Notice Type 3 | 12 |
| Success Rate | 100% |
| Anomalies Detected | 24/24 |
| Processing Time | ~5 seconds |

---

## 🎯 Key Demo Points

1. **Single Command** - One command runs entire pipeline
2. **Clean Slate** - Reset script for reproducible demos
3. **Smart CSV Discovery** - Lists available files
4. **Prior Notice Lookup** - Notice 3 references history
5. **Comprehensive Reporting** - Detailed summary with stats
6. **Audit Trail** - Every operation logged

---

## 🔍 Files to Show

```bash
# Show generated notices
ls -l output/notices/

# Show review queue (first 5 lines)
head -5 Review_Queue_Output.csv

# Count audit log entries
wc -l Notice_Audit_Log.csv

# Open a sample notice
open "output/notices/RORE, Inc. - Loan 1068 - Notice 1 - 2026-01-18.docx"
```

---

## 💡 What Makes This Special

- **Zero Manual Steps** - Fully automated pipeline
- **Intelligent Flagging** - 5 types of anomaly detection
- **Prior Notice Tracking** - Automatic historical lookup
- **Production Ready** - Robust error handling
- **Complete Traceability** - Permanent audit trail

---

## ⚡ Troubleshooting

| Problem | Solution |
|---------|----------|
| CSV not found | Run without args to see available files |
| Templates missing | Check for 3 .docx template files |
| Import error | `pip3 install python-docx` |
| Permission denied | Check file/folder permissions |

---

## 📈 Success Criteria

After demo, you should have:
- [x] Console shows "✓ PIPELINE COMPLETE"
- [x] 24 .docx files in output/notices/
- [x] Review_Queue_Output.csv exists
- [x] Notice_Audit_Log.csv exists
- [x] Final summary shows 100% success

---

## 🎬 Demo Script (30 seconds)

```bash
# "Let me show you a clean demo from scratch..."
python3 scripts/reset_for_demo.py
# Type: yes

# "Now watch the entire pipeline run with a single command..."
python3 scripts/run_notice_agent.py "MDF Troubled Loan Schedule_1.csv"

# "And in about 5 seconds, we have 24 fully-generated notices
# with complete audit trails. Let's look at one..."
open "output/notices/RORE, Inc. - Loan 1068 - Notice 1 - 2026-01-18.docx"
```

---

**That's it! Two commands, 24 notices, complete traceability.** 🎉
