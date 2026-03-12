#!/usr/bin/env python3
"""
Phase 3a: Audit Log for Troubled Loan Notice Agent
"""

import csv
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import List, Dict


def generate_batch_id() -> str:
    """Generate unique batch ID for this processing run"""
    return datetime.now().strftime('BATCH-%Y%m%d-%H%M%S')


def append_to_audit_log(records: List[Dict], audit_log_file: str, batch_id: str) -> None:
    """Append records to audit log CSV"""

    # Check if file exists to determine if we need to write headers
    file_exists = Path(audit_log_file).exists()

    fieldnames = [
        'Timestamp PST',
        'Batch ID',
        'Loan ID',
        'Borrower Name',
        'Originating Fund',
        'Contact Email',
        'Notice Type',
        'AI Flags',
        'Resolution',
        'Notice Date',
        'Reviewer',
        'Review Notes',
        'Draft Created',
        'PDF Path',
        'Email Draft ID'
    ]

    with open(audit_log_file, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        # Write header only if file is new
        if not file_exists:
            writer.writeheader()

        # Write all records
        for record in records:
            writer.writerow(record)

    print(f"\n✓ Audit log updated: {audit_log_file}")
    print(f"  Records logged: {len(records)}")
    print(f"  Batch ID: {batch_id}")


def load_review_queue(csv_file: str) -> List[Dict]:
    """Load records from Review Queue CSV"""
    records = []
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records


def build_audit_records(review_queue_file: str, generated_notices_dir: str, batch_id: str) -> List[Dict]:
    """Build audit log records from review queue and generated notices"""

    # Load review queue
    review_records = load_review_queue(review_queue_file)

    # Get list of generated notice files
    generated_files = {}
    for file_path in Path(generated_notices_dir).glob('*.docx'):
        # Extract loan ID from filename (format: "Borrower - Loan XXXX - Notice X - Date.docx")
        filename = file_path.name
        if ' - Loan ' in filename:
            parts = filename.split(' - Loan ')
            if len(parts) >= 2:
                loan_id_part = parts[1].split(' - ')[0]
                generated_files[loan_id_part] = filename

    # Build audit records
    audit_records = []
    pst = ZoneInfo("America/Los_Angeles")
    timestamp = datetime.now(pst).strftime("%Y-%m-%d %H:%M:%S")

    for record in review_records:
        loan_id = record.get('Loan ID', '')
        notice_type = record.get('Notice Type', '')

        # Check if notice was generated for this loan
        if loan_id in generated_files:
            audit_record = {
                'Timestamp PST': timestamp,
                'Batch ID': batch_id,
                'Loan ID': loan_id,
                'Borrower Name': record.get('Borrower Name', ''),
                'Originating Fund': record.get('Originating Fund', ''),
                'Contact Email': record.get('Contact Email', ''),
                'Notice Type': notice_type,
                'AI Flags': record.get('AI Flags', ''),
                'Resolution': 'GENERATED',
                'Notice Date': record.get('Notice Date', ''),
                'Reviewer': '',
                'Review Notes': '',
                'Draft Created': 'FALSE',
                'PDF Path': generated_files[loan_id],
                'Email Draft ID': ''
            }
            audit_records.append(audit_record)

    return audit_records


def display_sample_records(audit_log_file: str, num_rows: int = 3) -> None:
    """Display sample records from audit log"""

    if not Path(audit_log_file).exists():
        print("Audit log file not found.")
        return

    with open(audit_log_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        print("No records in audit log.")
        return

    print(f"\nAudit Log Sample (first {num_rows} rows):")
    print("=" * 100)

    # Get the last N rows (most recent)
    sample_rows = rows[-num_rows:]

    for i, row in enumerate(sample_rows, 1):
        print(f"\nRecord {i}:")
        print(f"  Timestamp:     {row.get('Timestamp', '')[:19]}")
        print(f"  Batch ID:      {row.get('Batch ID', '')}")
        print(f"  Loan ID:       {row.get('Loan ID', '')}")
        print(f"  Borrower:      {row.get('Borrower Name', '')[:40]}")
        print(f"  Notice Type:   {row.get('Notice Type', '')}")
        print(f"  AI Flags:      {row.get('AI Flags', '')[:50]}")
        print(f"  Resolution:    {row.get('Resolution', '')}")
        print(f"  PDF Path:      {row.get('PDF Path', '')[:60]}")


def main():
    """Main execution"""
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import REVIEW_QUEUE_CSV, GENERATED_NOTICES_DIR, AUDIT_LOG_CSV

    # File paths
    review_queue_file = str(REVIEW_QUEUE_CSV)
    generated_notices_dir = str(GENERATED_NOTICES_DIR)
    audit_log_file = str(AUDIT_LOG_CSV)

    # Verify files exist
    if not Path(review_queue_file).exists():
        print(f"Error: Review Queue file '{review_queue_file}' not found.")
        return

    if not Path(generated_notices_dir).exists():
        print(f"Error: Generated Notices directory '{generated_notices_dir}' not found.")
        return

    print("=" * 70)
    print("PHASE 3A: BUILDING AUDIT LOG")
    print("=" * 70)

    # Generate batch ID
    batch_id = generate_batch_id()
    print(f"\nGenerated Batch ID: {batch_id}")

    # Build audit records from review queue and generated notices
    print(f"\nProcessing records from: {review_queue_file}")
    print(f"Scanning generated notices in: {generated_notices_dir}")

    audit_records = build_audit_records(review_queue_file, generated_notices_dir, batch_id)

    print(f"\nBuilt {len(audit_records)} audit records")

    # Append to audit log
    append_to_audit_log(audit_records, audit_log_file, batch_id)

    # Display sample records
    display_sample_records(audit_log_file, num_rows=3)

    # Show total records in audit log
    with open(audit_log_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        total_records = len(list(reader))

    print(f"\n{'=' * 70}")
    print(f"Total records in audit log: {total_records}")
    print(f"Audit log location: {audit_log_file}")


if __name__ == '__main__':
    main()
