#!/usr/bin/env python3
"""
MDF Troubled Loan Notice Agent - Review Queue Generator
Parses CSV, detects anomalies, and writes to Google Sheets for human review.

This is STEP 1 of the two-step approval workflow:
  1. Run this script to populate Review Queue in Google Sheets
  2. Review and approve records in Google Sheets
  3. Run create_approved_drafts.py to generate documents for approved records

Usage:
    python3 run_review_queue.py "CSV_FILENAME"

Example:
    python3 run_review_queue.py "MDF Troubled Loan Schedule_1.csv"
"""

import sys
import os
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our modules
from notices.parser import parse_csv, detect_anomalies, classify_notice_type, LoanRecord
from integrations.google_sheets import (
    clear_and_write_review_queue,
    test_connection as test_sheets_connection,
    SPREADSHEET_ID
)
from config import DATA_DIR


def list_csv_files():
    """List available CSV files in data/ directory."""
    data_dir = str(DATA_DIR)
    if not os.path.exists(data_dir):
        return []
    csv_files = [os.path.join(data_dir, f) for f in os.listdir(data_dir)
                 if f.endswith(".csv") and "Review_Queue" not in f and "Audit_Log" not in f]
    return csv_files


def run_review_queue_pipeline(csv_filename):
    """
    Parse CSV, detect anomalies, and write to Google Sheets Review Queue.

    Args:
        csv_filename: Path to the input CSV file

    Returns:
        True if successful, False otherwise
    """
    print("=" * 70)
    print("MDF TROUBLED LOAN NOTICE AGENT - REVIEW QUEUE GENERATOR")
    print("=" * 70)
    print()

    # Generate batch ID
    batch_id = f"BATCH-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    print(f"Batch ID: {batch_id}")
    print(f"Input file: {csv_filename}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # Step 0: Test Google Sheets connection
    print("-" * 70)
    print("STEP 0: Testing Google Sheets Connection")
    print("-" * 70)
    print()

    if not test_sheets_connection():
        print("\n✗ Cannot connect to Google Sheets. Aborting.")
        return False
    print()

    # Step 1: Parse CSV and detect anomalies
    print("-" * 70)
    print("STEP 1: Parsing CSV & Detecting Anomalies")
    print("-" * 70)
    print()

    if not os.path.exists(csv_filename):
        print(f"✗ File not found: {csv_filename}")
        return False

    # Parse CSV
    records = parse_csv(csv_filename)
    print(f"  ✓ Parsed {len(records)} records from CSV")

    # Classify notice types
    for record in records:
        record.notice_type = classify_notice_type(record.delinquency_status)

    # Detect anomalies (modifies records in place)
    detect_anomalies(records)

    # Add batch metadata
    for record in records:
        record.batch_id = batch_id
        record.status = "PENDING"

    # Count by notice type
    type_counts = {"1": 0, "2": 0, "3": 0}
    for record in records:
        nt = str(record.notice_type)
        if nt in type_counts:
            type_counts[nt] += 1

    print(f"  Notice Type 1 (Breach):  {type_counts['1']}")
    print(f"  Notice Type 2 (Default): {type_counts['2']}")
    print(f"  Notice Type 3 (Final):   {type_counts['3']}")

    # Count anomalies
    flagged_count = sum(1 for r in records if r.anomalies)
    print(f"  Anomalies detected:      {flagged_count}/{len(records)} records flagged")
    print()

    # Step 2: Write Review Queue to Google Sheets
    print("-" * 70)
    print("STEP 2: Writing Review Queue to Google Sheets")
    print("-" * 70)
    print()

    # Convert LoanRecord dataclass objects to dictionaries for Google Sheets
    records_as_dicts = []
    for record in records:
        # Convert anomalies list to semicolon-separated string
        ai_flags = "; ".join([a["code"] for a in record.anomalies]) if record.anomalies else ""

        record_dict = {
            "loan_id": record.loan_id,
            "borrower_name": record.borrower_name,
            "fund": record.originating_fund,
            "delinquency_status": record.delinquency_status,
            "total_past_due": f"${record.total_past_due:,.2f}",
            "notice_type": str(record.notice_type),
            "ai_flags": ai_flags,
            "status": record.status,
            "reviewer": "",
            "review_notes": "",
            "draft_created": "FALSE",
            "pdf_path": "",
            "batch_id": record.batch_id
        }
        records_as_dicts.append(record_dict)

    try:
        clear_and_write_review_queue(records_as_dicts)
    except Exception as e:
        print(f"  ✗ Failed to write to Google Sheets: {e}")
        return False

    print()

    # Summary
    print("=" * 70)
    print("REVIEW QUEUE GENERATED")
    print("=" * 70)
    print(f"  Batch ID:           {batch_id}")
    print(f"  Records processed:  {len(records)}")
    print(f"  Records flagged:    {flagged_count}")
    print()
    print("Next steps:")
    print("  1. Open the Google Sheets Review Queue")
    print("  2. Review each record and AI flags")
    print("  3. Set Status to 'APPROVED' for records to process")
    print("  4. Set Status to 'REJECTED' for records to skip")
    print("  5. Run create_approved_drafts.py to generate documents")
    print()
    print(f"Spreadsheet URL:")
    print(f"  https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit")
    print()
    print("=" * 70)

    return True


def main():
    """Main execution"""

    # Check for command line arguments
    if len(sys.argv) < 2:
        print("=" * 70)
        print("MDF TROUBLED LOAN NOTICE AGENT - REVIEW QUEUE GENERATOR")
        print("=" * 70)
        print()
        print("Usage: python3 run_review_queue.py \"CSV_FILENAME\"")
        print()
        print("Available CSV files:")
        csv_files = list_csv_files()
        if csv_files:
            for f in csv_files:
                file_path = Path(f)
                size_kb = file_path.stat().st_size / 1024
                print(f"  - {f} ({size_kb:.1f} KB)")
        else:
            print("  (none found)")
        print()
        print("=" * 70)
        sys.exit(1)

    csv_filename = sys.argv[1]

    # Verify file exists
    if not Path(csv_filename).exists():
        print(f"✗ File not found: {csv_filename}")
        print()
        print("Available CSV files:")
        for f in list_csv_files():
            print(f"  - {f}")
        sys.exit(1)

    # Run the pipeline
    success = run_review_queue_pipeline(csv_filename)

    if success:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
