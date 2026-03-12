#!/usr/bin/env python3
"""
Troubled Loan Notice Agent - Consolidated End-to-End Workflow
Runs the complete pipeline: Parse CSV → Detect Anomalies → Generate Notices → Audit Log
"""

import sys
import os
import csv
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import from package modules
from notices.parser import parse_csv, classify_notice_type, detect_anomalies, export_review_queue
from notices.generator import load_review_queue, load_loan_details, generate_notice
from notices.audit_log import generate_batch_id, append_to_audit_log
import config


def verify_template_files() -> tuple[bool, list[str]]:
    """Verify all required template files exist"""
    missing = []
    for notice_type, template_file in config.TEMPLATE_FILES.items():
        if not template_file.exists():
            missing.append(f"Notice {notice_type}: {template_file}")

    return len(missing) == 0, missing


def run_phase1(csv_file: str, review_queue_file: str) -> tuple[int, dict]:
    """
    Phase 1: Parse CSV and run anomaly detection
    Returns: (total_records, stats_dict)
    """
    print("\n" + "="*70)
    print("PHASE 1: CSV PARSING & ANOMALY DETECTION")
    print("="*70)

    print(f"\nReading CSV file: {csv_file}")
    records = parse_csv(csv_file)
    print(f"✓ Parsed {len(records)} records")

    # Classify notice types
    print("\nClassifying notice types...")
    for record in records:
        record.notice_type = classify_notice_type(record.delinquency_status)

    # Detect anomalies
    print("Running anomaly detection...")
    detect_anomalies(records)

    # Count statistics
    notice_type_counts = defaultdict(int)
    manual_classification = 0
    anomaly_counts = defaultdict(int)

    for record in records:
        if record.notice_type:
            notice_type_counts[record.notice_type] += 1
        else:
            manual_classification += 1

        # Count anomaly types
        for anomaly in record.anomalies:
            anomaly_counts[anomaly['code']] += 1

    stats = {
        'total_records': len(records),
        'notice_type_1': notice_type_counts[1],
        'notice_type_2': notice_type_counts[2],
        'notice_type_3': notice_type_counts[3],
        'manual_classification': manual_classification,
        'anomaly_counts': dict(anomaly_counts),
        'records_with_anomalies': sum(1 for r in records if r.anomalies)
    }

    # Export review queue
    print(f"\nExporting Review Queue to: {review_queue_file}")
    export_review_queue(records, review_queue_file)

    print("✓ Phase 1 Complete")

    return len(records), stats


