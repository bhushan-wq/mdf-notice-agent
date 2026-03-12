"""
MDF Troubled Loan Notice Agent - Full Pipeline with PDF Conversion
Master script with Google Sheets + PDF + Gmail integration.

Usage:
    python3 run_notice_agent_full.py "CSV_FILENAME"
    python3 run_notice_agent_full.py "CSV_FILENAME" --skip-drafts
    python3 run_notice_agent_full.py "CSV_FILENAME" --keep-docx
    
Options:
    --skip-drafts    Skip Gmail draft creation
    --keep-docx      Keep .docx files after PDF conversion
    
Example:
    python3 run_notice_agent_full.py "MDF Troubled Loan Schedule_1.csv"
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
    test_connection as test_sheets_connection
)
from integrations.gmail import (
    send_notice_email,
    test_gmail_connection
)
from notices.pdf_conversion import convert_notices_to_pdf
import config


def run_full_pipeline(csv_filename, create_drafts=True, keep_docx=False):
    """
    Run the full pipeline with Google Sheets, PDF conversion, and Gmail integration.
    """
    print("=" * 60)
    print("MDF TROUBLED LOAN NOTICE AGENT")
    print("Full Pipeline: Sheets + PDF + Gmail Integration")
    print("=" * 60)
    print()
    
    # Generate batch ID
    batch_id = f"BATCH-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    print(f"Batch ID: {batch_id}")
    print(f"Input file: {csv_filename}")
    print(f"Create Gmail drafts: {'Yes' if create_drafts else 'No (skipped)'}")
    print(f"Keep .docx files: {'Yes' if keep_docx else 'No (delete after PDF)'}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 0: Test connections and capabilities
    print("-" * 40)
    print("STEP 0: Testing Connections & Capabilities")
    print("-" * 40)
    
    # Test Google Sheets
    print("\nGoogle Sheets:")
    if not test_sheets_connection():
        print("\n✗ Cannot connect to Google Sheets. Aborting.")
        return False
    
    # Check PDF conversion
    print("\nPDF Conversion:")
    conversion_method = get_conversion_method()
    if conversion_method:
        print(f"  ✓ Available via: {conversion_method}")
        do_pdf_conversion = True
    else:
        print("  ⚠ Not available - will attach .docx files instead")
        do_pdf_conversion = False
    
    # Test Gmail (only if creating drafts)
    if create_drafts:
        print("\nGmail:")
        if not test_gmail_connection():
            print("\n⚠ Gmail connection failed. Continuing without drafts.")
            create_drafts = False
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
    
    # Detect anomalies and classify notices
    for record in records:
        record["ai_flags"] = detect_anomalies(record, records)
        record["notice_type"] = classify_notice_type(record)
        record["batch_id"] = batch_id
        record["status"] = "PENDING"
    
    # Sort by notice type (Type 3 first, then Type 2, then Type 1)
    type_order = {"3": 0, "2": 1, "1": 2}
    records.sort(key=lambda x: type_order.get(x.get("notice_type", "1"), 3))
    
    # Count by type
    type_counts = {"1": 0, "2": 0, "3": 0}
    for r in records:
        nt = r.get("notice_type", "1")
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
    
    try:
        clear_and_write_review_queue(records)
    except Exception as e:
        print(f"  ✗ Failed to write to Google Sheets: {e}")
        return False
    print()
    
    # Step 3: Generate Notice Documents
    print("-" * 40)
    print("STEP 3: Generating Notice Documents (.docx)")
    print("-" * 40)
    
    output_dir = str(config.GENERATED_NOTICES_DIR)
    os.makedirs(output_dir, exist_ok=True)
    
    generated_count = 0
    failed_count = 0
    generated_notices = []  # Track for PDF conversion and Gmail drafts
    
    for record in records:
        loan_id = record.get("loan_id", "UNKNOWN")
        borrower = record.get("borrower_name", "UNKNOWN")
        notice_type = record.get("notice_type", "1")
        
        # For Notice Type 3, look up prior notices from Google Sheets
        if notice_type == "3":
            prior_info = get_prior_notices_from_sheet(loan_id)
            record["prior_notice_dates"] = format_prior_notice_dates(
                prior_info["prior_notice_dates"]
            )
            record["notice_2_date"] = prior_info["most_recent_notice_2_date"]
            
            # Add flags if no prior notices found
            if not prior_info["has_prior_notices"]:
                existing_flags = record.get("ai_flags", "")
                if existing_flags:
                    record["ai_flags"] = f"{existing_flags}; NO_PRIOR_NOTICES"
                else:
                    record["ai_flags"] = "NO_PRIOR_NOTICES"
            elif not prior_info["most_recent_notice_2_date"]:
                existing_flags = record.get("ai_flags", "")
                if existing_flags:
                    record["ai_flags"] = f"{existing_flags}; NO_PRIOR_NOTICE_2"
                else:
                    record["ai_flags"] = "NO_PRIOR_NOTICE_2"
        
        try:
            output_path = generate_notice(record, output_dir)
            generated_count += 1
            
            # Track for PDF conversion and Gmail drafts
            generated_notices.append({
                "record": record,
                "docx_path": output_path,
                "final_path": output_path  # Will be updated after PDF conversion
            })
            
        except Exception as e:
            print(f"  ✗ Failed to generate notice for Loan {loan_id}: {e}")
            failed_count += 1
    
    print(f"  ✓ Generated: {generated_count}")
    if failed_count > 0:
        print(f"  ✗ Failed: {failed_count}")
    print()
    
    # Step 4: Convert to PDF
    pdf_converted = 0
    pdf_failed = 0
    
    if do_pdf_conversion and generated_notices:
        print("-" * 40)
        print("STEP 4: Converting to PDF")
        print("-" * 40)
        
        for notice_info in generated_notices:
            docx_path = notice_info["docx_path"]
            loan_id = notice_info["record"].get("loan_id", "UNKNOWN")
            
            try:
                pdf_path = convert_to_pdf(docx_path, keep_docx=keep_docx)
                
                if pdf_path.endswith(".pdf"):
                    pdf_converted += 1
                    notice_info["final_path"] = pdf_path
                else:
                    pdf_failed += 1
                    # Keep docx path as final
                    
            except Exception as e:
                print(f"  ✗ Failed to convert Loan {loan_id}: {e}")
                pdf_failed += 1
        
        print(f"  ✓ Converted to PDF: {pdf_converted}")
        if pdf_failed > 0:
            print(f"  ⚠ Kept as .docx: {pdf_failed}")
        print()
    else:
        print("-" * 40)
        print("STEP 4: PDF Conversion (Skipped)")
        print("-" * 40)
        if not do_pdf_conversion:
            print("  No PDF converter available - using .docx files")
        print()
    
    # Step 5: Create Gmail Drafts
    drafts_created = 0
    drafts_failed = 0
    audit_records = []
    
    if create_drafts and generated_notices:
        print("-" * 40)
        print("STEP 5: Creating Gmail Drafts")
        print("-" * 40)
        
        for notice_info in generated_notices:
            record = notice_info["record"]
            attachment_path = notice_info["final_path"]
            loan_id = record.get("loan_id", "UNKNOWN")
            borrower = record.get("borrower_name", "UNKNOWN")
            notice_type = record.get("notice_type", "1")
            
            draft_id = ""
            draft_created = "FALSE"
            
            try:
                draft_result = send_notice_email(record, attachment_path)

                if draft_result:
                    drafts_created += 1
                    draft_id = draft_result["message_id"]
                    draft_created = "TRUE"
                else:
                    drafts_failed += 1
                    
            except Exception as e:
                print(f"  ✗ Failed to create draft for Loan {loan_id}: {e}")
                drafts_failed += 1
            
            # Create audit record
            audit_records.append({
                "batch_id": batch_id,
                "loan_id": loan_id,
                "borrower_name": borrower,
                "originating_fund": record.get("originating_fund", ""),
                "contact_email": record.get("contact_email", ""),
                "notice_type": notice_type,
                "ai_flags": record.get("ai_flags", ""),
                "resolution": "GENERATED",
                "notice_date": "",
                "reviewer": "",
                "review_notes": "",
                "draft_created": draft_created,
                "pdf_path": attachment_path,
                "email_draft_id": draft_id
            })
        
        print(f"  ✓ Drafts created: {drafts_created}")
        if drafts_failed > 0:
            print(f"  ✗ Drafts failed: {drafts_failed}")
        print()
        
    else:
        # Create audit records without Gmail drafts
        for notice_info in generated_notices:
            record = notice_info["record"]
            loan_id = record.get("loan_id", "UNKNOWN")
            borrower = record.get("borrower_name", "UNKNOWN")
            notice_type = record.get("notice_type", "1")
            
            audit_records.append({
                "batch_id": batch_id,
                "loan_id": loan_id,
                "borrower_name": borrower,
                "originating_fund": record.get("originating_fund", ""),
                "contact_email": record.get("contact_email", ""),
                "notice_type": notice_type,
                "ai_flags": record.get("ai_flags", ""),
                "resolution": "GENERATED",
                "notice_date": "",
                "reviewer": "",
                "review_notes": "",
                "draft_created": "FALSE",
                "pdf_path": notice_info["final_path"],
                "email_draft_id": ""
            })
        
        print("-" * 40)
        print("STEP 5: Gmail Drafts (Skipped)")
        print("-" * 40)
        print("  Drafts skipped via --skip-drafts flag")
        print()
    
    # Step 6: Append to Audit Log in Google Sheets
    print("-" * 40)
    print("STEP 6: Updating Audit Log in Google Sheets")
    print("-" * 40)
    
    try:
        append_to_audit_log(audit_records)
    except Exception as e:
        print(f"  ✗ Failed to update audit log: {e}")
    print()
    
    # Summary
    print("=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print(f"  Batch ID: {batch_id}")
    print(f"  Records processed: {len(records)}")
    print(f"  Notices generated: {generated_count}")
    if do_pdf_conversion:
        print(f"  PDFs converted: {pdf_converted}")
    print(f"  Gmail drafts created: {drafts_created}")
    print(f"  Failures: {failed_count + drafts_failed}")
    print()
    print("  Output locations:")
    print(f"    - Review Queue: Google Sheets (Review Queue tab)")
    print(f"    - Audit Log: Google Sheets (Audit Log tab)")
    print(f"    - Notice files: {output_dir}/")
    if drafts_created > 0:
        print(f"    - Email drafts: Gmail Drafts folder ({drafts_created} drafts)")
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
    # Check for command line arguments
    if len(sys.argv) < 2:
        print("Usage: python3 run_notice_agent_full.py \"CSV_FILENAME\" [options]")
        print()
        print("Options:")
        print("  --skip-drafts    Skip Gmail draft creation")
        print("  --keep-docx      Keep .docx files after PDF conversion")
        print()
        print("Available CSV files:")
        for f in list_csv_files():
            print(f"  - {f}")
        sys.exit(1)
    
    csv_filename = sys.argv[1]
    
    # Parse flags
    create_drafts = "--skip-drafts" not in sys.argv
    keep_docx = "--keep-docx" in sys.argv
    
    # Run the pipeline
    success = run_full_pipeline(
        csv_filename, 
        create_drafts=create_drafts,
        keep_docx=keep_docx
    )
    
    if success:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
