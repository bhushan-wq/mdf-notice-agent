#!/usr/bin/env python3
"""
Create Documents and Gmail Drafts for Approved Notices
This is STEP 2 of the two-step approval workflow.

Reads approved records from Google Sheets Review Queue and:
  1. Generates Word documents from templates
  2. Converts to PDF
  3. Creates Gmail drafts with PDF attachments
  4. Updates Review Queue and Audit Log

Usage:
    python3 create_approved_drafts.py              # Process approved records
    python3 create_approved_drafts.py --dry-run    # Preview without creating
"""

import sys
import os
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import List, Dict

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.google_sheets import (
    get_sheets_service,
    SPREADSHEET_ID,
    REVIEW_QUEUE_SHEET,
    AUDIT_LOG_SHEET,
    get_prior_notices_from_sheet,
    format_prior_notice_dates
)
from integrations.gmail import send_notice_email
from notices.generator import generate_notice, load_loan_details
from notices.pdf_conversion import convert_docx_to_pdf_macos
import config


def get_approved_records() -> List[Dict]:
    """
    Fetch records from Google Sheets Review Queue where Status = 'APPROVED'.

    Returns:
        List of dictionaries with record data and row index
    """
    service = get_sheets_service()

    # Get all data from Review Queue
    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{REVIEW_QUEUE_SHEET}'!A:O"
    ).execute()

    rows = result.get('values', [])

    if len(rows) <= 1:
        return []

    headers = rows[0]
    approved_records = []

    # Find column indices
    try:
        status_col_idx = headers.index('Status')
        draft_created_col_idx = headers.index('Draft Created')
    except ValueError as e:
        print(f"  ✗ Error: Required column not found: {e}")
        return []

    # Iterate through data rows (skip header)
    for row_idx, row in enumerate(rows[1:], start=2):  # Start at row 2 (1-indexed, accounting for header)
        # Pad row to match headers length
        while len(row) < len(headers):
            row.append('')

        record = dict(zip(headers, row))

        # Check if status is APPROVED and draft not yet created
        status = record.get('Status', '').strip().upper()
        draft_created = record.get('Draft Created', '').strip().upper()

        if status == 'APPROVED' and draft_created != 'TRUE':
            record['_row_index'] = row_idx  # Store row index for updates
            approved_records.append(record)

    return approved_records


def update_review_queue_row(row_index: int, draft_created: bool = True, pdf_path: str = ""):
    """
    Update the Draft Created and PDF Path columns for a specific row.

    Args:
        row_index: The 1-indexed row number in the sheet
        draft_created: Whether draft was created (default True)
        pdf_path: Path to the PDF file
    """
    service = get_sheets_service()

    draft_created_value = 'TRUE' if draft_created else 'FALSE'

    try:
        # Update columns M (Draft Created) and N (PDF Path)
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{REVIEW_QUEUE_SHEET}'!M{row_index}:N{row_index}",
            valueInputOption='USER_ENTERED',
            body={'values': [[draft_created_value, pdf_path]]}
        ).execute()
    except Exception as e:
        print(f"  ⚠ Warning: Could not update row {row_index}: {e}")


def append_to_audit_log(audit_record: Dict):
    """
    Append a single record to the Audit Log.

    Args:
        audit_record: Dictionary with audit data
    """
    service = get_sheets_service()

    pst = ZoneInfo("America/Los_Angeles")
    row = [
        audit_record.get('timestamp_pst', datetime.now(pst).strftime("%Y-%m-%d %H:%M:%S")),
        audit_record.get('batch_id', ''),
        audit_record.get('loan_id', ''),
        audit_record.get('borrower_name', ''),
        audit_record.get('originating_fund', ''),
        audit_record.get('contact_email', ''),
        audit_record.get('notice_type', ''),
        audit_record.get('ai_flags', ''),
        audit_record.get('resolution', 'DRAFT_CREATED'),
        audit_record.get('notice_date', ''),
        audit_record.get('reviewer', ''),
        audit_record.get('review_notes', ''),
        audit_record.get('draft_created', 'TRUE'),
        audit_record.get('pdf_path', ''),
        audit_record.get('email_draft_id', '')
    ]

    try:
        service.spreadsheets().values().append(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{AUDIT_LOG_SHEET}'!A:O",
            valueInputOption='USER_ENTERED',
            insertDataOption='INSERT_ROWS',
            body={'values': [row]}
        ).execute()
    except Exception as e:
        print(f"  ⚠ Warning: Could not append to audit log: {e}")


