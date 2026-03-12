"""
MDF Troubled Loan Notice Agent - Pipeline with Google Sheets Integration
Master script that orchestrates the full workflow with cloud integration.

Usage:
    python3 run_notice_agent_sheets.py "CSV_FILENAME"
    
Example:
    python3 run_notice_agent_sheets.py "MDF Troubled Loan Schedule_1.csv"
"""

import sys
import os
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our modules
from notices.parser import parse_csv, detect_anomalies, classify_notice_type
from notices.generator import generate_notice
from integrations.google_sheets import (
    clear_and_write_review_queue,
    append_to_audit_log,
    get_prior_notices_from_sheet,
    format_prior_notice_dates,
    get_valid_funds_from_sheet,
    test_connection
)
import config


def run_pipeline_with_sheets(csv_filename):
    """
    Run the full pipeline with Google Sheets integration.
    """
    print("=" * 60)
    print("MDF TROUBLED LOAN NOTICE AGENT")
    print("Pipeline with Google Sheets Integration")
    print("=" * 60)
    print()
    
    # Generate batch ID
    batch_id = f"BATCH-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    print(f"Batch ID: {batch_id}")
    print(f"Input file: {csv_filename}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 0: Test Google Sheets connection
    print("-" * 40)
    print("STEP 0: Testing Google Sheets Connection")
    print("-" * 40)
    if not test_connection():
        print("\n✗ Cannot connect to Google Sheets. Aborting.")
        print("  Please check:")
        print("  1. service-account-key.json is in the project folder")
        print("  2. The spreadsheet is shared with the service account")
        return False
    print()
    
    # Step 1: Parse CSV and detect anomalies
    print("-" * 40)
    print("STEP 1: Parsing CSV & Detecting Anomalies")
    print("-" * 40)
    
    if not os.path.exists(csv_filename):
        print(f"✗ File not found: {csv_filename}")
        return False
    
    records = parse_csv(csv_filename)
    print(f"  Parsed {len(records)} records from CSV")

    # Classify notice types
    for record in records:
        record.notice_type = classify_notice_type(record.delinquency_status)

    # Fetch valid funds from Google Sheets Fund Configuration tab
    valid_funds = get_valid_funds_from_sheet()
    if valid_funds is None:
        print("  ⚠ Could not read Fund Configuration from Sheets, using defaults")

    # Detect anomalies (modifies records in place)
    detect_anomalies(records, valid_funds=valid_funds)

    # Add batch metadata
    for record in records:
        record.batch_id = batch_id
        record.status = "PENDING"
    
    # Sort by notice type (Type 3 first, then Type 2, then Type 1)
    type_order = {"3": 0, "2": 1, "1": 2}
    records.sort(key=lambda x: type_order.get(str(x.notice_type), 3))

    # Count by type
    type_counts = {"1": 0, "2": 0, "3": 0}
    for r in records:
        nt = str(r.notice_type)
        if nt in type_counts:
            type_counts[nt] += 1
    
    print(f"  Notice Type 1 (Breach): {type_counts['1']}")
    print(f"  Notice Type 2 (Default): {type_counts['2']}")
    print(f"  Notice Type 3 (Final): {type_counts['3']}")
    print()
    
    # Step 2: Write Review Queue to Google Sheets
    print("-" * 40)
    print("STEP 2: Writing Review Queue to Google Sheets")
    print("-" * 40)

    # Convert LoanRecord dataclass objects to dictionaries for Google Sheets
    records_as_dicts = []
    for record in records:
        # Convert anomalies list to semicolon-separated string
        ai_flags = "; ".join([a["code"] for a in record.anomalies]) if record.anomalies else ""

        record_dict = {
            "loan_id": record.loan_id,
            "borrower_name": record.borrower_name,
            "originating_fund": record.originating_fund,
            "contact_email": record.contact_email,
            "delinquency_status": record.delinquency_status,
            "total_past_due": f"${record.total_past_due:,.2f}",
            "notice_type": str(record.notice_type),
            "ai_flags": ai_flags,
            "status": record.status,
            "notice_date": "",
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
    
    # Step 3: Generate Notice Documents
    print("-" * 40)
    print("STEP 3: Generating Notice Documents")
    print("-" * 40)
    
    output_dir = str(config.GENERATED_NOTICES_DIR)
    os.makedirs(output_dir, exist_ok=True)
    
    generated_count = 0
    failed_count = 0
    audit_records = []
    
    # Template files
    template_files = {k: str(v) for k, v in config.TEMPLATE_FILES.items()}

    for record in records:
        loan_id = record.loan_id
        borrower = record.borrower_name
        notice_type = record.notice_type

        # Convert LoanRecord to dictionary for generate_notice
        record_dict = {
            "Loan ID": loan_id,
            "Borrower Name": borrower,
            "Fund": record.originating_fund,
            "Delinquency Status": record.delinquency_status,
            "Total Past Due": f"${record.total_past_due:,.2f}",
            "Notice Type": str(notice_type),
            "Status": record.status
        }

        # Loan details dictionary
        loan_details = {
            "Contact Name": record.contact_name,
            "Street Address": record.street_address,
            "City": record.city,
            "State": record.state,
            "Zip": record.zip_code,
            "Agreement Date": record.agreement_date,
            "Last Payment Due Date": record.payment_due_date,
            "Amount Due": f"{record.total_past_due:,.2f}",
            "Current Principal": str(record.current_principal),
            "Originating Fund": record.originating_fund,
            "Contact Email": record.contact_email
        }

        # AI flags
        ai_flags_str = "; ".join([a["code"] for a in record.anomalies]) if record.anomalies else ""

        # For Notice Type 3, look up prior notices from Google Sheets
        if notice_type == 3:
            prior_info = get_prior_notices_from_sheet(loan_id)
            loan_details["prior_notice_dates"] = format_prior_notice_dates(
                prior_info["prior_notice_dates"]
            )
            loan_details["notice_2_date"] = prior_info["most_recent_notice_2_date"] or "**SEE AUDIT LOG**"

            # Add flags if no prior notices found
            if not prior_info["has_prior_notices"]:
                if ai_flags_str:
                    ai_flags_str = f"{ai_flags_str}; NO_PRIOR_NOTICES"
                else:
                    ai_flags_str = "NO_PRIOR_NOTICES"
            elif not prior_info["most_recent_notice_2_date"]:
                if ai_flags_str:
                    ai_flags_str = f"{ai_flags_str}; NO_PRIOR_NOTICE_2"
                else:
                    ai_flags_str = "NO_PRIOR_NOTICE_2"

        # Generate output filename
        output_filename = f"{borrower} - Loan {loan_id} - Notice {notice_type} - {datetime.now().strftime('%Y-%m-%d')}.docx"
        output_path = os.path.join(output_dir, output_filename)

        try:
            replacements, notice_ai_flags = generate_notice(
                record_dict, loan_details, template_files[notice_type], output_path, notice_type
            )
            generated_count += 1

            # Merge notice AI flags with existing flags
            if notice_ai_flags:
                if ai_flags_str:
                    ai_flags_str = f"{ai_flags_str}; {'; '.join(notice_ai_flags)}"
                else:
                    ai_flags_str = "; ".join(notice_ai_flags)

            # Create audit record
            audit_records.append({
                "batch_id": batch_id,
                "loan_id": loan_id,
                "borrower_name": borrower,
                "originating_fund": record.originating_fund,
                "contact_email": record.contact_email,
                "notice_type": str(notice_type),
                "ai_flags": ai_flags_str,
                "resolution": "GENERATED",
                "notice_date": "",
                "reviewer": "",
                "review_notes": "",
                "draft_created": "TRUE",
                "pdf_path": output_path,
                "email_draft_id": ""
            })

        except Exception as e:
            print(f"  ✗ Failed to generate notice for Loan {loan_id}: {e}")
            failed_count += 1

            # Still create audit record for failed generation
            audit_records.append({
                "batch_id": batch_id,
                "loan_id": loan_id,
                "borrower_name": borrower,
                "originating_fund": record.originating_fund,
                "contact_email": record.contact_email,
                "notice_type": str(notice_type),
                "ai_flags": ai_flags_str,
                "resolution": "GENERATION_FAILED",
                "notice_date": "",
                "reviewer": "",
                "review_notes": str(e),
                "draft_created": "FALSE",
                "pdf_path": "",
                "email_draft_id": ""
            })
    
    print(f"  ✓ Generated: {generated_count}")
    if failed_count > 0:
        print(f"  ✗ Failed: {failed_count}")
    print()
    
    # Step 4: Append to Audit Log in Google Sheets
    print("-" * 40)
    print("STEP 4: Updating Audit Log in Google Sheets")
    print("-" * 40)
    
    try:
        append_to_audit_log(audit_records)
    except Exception as e:
        print(f"  ✗ Failed to update audit log: {e}")
        # Don't return False here - notices were still generated
    print()
    
    # Summary
    print("=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print(f"  Batch ID: {batch_id}")
    print(f"  Records processed: {len(records)}")
    print(f"  Notices generated: {generated_count}")
    print(f"  Failures: {failed_count}")
    print()
    print("  Output locations:")
    print(f"    - Review Queue: Google Sheets (Review Queue tab)")
    print(f"    - Audit Log: Google Sheets (Audit Log tab)")
    print(f"    - Notice files: {output_dir}/")
    print()
    print("  Spreadsheet URL:")
    print(f"    https://docs.google.com/spreadsheets/d/1grpZ93PwzyNrCG54080qv27JUrHgVFrYiLrHwTHqLNo/edit")
    print()
    
    return True


def list_csv_files():
    """List available CSV files in data directory."""
    data_dir = str(config.DATA_DIR)
    if not os.path.exists(data_dir):
        return []
    csv_files = [os.path.join(data_dir, f) for f in os.listdir(data_dir)
                 if f.endswith(".csv") and "Review_Queue" not in f and "Audit_Log" not in f]
    return csv_files


def main():
    # Check for command line argument
    if len(sys.argv) < 2:
        print("Usage: python3 run_notice_agent_sheets.py \"CSV_FILENAME\"")
        print()
        print("Available CSV files:")
        for f in list_csv_files():
            print(f"  - {f}")
        sys.exit(1)
    
    csv_filename = sys.argv[1]
    
    # Run the pipeline
    success = run_pipeline_with_sheets(csv_filename)
    
    if success:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