def run_phase2(review_queue_file: str, source_csv_file: str, output_dir: str, batch_id: str) -> tuple[int, dict, list]:
    """
    Phase 2: Generate notice documents
    Returns: (success_count, notice_counts, failed_records)
    """
    print("\n" + "="*70)
    print("PHASE 2: NOTICE DOCUMENT GENERATION")
    print("="*70)

    template_files = {k: str(v) for k, v in config.TEMPLATE_FILES.items()}

    # Create output directory
    Path(output_dir).mkdir(exist_ok=True)

    # Load review queue
    print(f"\nLoading review queue: {review_queue_file}")
    records = load_review_queue(review_queue_file)

    # Filter for PENDING status
    pending_records = [r for r in records if r.get('Status') == 'PENDING']
    print(f"✓ Found {len(pending_records)} PENDING records")

    # Group by notice type
    records_by_type = {1: [], 2: [], 3: []}
    for record in pending_records:
        notice_type = record.get('Notice Type', '')
        if notice_type in ['1', '2', '3']:
            records_by_type[int(notice_type)].append(record)

    print(f"\nNotice Type Distribution:")
    print(f"  Type 1 (Breach):  {len(records_by_type[1])}")
    print(f"  Type 2 (Default): {len(records_by_type[2])}")
    print(f"  Type 3 (Final):   {len(records_by_type[3])}")

    if not any(records_by_type.values()):
        print("\n⚠ No records to process")
        return 0, {1: 0, 2: 0, 3: 0}, []

    # Process all records
    print(f"\nGenerating notices...")
    success_count = 0
    failed_records = []
    notice_counts = {1: 0, 2: 0, 3: 0}
    today_str = datetime.now().strftime('%Y-%m-%d')

    for notice_type in [1, 2, 3]:
        records = records_by_type[notice_type]
        if not records:
            continue

        print(f"\n  Processing Notice Type {notice_type} ({len(records)} records)...")

        for i, record in enumerate(records, 1):
            loan_id = record['Loan ID']
            borrower_name = record['Borrower Name']

            try:
                # Load full loan details
                loan_details = load_loan_details(loan_id, source_csv_file)

                if not loan_details:
                    print(f"    [{i}/{len(records)}] {loan_id} - FAILED (loan details not found)")
                    failed_records.append({
                        'loan_id': loan_id,
                        'borrower': borrower_name,
                        'reason': 'Loan details not found in source CSV'
                    })
                    continue

                # Generate output filename
                output_filename = f"{borrower_name} - Loan {loan_id} - Notice {notice_type} - {today_str}.docx"
                output_path = Path(output_dir) / output_filename

                # Generate notice
                replacements, notice_ai_flags = generate_notice(
                    record, loan_details, template_files[notice_type], str(output_path), notice_type
                )

                # Display progress with flags if any
                if notice_ai_flags:
                    print(f"    [{i}/{len(records)}] {loan_id} - ✓ (Flags: {', '.join(notice_ai_flags)})")
                else:
                    print(f"    [{i}/{len(records)}] {loan_id} - ✓")

                success_count += 1
                notice_counts[notice_type] += 1

            except Exception as e:
                print(f"    [{i}/{len(records)}] {loan_id} - FAILED ({str(e)})")
                failed_records.append({
                    'loan_id': loan_id,
                    'borrower': borrower_name,
                    'reason': str(e)
                })

    print(f"\n✓ Phase 2 Complete")
    print(f"  Successfully generated: {success_count} notices")
    if failed_records:
        print(f"  Failed: {len(failed_records)} records")

    return success_count, notice_counts, failed_records


def run_phase3(review_queue_file: str, generated_notices_dir: str, audit_log_file: str, batch_id: str) -> int:
    """
    Phase 3: Build and append to audit log
    Returns: number of records logged
    """
    print("\n" + "="*70)
    print("PHASE 3: AUDIT LOG GENERATION")
    print("="*70)

    # Load review queue
    print(f"\nLoading review queue: {review_queue_file}")
    review_records = load_review_queue(review_queue_file)

    # Get list of generated notice files
    print(f"Scanning generated notices: {generated_notices_dir}")
    generated_files = {}
    for file_path in Path(generated_notices_dir).glob('*.docx'):
        filename = file_path.name
        if ' - Loan ' in filename:
            parts = filename.split(' - Loan ')
            if len(parts) >= 2:
                loan_id_part = parts[1].split(' - ')[0]
                generated_files[loan_id_part] = filename

    print(f"✓ Found {len(generated_files)} generated notice files")

    # Build audit records
    audit_records = []
    timestamp = datetime.now().isoformat()

    for record in review_records:
        loan_id = record.get('Loan ID', '')
        notice_type = record.get('Notice Type', '')

        if loan_id in generated_files:
            audit_record = {
                'Timestamp': timestamp,
                'Batch ID': batch_id,
                'Loan ID': loan_id,
                'Borrower Name': record.get('Borrower Name', ''),
                'Fund': record.get('Fund', ''),
                'Notice Type': notice_type,
                'AI Flags': record.get('AI Flags', ''),
                'Resolution': 'GENERATED',
                'Reviewer': '',
                'Review Notes': '',
                'Draft Created': 'FALSE',
                'PDF Path': generated_files[loan_id],
                'Email Draft ID': ''
            }
            audit_records.append(audit_record)

    print(f"Built {len(audit_records)} audit records")

    # Append to audit log
    print(f"\nAppending to audit log: {audit_log_file}")
    append_to_audit_log(audit_records, audit_log_file, batch_id)

    print("✓ Phase 3 Complete")

    return len(audit_records)