def generate_document_for_record(record: Dict, source_csv: str, output_dir: str = None) -> str:
    """
    Generate a Word document for the approved record.

    Args:
        record: Dictionary with loan data from Review Queue
        source_csv: Path to source CSV file for full loan details
        output_dir: Output directory for generated documents

    Returns:
        Path to generated .docx file, or empty string if failed
    """
    if output_dir is None:
        output_dir = str(config.GENERATED_NOTICES_DIR)
    os.makedirs(output_dir, exist_ok=True)

    loan_id = record.get('Loan ID', 'UNKNOWN')
    borrower_name = record.get('Borrower Name', 'UNKNOWN')
    notice_type = int(record.get('Notice Type', '1'))

    # Load full loan details from source CSV
    loan_details = load_loan_details(loan_id, source_csv)

    if not loan_details:
        print(f"  ✗ Could not find loan {loan_id} in source CSV")
        return ""

    # Define template files
    template_file = config.TEMPLATE_FILES.get(notice_type)
    if not template_file or not template_file.exists():
        print(f"  ✗ Template file not found: {template_file}")
        return ""

    # Build output filename
    today = datetime.now().strftime('%Y-%m-%d')
    output_filename = f"{borrower_name} - Loan {loan_id} - Notice {notice_type} - {today}.docx"
    output_path = os.path.join(output_dir, output_filename)

    # Build record dict for generate_notice (matches run_notice_agent_sheets.py format)
    record_dict = {
        'loan_id': loan_id,
        'borrower_name': borrower_name,
        'notice_type': str(notice_type),
        'fund': record.get('Fund', ''),
        'delinquency_status': record.get('Delinquency Status', ''),
        'total_past_due': record.get('Total Past Due', '').replace('$', '').replace(',', ''),
        'ai_flags': record.get('AI Flags', '')
    }

    # Pass notice date from Review Queue (user-supplied)
    notice_date = record.get('Notice Date', '')

    try:
        replacements, notice_ai_flags = generate_notice(
            record_dict, loan_details, str(template_file), output_path, notice_type,
            notice_date=notice_date
        )
        return output_path
    except Exception as e:
        print(f"  ✗ Error generating document: {e}")
        import traceback
        traceback.print_exc()
        return ""


def convert_to_pdf(docx_path: str, pdf_dir: str = None) -> str:
    """
    Convert a Word document to PDF.

    Args:
        docx_path: Path to the .docx file
        pdf_dir: Output directory for PDF files

    Returns:
        Path to generated .pdf file, or empty string if failed
    """
    if pdf_dir is None:
        pdf_dir = str(config.GENERATED_PDF_DIR)
    os.makedirs(pdf_dir, exist_ok=True)

    # Generate PDF path
    docx_filename = os.path.basename(docx_path)
    pdf_filename = docx_filename.replace('.docx', '.pdf')
    pdf_path = os.path.join(pdf_dir, pdf_filename)

    try:
        success = convert_docx_to_pdf_macos(docx_path, pdf_path)
        if success and os.path.exists(pdf_path):
            return pdf_path
        else:
            return ""
    except Exception as e:
        print(f"  ✗ Error converting to PDF: {e}")
        return ""


