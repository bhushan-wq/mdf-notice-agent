#!/usr/bin/env python3
"""
Phase 2: Notice Document Generation for Troubled Loan Notice Agent
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from docx import Document


def _format_notice_date(date_str: str) -> str:
    """Format notice date as MM/DD/YYYY. Accepts various input formats."""
    if not date_str:
        return ""
    date_str = date_str.strip()
    # Try common formats
    for fmt in ('%m/%d/%Y', '%Y-%m-%d', '%m/%d/%y', '%B %d, %Y', '%b %d, %Y'):
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime('%m/%d/%Y')
        except ValueError:
            continue
    # If no format matched, return as-is
    return date_str


def format_date_full(date_str: str) -> str:
    """Format date as 'Month DD, YYYY' (e.g., 'January 18, 2026')"""
    if not date_str:
        return ""

    try:
        # Parse the date string (handles various formats)
        dt = datetime.strptime(date_str.split()[0], '%Y-%m-%d')
        return dt.strftime('%B %d, %Y')
    except (ValueError, IndexError):
        return date_str


def format_currency(amount: str, include_dollar_sign: bool = True) -> str:
    """Format amount as currency '$XX,XXX.XX' or 'XX,XXX.XX'"""
    try:
        value = float(amount)
        if include_dollar_sign:
            return f"${value:,.2f}"
        else:
            return f"{value:,.2f}"
    except (ValueError, TypeError):
        return "$0.00" if include_dollar_sign else "0.00"


def format_address(street: str, city: str, state: str, zip_code: str) -> str:
    """Format address as multi-line string"""
    lines = []
    if street:
        lines.append(street)
    if city and state and zip_code:
        lines.append(f"{city}, {state} {zip_code}")
    elif city or state or zip_code:
        lines.append(f"{city} {state} {zip_code}".strip())

    return '\n'.join(lines)


def load_review_queue(csv_file: str) -> List[Dict]:
    """Load records from Review Queue CSV"""
    records = []
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records


def load_loan_details(loan_id: str, source_csv: str) -> Dict:
    """Load full loan details from original CSV for a specific loan ID"""
    with open(source_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('Participation Loan ID', '').strip() == loan_id:
                return row
    return {}


def lookup_prior_notices(loan_id: str, audit_log_file: str = None) -> Dict:
    """
    Lookup prior notices for a given loan ID from the audit log.

    Args:
        loan_id: The loan ID to search for
        audit_log_file: Path to the audit log CSV

    Returns:
        Dictionary containing:
        - 'prior_notice_dates': List of formatted dates (e.g., ['January 15, 2026', 'January 30, 2026'])
        - 'most_recent_notice_2_date': The date of the most recent Notice Type 2 (or None)
        - 'has_prior_notices': Boolean indicating if any prior notices exist
    """
    from pathlib import Path
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from config import AUDIT_LOG_CSV

    if audit_log_file is None:
        audit_log_file = str(AUDIT_LOG_CSV)

    result = {
        'prior_notice_dates': [],
        'most_recent_notice_2_date': None,
        'has_prior_notices': False
    }

    # Check if audit log exists
    if not Path(audit_log_file).exists():
        return result

    # Read audit log and find all notices for this loan
    with open(audit_log_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        notice_2_dates = []
        all_notice_dates = []

        for row in reader:
            if row.get('Loan ID', '').strip() == loan_id:
                # Parse timestamp to get date
                timestamp = row.get('Timestamp', '')
                if timestamp:
                    try:
                        # Parse ISO format timestamp
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        formatted_date = dt.strftime('%B %d, %Y')
                        all_notice_dates.append(formatted_date)

                        # Track Notice Type 2 dates separately
                        if row.get('Notice Type', '').strip() == '2':
                            notice_2_dates.append(dt)
                    except (ValueError, AttributeError):
                        continue

        # Find most recent Notice Type 2
        if notice_2_dates:
            most_recent_notice_2 = max(notice_2_dates)
            result['most_recent_notice_2_date'] = most_recent_notice_2.strftime('%B %d, %Y')

        # Remove duplicates and sort dates
        result['prior_notice_dates'] = sorted(list(set(all_notice_dates)))
        result['has_prior_notices'] = len(all_notice_dates) > 0

    return result


def replace_placeholders_in_paragraph(paragraph, replacements: Dict[str, str]) -> None:
    """Replace placeholders in a paragraph while preserving formatting"""
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Word documents often split text across runs, so we need to work with the full paragraph text
    full_text = paragraph.text

    # Check if any placeholder exists in the full paragraph
    needs_replacement = False
    for key in replacements.keys():
        if key in full_text:
            needs_replacement = True
            break

    if not needs_replacement:
        return

    # Perform all replacements on the full text
    new_text = full_text
    for key, value in replacements.items():
        if key in new_text:
            # For multi-line values (addresses), replace newlines with a special marker first
            if '\n' in value:
                value_temp = value.replace('\n', '|NEWLINE|')
                new_text = new_text.replace(key, value_temp)
            else:
                new_text = new_text.replace(key, value)

    # Preserve formatting from the first run and paragraph
    first_run = paragraph.runs[0] if paragraph.runs else None
    font_name = None
    font_size = None

    if first_run:
        if first_run.font.name:
            font_name = first_run.font.name
        if first_run.font.size:
            font_size = first_run.font.size

    # Ensure paragraph is left-aligned and has no indentation
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.left_indent = 0
    paragraph.paragraph_format.first_line_indent = 0

    # Clear all runs
    for run in paragraph.runs:
        run.text = ''

    # Split by the newline marker and add runs with preserved formatting
    if '|NEWLINE|' in new_text:
        parts = new_text.split('|NEWLINE|')
        if paragraph.runs:
            paragraph.runs[0].text = parts[0]
            if font_name:
                paragraph.runs[0].font.name = font_name
            if font_size:
                paragraph.runs[0].font.size = font_size
        else:
            new_run = paragraph.add_run(parts[0])
            if font_name:
                new_run.font.name = font_name
            if font_size:
                new_run.font.size = font_size

        for part in parts[1:]:
            # Add a line break, then the text
            br_run = paragraph.add_run()
            br_run.add_break()

            new_run = paragraph.add_run(part)
            if font_name:
                new_run.font.name = font_name
            if font_size:
                new_run.font.size = font_size
    else:
        # Simple case - just set the text with preserved formatting
        if paragraph.runs:
            paragraph.runs[0].text = new_text
            if font_name:
                paragraph.runs[0].font.name = font_name
            if font_size:
                paragraph.runs[0].font.size = font_size
        else:
            new_run = paragraph.add_run(new_text)
            if font_name:
                new_run.font.name = font_name
            if font_size:
                new_run.font.size = font_size


def replace_placeholders_in_table(table, replacements: Dict[str, str]) -> None:
    """Replace placeholders in table cells"""
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                replace_placeholders_in_paragraph(paragraph, replacements)


def generate_notice(record: Dict, loan_details: Dict, template_file: str, output_file: str, notice_type: int, notice_date: str = "") -> tuple[Dict[str, str], list[str]]:
    """
    Generate a notice document from template

    Returns:
        Tuple of (replacements dict, ai_flags list)
    """
    ai_flags = []  # Collect AI flags for this specific notice

    # Get all dates
    today = datetime.now().strftime('%B %d, %Y')
    agreement_date = format_date_full(loan_details.get('Agreement Date', ''))
    payment_due_date = format_date_full(loan_details.get('Last Payment Due Date', ''))

    # Build address
    address = format_address(
        loan_details.get('Street Address', ''),
        loan_details.get('City', ''),
        loan_details.get('State', ''),
        loan_details.get('Zip', '')
    )

    # Build replacement map — each placeholder is unique across all templates
    borrower_name = record.get('Borrower Name', '')
    loan_id = record.get('Loan ID', '')

    originating_fund = loan_details.get('Originating Fund', '').strip()

    contact_email = loan_details.get('Contact Email', '').strip()

    replacements = {
        '[Borrower Legal Name]': borrower_name,
        '[Full Address]': address,
        '[Contact Name]': 'Borrower',        # Per client: hardcoded to "Borrower" across all notices
        '[Contact Email]': contact_email,
        '[Loan Number]': loan_id,
        '[Originating Fund]': originating_fund,
        '[Notice Date]': _format_notice_date(notice_date) if notice_date else '[Notice Date]',
        '[Agreement Date]': agreement_date,
        '[Last Payment Due Date]': payment_due_date,
        '[Amount Due]': format_currency(record.get('Amount Due', '0'), include_dollar_sign=False),  # Template has $ already
    }

    # Notice 3 specific placeholders
    if notice_type == 3:
        # Map $[Current Principal] for Notice 3 (not Total Past Due / Amount Due)
        # Per client: Notice 3 uses full outstanding balance (Current Principal)
        # [PLACEHOLDER - pending client confirmation: does Current Principal already include Total Past Due?]
        current_principal = loan_details.get('Current Principal', '0')
        replacements['[Current Principal]'] = format_currency(current_principal, include_dollar_sign=False)
        # Remove Amount Due and Last Payment Due Date (not used in Notice 3 template)
        replacements.pop('[Amount Due]', None)
        replacements.pop('[Last Payment Due Date]', None)

        # Lookup prior notices from audit log
        prior_info = lookup_prior_notices(loan_id)

        if prior_info['has_prior_notices']:
            # Format prior notice dates as a readable list
            dates = prior_info['prior_notice_dates']
            if len(dates) == 1:
                date_list = dates[0]
            elif len(dates) == 2:
                date_list = f"{dates[0]} and {dates[1]}"
            else:
                # Multiple dates: "Date1, Date2, and Date3"
                date_list = ', '.join(dates[:-1]) + f", and {dates[-1]}"

            replacements['[Prior Notice Dates]'] = date_list

            # Replace Notice 2 date if available
            if prior_info['most_recent_notice_2_date']:
                replacements['[Notice 2 Date]'] = prior_info['most_recent_notice_2_date']
            else:
                # NOTICE_DATE_NOTDETECTED: cannot find Notice #2 date — flag for manual review, cannot generate
                replacements['[Notice 2 Date]'] = '**NOTICE #2 DATE NOT FOUND**'
                ai_flags.append('NOTICE_DATE_NOTDETECTED')
        else:
            # No prior notices found at all — flag for manual review, cannot generate
            replacements['[Prior Notice Dates]'] = '**PRIOR NOTICE DATES NOT FOUND**'
            replacements['[Notice 2 Date]'] = '**NOTICE #2 DATE NOT FOUND**'
            ai_flags.append('NOTICE_DATE_NOTDETECTED')

    # Load template
    doc = Document(template_file)

    # First, replace all non-date placeholders
    for paragraph in doc.paragraphs:
        replace_placeholders_in_paragraph(paragraph, replacements)

    for table in doc.tables:
        replace_placeholders_in_table(table, replacements)

    # Save document
    doc.save(output_file)

    # Dates are already in the replacements dict with unique names — no extra reporting needed

    return replacements, ai_flags


def main():
    """Main execution"""
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import (
        REVIEW_QUEUE_CSV, DEFAULT_CSV, GENERATED_NOTICES_DIR,
        TEMPLATE_FILES as CFG_TEMPLATES, ensure_output_dirs
    )
    ensure_output_dirs()

    # File paths
    review_queue_file = str(REVIEW_QUEUE_CSV)
    source_csv_file = str(DEFAULT_CSV)
    output_dir = str(GENERATED_NOTICES_DIR)

    # Template files mapping
    template_files = {k: str(v) for k, v in CFG_TEMPLATES.items()}

    # Verify files exist
    if not Path(review_queue_file).exists():
        print(f"Error: Review Queue file '{review_queue_file}' not found.")
        return

    if not Path(source_csv_file).exists():
        print(f"Error: Source CSV file '{source_csv_file}' not found.")
        return

    # Verify templates exist
    missing_templates = []
    for notice_type, template_file in template_files.items():
        if not Path(template_file).exists():
            missing_templates.append(f"Notice {notice_type}: {template_file}")

    if missing_templates:
        print("Error: Missing template files:")
        for template in missing_templates:
            print(f"  - {template}")
        return

    # Create output directory
    Path(output_dir).mkdir(exist_ok=True)

    # Load review queue
    print(f"Loading review queue from: {review_queue_file}")
    records = load_review_queue(review_queue_file)

    # Filter for PENDING status
    pending_records = [r for r in records if r.get('Status') == 'PENDING']

    print(f"Found {len(pending_records)} PENDING records")

    # Group by notice type
    records_by_type = {1: [], 2: [], 3: []}
    for record in pending_records:
        notice_type = record.get('Notice Type', '')
        if notice_type in ['1', '2', '3']:
            records_by_type[int(notice_type)].append(record)

    print(f"  Notice Type 1: {len(records_by_type[1])} records")
    print(f"  Notice Type 2: {len(records_by_type[2])} records")
    print(f"  Notice Type 3: {len(records_by_type[3])} records")

    if not any(records_by_type.values()):
        print("\nNo records to process.")
        return

    # Process all records
    print(f"\n{'='*70}")
    print("BATCH PROCESSING")
    print('='*70)

    success_count = 0
    failed_records = []
    today_str = datetime.now().strftime('%Y-%m-%d')

    for notice_type in [1, 2, 3]:
        records = records_by_type[notice_type]
        if not records:
            continue

        print(f"\nProcessing Notice Type {notice_type} ({len(records)} records)...")

        for i, record in enumerate(records, 1):
            loan_id = record['Loan ID']
            borrower_name = record['Borrower Name']

            print(f"  [{i}/{len(records)}] {loan_id} - {borrower_name}...", end=' ')

            try:
                # Load full loan details
                loan_details = load_loan_details(loan_id, source_csv_file)

                if not loan_details:
                    print("FAILED - loan details not found")
                    failed_records.append({
                        'loan_id': loan_id,
                        'borrower': borrower_name,
                        'reason': 'Loan details not found in source CSV'
                    })
                    continue

                # Generate output filename (include Loan ID to avoid duplicates)
                output_filename = f"{borrower_name} - Loan {loan_id} - Notice {notice_type} - {today_str}.docx"
                output_path = os.path.join(output_dir, output_filename)

                # Generate notice
                replacements, notice_ai_flags = generate_notice(record, loan_details, template_files[notice_type], output_path, notice_type)

                # NOTICE_DATE_NOTDETECTED: cannot generate notice — flag for manual review
                if 'NOTICE_DATE_NOTDETECTED' in notice_ai_flags:
                    # Remove the generated file since it has incomplete data
                    if os.path.exists(output_path):
                        os.remove(output_path)
                    print(f"SKIPPED - NOTICE_DATE_NOTDETECTED: Prior notice date(s) not found in audit log. Requires manual review.")
                    failed_records.append({
                        'loan_id': loan_id,
                        'borrower': borrower_name,
                        'reason': 'NOTICE_DATE_NOTDETECTED: Prior notice date(s) not found in audit log - cannot generate notice'
                    })
                    continue

                # Display any notice-specific AI flags
                if notice_ai_flags:
                    print(f"✓ (Flags: {', '.join(notice_ai_flags)})")
                else:
                    print("✓")
                success_count += 1

            except Exception as e:
                print(f"FAILED - {str(e)}")
                failed_records.append({
                    'loan_id': loan_id,
                    'borrower': borrower_name,
                    'reason': str(e)
                })

    # Print summary
    print(f"\n{'='*70}")
    print("BATCH PROCESSING COMPLETE")
    print('='*70)
    print(f"\nSuccessfully generated: {success_count} notices")

    if failed_records:
        print(f"Failed: {len(failed_records)} records")
        print("\nFailed Records:")
        for record in failed_records:
            print(f"  - Loan {record['loan_id']} ({record['borrower']})")
            print(f"    Reason: {record['reason']}")

    # Count files in output directory
    output_files = list(Path(output_dir).glob('*.docx'))
    print(f"\nTotal files in Generated_Notices folder: {len(output_files)}")


if __name__ == '__main__':
    main()