def print_final_summary(csv_file: str, batch_id: str, phase1_stats: dict,
                       phase2_success: int, phase2_notice_counts: dict,
                       phase2_failed: list, phase3_logged: int,
                       review_queue_file: str, notices_dir: str, audit_log_file: str):
    """Print comprehensive final summary"""

    print("\n\n" + "="*70)
    print("TROUBLED LOAN NOTICE AGENT - FINAL SUMMARY")
    print("="*70)

    # Run information
    print(f"\nRun Information:")
    print(f"  Input File:        {csv_file}")
    print(f"  Batch ID:          {batch_id}")
    print(f"  Timestamp:         {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Phase 1 Summary
    print(f"\n{'─'*70}")
    print("PHASE 1: CSV Parsing & Anomaly Detection")
    print(f"{'─'*70}")
    print(f"  Total Records:     {phase1_stats['total_records']}")
    print(f"\n  Notice Type Distribution:")
    print(f"    Type 1 (Breach):     {phase1_stats['notice_type_1']}")
    print(f"    Type 2 (Default):    {phase1_stats['notice_type_2']}")
    print(f"    Type 3 (Final):      {phase1_stats['notice_type_3']}")
    print(f"    Manual Review:       {phase1_stats['manual_classification']}")

    print(f"\n  Anomaly Detection:")
    print(f"    Records Flagged:     {phase1_stats['records_with_anomalies']}/{phase1_stats['total_records']}")
    if phase1_stats['anomaly_counts']:
        print(f"    Anomaly Breakdown:")
        for anomaly_code, count in sorted(phase1_stats['anomaly_counts'].items()):
            print(f"      {anomaly_code}: {count}")

    # Phase 2 Summary
    print(f"\n{'─'*70}")
    print("PHASE 2: Notice Document Generation")
    print(f"{'─'*70}")
    print(f"  Successfully Generated: {phase2_success} notices")
    print(f"    Type 1: {phase2_notice_counts[1]} notices")
    print(f"    Type 2: {phase2_notice_counts[2]} notices")
    print(f"    Type 3: {phase2_notice_counts[3]} notices")

    if phase2_failed:
        print(f"\n  Failed Generation:      {len(phase2_failed)} records")
        print(f"    Failed Records:")
        for record in phase2_failed[:5]:  # Show first 5
            print(f"      • Loan {record['loan_id']}: {record['reason']}")
        if len(phase2_failed) > 5:
            print(f"      ... and {len(phase2_failed) - 5} more")
    else:
        print(f"\n  Failed Generation:      0 records")

    # Phase 3 Summary
    print(f"\n{'─'*70}")
    print("PHASE 3: Audit Log")
    print(f"{'─'*70}")
    print(f"  Records Logged:        {phase3_logged}")

    # Output Files
    print(f"\n{'─'*70}")
    print("Output Files Created")
    print(f"{'─'*70}")
    print(f"  Review Queue:          {review_queue_file}")
    print(f"  Generated Notices:     {notices_dir}/ ({phase2_success} files)")
    print(f"  Audit Log:             {audit_log_file}")

    # Count files in directories
    if Path(notices_dir).exists():
        notice_files = list(Path(notices_dir).glob('*.docx'))
        print(f"\n  Verified Files:")
        print(f"    Notices:             {len(notice_files)} .docx files")

    if Path(audit_log_file).exists():
        with open(audit_log_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            total_audit_records = len(list(reader))
        print(f"    Audit Log:           {total_audit_records} total records (all batches)")

    print(f"\n{'='*70}")
    print("✓ PIPELINE COMPLETE")
    print("="*70)


def main():
    """Main execution - run complete pipeline"""

    # Configuration
    review_queue_file = str(config.REVIEW_QUEUE_CSV)
    notices_dir = str(config.GENERATED_NOTICES_DIR)
    audit_log_file = str(config.AUDIT_LOG_CSV)

    # Handle CSV file argument
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
        # If not an absolute path and file doesn't exist, look in data directory
        if not os.path.isabs(csv_file) and not Path(csv_file).exists():
            data_path = config.DATA_DIR / csv_file
            if data_path.exists():
                csv_file = str(data_path)
    else:
        # No argument provided - show available CSV files
        print("="*70)
        print("TROUBLED LOAN NOTICE AGENT - CSV FILE REQUIRED")
        print("="*70)

        # Find all CSV files in data directory
        csv_files = list(config.DATA_DIR.glob('*.csv'))
        # Exclude output files
        csv_files = [f for f in csv_files if f.name not in ['Review_Queue_Output.csv', 'Notice_Audit_Log.csv']]

        if csv_files:
            print(f"\nFound {len(csv_files)} CSV file(s) in {config.DATA_DIR}:")
            for i, csv_path in enumerate(csv_files, 1):
                size = csv_path.stat().st_size
                size_kb = size / 1024
                print(f"  {i}. {csv_path.name} ({size_kb:.1f} KB)")

            print(f"\nUsage: python3 run_notice_agent.py \"CSV_FILENAME\"")
            print(f"\nExample:")
            print(f"  python3 run_notice_agent.py \"{csv_files[0].name}\"")
        else:
            print(f"\nNo CSV files found in {config.DATA_DIR}.")
            print(f"\nUsage: python3 run_notice_agent.py \"path/to/your/file.csv\"")
            print(f"Example: python3 run_notice_agent.py \"{config.DEFAULT_CSV}\"")

        print("\n" + "="*70)
        sys.exit(1)

    source_csv_file = csv_file  # Use same file for lookups

    print("="*70)
    print("TROUBLED LOAN NOTICE AGENT - CONSOLIDATED PIPELINE")
    print("="*70)
    print(f"\nConfiguration:")
    print(f"  Input CSV:         {csv_file}")
    print(f"  Review Queue:      {review_queue_file}")
    print(f"  Notices Output:    {notices_dir}/")
    print(f"  Audit Log:         {audit_log_file}")

    # Verify input file exists
    if not Path(csv_file).exists():
        print(f"\n❌ ERROR: CSV file '{csv_file}' not found.")

        # Show available CSV files as suggestions
        csv_files = list(config.DATA_DIR.glob('*.csv'))
        csv_files = [f for f in csv_files if f.name not in ['Review_Queue_Output.csv', 'Notice_Audit_Log.csv']]

        if csv_files:
            print(f"\nDid you mean one of these?")
            for csv_path in csv_files[:5]:  # Show up to 5 suggestions
                print(f"  • {csv_path.name}")

        print(f"\nUsage: python3 run_notice_agent.py \"CSV_FILENAME\"")
        sys.exit(1)

    # Verify template files exist
    print(f"\nVerifying template files...")
    templates_ok, missing_templates = verify_template_files()

    if not templates_ok:
        print(f"\n❌ ERROR: Missing template files:")
        for template in missing_templates:
            print(f"  - {template}")
        print(f"\nPlease ensure all template files are in {config.TEMPLATES_DIR}.")
        sys.exit(1)

    print("✓ All template files found")

    # Generate batch ID for this run
    batch_id = generate_batch_id()
    print(f"\nGenerated Batch ID: {batch_id}")

    try:
        # Run Phase 1: Parse CSV and detect anomalies
        total_records, phase1_stats = run_phase1(csv_file, review_queue_file)

        # Run Phase 2: Generate notices
        phase2_success, phase2_notice_counts, phase2_failed = run_phase2(
            review_queue_file, source_csv_file, notices_dir, batch_id
        )

        # Run Phase 3: Build audit log
        phase3_logged = run_phase3(
            review_queue_file, notices_dir, audit_log_file, batch_id
        )

        # Print final summary
        print_final_summary(
            csv_file, batch_id, phase1_stats,
            phase2_success, phase2_notice_counts, phase2_failed,
            phase3_logged, review_queue_file, notices_dir, audit_log_file
        )

    except Exception as e:
        print(f"\n❌ PIPELINE ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