def process_approved_records(source_csv: str = None, dry_run: bool = False):
    """
    Main function to process approved records.

    Args:
        source_csv: Path to source CSV file for loading full loan details
        dry_run: If True, show what would be created without actually creating
    """
    if source_csv is None:
        source_csv = str(config.DEFAULT_CSV)

    print("=" * 70)
    print("CREATE DOCUMENTS AND GMAIL DRAFTS FOR APPROVED NOTICES")
    print("=" * 70)
    print()

    if dry_run:
        print("🔍 DRY RUN MODE - No files or drafts will be created")
        print()

    # Verify source CSV exists
    if not os.path.exists(source_csv):
        print(f"  ✗ Source CSV not found: {source_csv}")
        print()
        print("Please specify the source CSV file:")
        print("  python3 create_approved_drafts.py --csv \"filename.csv\"")
        print()
        return

    print(f"Source CSV: {source_csv}")
    print()

    # Step 1: Get approved records
    print("Fetching approved records from Google Sheets...")
    approved_records = get_approved_records()

    if not approved_records:
        print("  ℹ No approved records found (Status = 'APPROVED' and Draft Created != 'TRUE')")
        print()
        print("To approve records:")
        print("  1. Open the Google Sheets Review Queue")
        print("  2. Set Status column to 'APPROVED' for records you want to process")
        print("  3. Run this script again")
        print()
        print(f"Spreadsheet URL:")
        print(f"  https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit")
        print()
        return

    print(f"  ✓ Found {len(approved_records)} approved record(s)")
    print()

    # Step 2: Process each approved record
    print("-" * 70)
    print("Processing Approved Records")
    print("-" * 70)
    print()

    successful = 0
    failed = 0

    for record in approved_records:
        loan_id = record.get('Loan ID', 'UNKNOWN')
        borrower_name = record.get('Borrower Name', 'UNKNOWN')
        notice_type = record.get('Notice Type', '1')
        row_index = record.get('_row_index', 0)

        print(f"[{loan_id}] {borrower_name} (Notice Type {notice_type})")

        if dry_run:
            print(f"  🔍 Would generate Word document")
            print(f"  🔍 Would convert to PDF")
            print(f"  🔍 Would create Gmail draft")
            print(f"  🔍 Would update Review Queue (row {row_index})")
            print(f"  🔍 Would log to Audit Log")
            successful += 1
        else:
            # Generate Word document
            print(f"  📝 Generating Word document...")
            docx_path = generate_document_for_record(record, source_csv)

            if not docx_path:
                print(f"  ✗ Failed to generate document")
                failed += 1
                continue

            print(f"  ✓ Document created: {os.path.basename(docx_path)}")

            # Convert to PDF
            print(f"  📄 Converting to PDF...")
            pdf_path = convert_to_pdf(docx_path)

            if not pdf_path:
                print(f"  ✗ Failed to convert to PDF (will use .docx for draft)")
                pdf_path = docx_path  # Fallback to DOCX

            if pdf_path.endswith('.pdf'):
                print(f"  ✓ PDF created: {os.path.basename(pdf_path)}")

            # Send notice email
            print(f"  ✉️  Sending notice email...")
            draft_record = {
                'loan_id': loan_id,
                'borrower_name': borrower_name,
                'contact_name': record.get('Contact Name', ''),
                'notice_type': notice_type,
                'total_past_due': record.get('Total Past Due', ''),
                'delinquency_status': record.get('Delinquency Status', ''),
                'contact_email': record.get('Contact Email', '')
            }

            try:
                result = send_notice_email(draft_record, pdf_path)

                if result:
                    draft_id = result.get('message_id', '')
                    print(f"  ✓ Email sent (ID: {draft_id})")

                    # Update Review Queue
                    update_review_queue_row(row_index, draft_created=True, pdf_path=pdf_path)
                    print(f"  ✓ Updated Review Queue")

                    # Append to Audit Log
                    audit_record = {
                        'batch_id': record.get('Batch ID', ''),
                        'loan_id': loan_id,
                        'borrower_name': borrower_name,
                        'originating_fund': record.get('Originating Fund', ''),
                        'contact_email': record.get('Contact Email', ''),
                        'notice_type': notice_type,
                        'ai_flags': record.get('AI Flags', ''),
                        'resolution': 'DRAFT_CREATED',
                        'notice_date': record.get('Notice Date', ''),
                        'reviewer': record.get('Reviewer', ''),
                        'review_notes': record.get('Review Notes', ''),
                        'draft_created': 'TRUE',
                        'pdf_path': pdf_path,
                        'email_draft_id': draft_id
                    }
                    append_to_audit_log(audit_record)
                    print(f"  ✓ Logged to Audit Log")

                    successful += 1
                else:
                    print(f"  ✗ Failed to create draft")
                    failed += 1

            except Exception as e:
                print(f"  ✗ Error creating draft: {e}")
                failed += 1

        print()

    # Summary
    print("=" * 70)
    if dry_run:
        print("DRY RUN SUMMARY")
    else:
        print("SUMMARY")
    print("=" * 70)
    print(f"  Approved records:    {len(approved_records)}")
    print(f"  Successfully processed: {successful}")
    print(f"  Failed:              {failed}")
    print()

    if not dry_run and successful > 0:
        print("✓ Documents and drafts created successfully")
        print()
        print("Output locations:")
        print(f"  - Word documents: {config.GENERATED_NOTICES_DIR}/")
        print(f"  - PDF files: {config.GENERATED_PDF_DIR}/")
        print(f"  - Gmail drafts: Gmail Drafts folder")
        print()
        print("Next steps:")
        print("  1. Open Gmail and go to Drafts")
        print("  2. Review each draft")
        print("  3. Make any necessary edits")
        print("  4. Send when ready")
        print()

    if dry_run:
        print("To process for real, run without --dry-run flag:")
        print("  python3 create_approved_drafts.py")
        print()


def main():
    """Main execution"""

    # Check for flags
    dry_run = '--dry-run' in sys.argv

    # Check for source CSV argument
    source_csv = str(config.DEFAULT_CSV)  # Default
    for i, arg in enumerate(sys.argv):
        if arg == '--csv' and i + 1 < len(sys.argv):
            source_csv = sys.argv[i + 1]
            break

    try:
        process_approved_records(source_csv=source_csv, dry_run=dry_run)
    except KeyboardInterrupt:
        print("\n\n❌ Cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
