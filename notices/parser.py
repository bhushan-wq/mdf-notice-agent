#!/usr/bin/env python3
"""
Phase 1: CSV Parser and Anomaly Detection for Troubled Loan Notice Agent
"""

import csv
import os
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


@dataclass
class LoanRecord:
    """Structured loan record with parsed fields"""
    originating_fund: str
    loan_id: str
    borrower_name: str
    contact_name: str
    agreement_date: str
    street_address: str
    city: str
    state: str
    zip_code: str
    delinquency_status: str
    total_past_due: float
    current_principal: float
    payment_due_date: str
    contact_email: str = ''
    notice_type: Optional[int] = None
    anomalies: List[Dict[str, str]] = field(default_factory=list)


def parse_csv(file_path: str) -> List[LoanRecord]:
    """Parse CSV file into structured loan records"""
    records = []

    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            # Skip empty rows
            if not any(row.values()):
                continue

            # Parse total_past_due as float, default to 0 if invalid
            try:
                total_past_due = float(row.get('Total Past Due', '0').replace(',', ''))
            except (ValueError, AttributeError):
                total_past_due = 0.0

            # Parse current_principal as float, default to 0 if invalid
            try:
                current_principal = float(row.get('Current Principal', '0').replace(',', ''))
            except (ValueError, AttributeError):
                current_principal = 0.0

            originating_fund = row.get('Originating Fund', '').strip()

            record = LoanRecord(
                originating_fund=originating_fund,
                loan_id=row.get('Participation Loan ID', '').strip(),
                borrower_name=row.get('Borrower Name', '').strip(),
                contact_name='Borrower',  # Hardcoded per client requirement
                agreement_date=row.get('Agreement Date', '').strip(),
                street_address=row.get('Street Address', '').strip(),
                city=row.get('City', '').strip(),
                state=row.get('State', '').strip(),
                zip_code=row.get('Zip', '').strip(),
                delinquency_status=row.get('Delinquency Status', '').strip(),
                total_past_due=total_past_due,
                current_principal=current_principal,
                payment_due_date=row.get('Last Payment Due Date', '').strip(),
                contact_email=row.get('Contact Email', '').strip()
            )

            records.append(record)

    return records


def classify_notice_type(delinquency_status: str) -> Optional[int]:
    """Classify notice type based on delinquency status"""
    status_lower = delinquency_status.lower()

    if '30' in status_lower:
        return 1  # Breach
    elif '60' in status_lower:
        return 2  # Default
    elif '90' in status_lower or '120' in status_lower:
        return 3  # Final
    else:
        return None  # Manual classification needed


def detect_anomalies(records: List[LoanRecord], valid_funds: Optional[List[str]] = None) -> None:
    """Detect anomalies in loan records and flag them.

    Args:
        records: List of LoanRecord objects to check
        valid_funds: List of valid fund names for FUND_EXCLUSION check.
                     If None, uses hardcoded defaults.
    """
    # Build lowercase set of valid funds for membership check
    if valid_funds is None:
        valid_funds = ["Advanced California", "Advanced New Mexico"]
    valid_funds_lower = {f.lower() for f in valid_funds}

    # Calculate median for outlier detection
    past_due_amounts = [r.total_past_due for r in records if r.total_past_due > 0]
    past_due_amounts.sort()
    median = past_due_amounts[len(past_due_amounts) // 2] if past_due_amounts else 0

    # Track loan IDs for duplicate detection
    loan_id_counts = defaultdict(int)
    for record in records:
        if record.loan_id:
            loan_id_counts[record.loan_id] += 1

    # Detect anomalies for each record
    for record in records:
        # MISSING_REQUIRED check
        required_fields = {
            'Borrower Name': record.borrower_name,
            'Street Address': record.street_address,
            'City': record.city,
            'State': record.state,
            'Zip': record.zip_code,
            'Loan ID': record.loan_id,
            'Originating Fund': record.originating_fund
        }

        missing_fields = [name for name, value in required_fields.items() if not value]
        if missing_fields:
            record.anomalies.append({
                'code': 'MISSING_REQUIRED',
                'explanation': f"Missing required fields: {', '.join(missing_fields)}"
            })

        # MISSING_EMAIL check
        if not record.contact_email:
            record.anomalies.append({
                'code': 'MISSING_EMAIL',
                'explanation': 'Contact Email is blank or not yet in CSV export'
            })

        # FUND_EXCLUSION check (now uses Originating Fund)
        if record.originating_fund.lower() not in valid_funds_lower:
            record.anomalies.append({
                'code': 'FUND_EXCLUSION',
                'explanation': f'Originating Fund "{record.originating_fund}" is not in the valid funds list'
            })

        # DUPLICATE check
        if record.loan_id and loan_id_counts[record.loan_id] > 1:
            record.anomalies.append({
                'code': 'DUPLICATE',
                'explanation': f'Loan ID "{record.loan_id}" appears {loan_id_counts[record.loan_id]} times in batch'
            })

        # OUTLIER_AMOUNT check
        if median > 0 and record.total_past_due > 0:
            lower_threshold = median * 0.1
            upper_threshold = median * 10

            if record.total_past_due < lower_threshold:
                record.anomalies.append({
                    'code': 'OUTLIER_AMOUNT',
                    'explanation': f'Total Past Due ${record.total_past_due:,.2f} is unusually low (< ${lower_threshold:,.2f})'
                })
            elif record.total_past_due > upper_threshold:
                record.anomalies.append({
                    'code': 'OUTLIER_AMOUNT',
                    'explanation': f'Total Past Due ${record.total_past_due:,.2f} is unusually high (> ${upper_threshold:,.2f})'
                })


def export_review_queue(records: List[LoanRecord], output_file: str) -> None:
    """Export records to Review Queue CSV file"""

    # Sort by Notice Type descending (3, 2, 1)
    sorted_records = sorted(records, key=lambda r: r.notice_type or 0, reverse=True)

    timestamp = datetime.now().isoformat()

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'Loan ID',
            'Borrower Name',
            'Fund',
            'DPD Bucket',
            'Notice Type',
            'Amount Due',
            'Contact Email',
            'AI Flags',
            'Flag Details',
            'Status',
            'Reviewer',
            'Review Notes',
            'Timestamp'
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for record in sorted_records:
            # Get unique anomaly codes
            anomaly_codes = list(dict.fromkeys([a['code'] for a in record.anomalies]))
            ai_flags = ', '.join(anomaly_codes) if anomaly_codes else ''

            # Get anomaly explanations
            flag_details = ' | '.join([a['explanation'] for a in record.anomalies])

            writer.writerow({
                'Loan ID': record.loan_id,
                'Borrower Name': record.borrower_name,
                'Fund': record.originating_fund,
                'DPD Bucket': record.delinquency_status,
                'Notice Type': record.notice_type or '',
                'Amount Due': f"{record.total_past_due:.2f}",
                'Contact Email': record.contact_email,
                'AI Flags': ai_flags,
                'Flag Details': flag_details,
                'Status': 'PENDING',
                'Reviewer': '',
                'Review Notes': '',
                'Timestamp': timestamp
            })

    print(f"\n✓ Review Queue exported to: {output_file}")


def print_summary(records: List[LoanRecord]) -> None:
    """Print processing summary"""

    # Count records by notice type
    notice_type_counts = defaultdict(int)
    manual_classification = 0

    for record in records:
        if record.notice_type:
            notice_type_counts[record.notice_type] += 1
        else:
            manual_classification += 1

    # Count records with anomalies
    records_with_anomalies = sum(1 for r in records if r.anomalies)

    # Print summary
    print("=" * 70)
    print("TROUBLED LOAN NOTICE AGENT - PHASE 1 SUMMARY")
    print("=" * 70)
    print(f"\nTotal records processed: {len(records)}")
    print(f"\nNotice Type Distribution:")
    print(f"  Type 1 (Breach - 30 days):  {notice_type_counts[1]}")
    print(f"  Type 2 (Default - 60 days): {notice_type_counts[2]}")
    print(f"  Type 3 (Final - 90/120+):   {notice_type_counts[3]}")
    print(f"  Manual classification:      {manual_classification}")
    print(f"\nRecords with anomalies: {records_with_anomalies} ({records_with_anomalies / len(records) * 100:.1f}%)")

    # Print anomalies by record
    print(f"\n{'=' * 70}")
    print("ANOMALY REPORT")
    print("=" * 70)

    for record in records:
        if record.anomalies:
            # Get unique anomaly codes
            anomaly_codes = list(dict.fromkeys([a['code'] for a in record.anomalies]))

            print(f"\nLoan ID: {record.loan_id} | Borrower: {record.borrower_name}")
            print(f"Flags: {', '.join(anomaly_codes)}")

            for anomaly in record.anomalies:
                print(f"  • [{anomaly['code']}] {anomaly['explanation']}")


def main():
    """Main execution"""
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import DEFAULT_CSV, REVIEW_QUEUE_CSV

    csv_file = str(DEFAULT_CSV)
    output_file = str(REVIEW_QUEUE_CSV)

    if not Path(csv_file).exists():
        print(f"Error: CSV file '{csv_file}' not found.")
        sys.exit(1)

    print(f"Reading CSV file: {csv_file}")

    # Parse CSV
    records = parse_csv(csv_file)
    print(f"Parsed {len(records)} records")

    # Classify notice types
    for record in records:
        record.notice_type = classify_notice_type(record.delinquency_status)

    # Detect anomalies
    detect_anomalies(records)

    # Print summary
    print_summary(records)

    # Export to Review Queue CSV
    export_review_queue(records, output_file)


if __name__ == '__main__':
    main()
