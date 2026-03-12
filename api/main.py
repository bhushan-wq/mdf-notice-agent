#!/usr/bin/env python3
"""
FastAPI Application for MDF Troubled Loan Notice Agent
Wraps existing pipeline scripts as REST API endpoints.
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Add parent directory to path to import existing modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from notices.parser import parse_csv, detect_anomalies, classify_notice_type
from integrations.google_sheets import (
    clear_and_write_review_queue,
    test_connection as test_sheets_connection,
    get_valid_funds_from_sheet,
    SPREADSHEET_ID,
    get_sheets_service,
    REVIEW_QUEUE_SHEET
)
from scripts.create_approved_drafts import (
    get_approved_records,
    generate_document_for_record,
    convert_to_pdf,
    update_review_queue_row,
)
from integrations.google_sheets import append_to_audit_log
from integrations.gmail import send_notice_email

# Initialize FastAPI app
app = FastAPI(
    title="MDF Agent API",
    description="REST API for troubled loan notice generation",
    version="2.1.0"
)


# Request/Response Models
class ReviewQueueRequest(BaseModel):
    csv_filename: str
    csv_content: Optional[str] = None  # Base64 encoded CSV content (alternative to file upload)


class CreateDraftsRequest(BaseModel):
    source_csv: str = ""
    dry_run: bool = False


class ReviewQueueResponse(BaseModel):
    success: bool
    batch_id: str
    records_processed: int
    notice_type_1: int
    notice_type_2: int
    notice_type_3: int
    records_flagged: int
    spreadsheet_url: str
    message: str


class CreateDraftsResponse(BaseModel):
    success: bool
    approved_records: int
    successfully_processed: int
    failed: int
    documents_created: int
    pdfs_created: int
    drafts_created: int
    message: str
    spreadsheet_url: str


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    google_sheets_connected: bool
    gmail_connected: bool


# Endpoints

@app.get("/", response_model=dict)
async def root():
    """Root endpoint - API information"""
    return {
        "name": "MDF Troubled Loan Notice Agent API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/api/health",
            "review_queue": "/api/review-queue (POST)",
            "create_drafts": "/api/create-drafts (POST)",
            "docs": "/docs"
        }
    }


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint - verifies API and integrations are working.
    """
    # Test Google Sheets connection
    sheets_connected = False
    try:
        sheets_connected = test_sheets_connection()
    except Exception:
        pass

    # Test Gmail connection (basic check - token file exists)
    gmail_connected = os.path.exists(str(config.GMAIL_TOKEN))

    return HealthResponse(
        status="ok" if sheets_connected else "degraded",
        timestamp=datetime.now().isoformat(),
        google_sheets_connected=sheets_connected,
        gmail_connected=gmail_connected
    )


@app.post("/api/review-queue", response_model=ReviewQueueResponse)
async def create_review_queue(request: ReviewQueueRequest):
    """
    Generate Review Queue from CSV file.

    This is Step 1 of the two-step approval workflow:
    1. Parse CSV and detect anomalies
    2. Classify notice types
    3. Write Review Queue to Google Sheets

    Returns summary of records processed.
    """
    try:
        import base64
        import tempfile
        
        csv_filename = request.csv_filename
        
        # Handle base64 CSV content if provided
        if request.csv_content:
            csv_data = base64.b64decode(request.csv_content).decode("utf-8")
            temp_file = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
            temp_file.write(csv_data)
            temp_file.close()
            csv_filename = temp_file.name
        elif not os.path.exists(csv_filename):
            raise HTTPException(
                status_code=404,
                detail=f"CSV file not found: {csv_filename}. Provide csv_content (base64) instead."
            )
        # Generate batch ID
        batch_id = f"BATCH-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        # Test Google Sheets connection
        if not test_sheets_connection():
            raise HTTPException(
                status_code=503,
                detail="Cannot connect to Google Sheets"
            )

        # Parse CSV
        records = parse_csv(csv_filename)

        # Classify notice types
        for record in records:
            record.notice_type = classify_notice_type(record.delinquency_status)

        # Fetch valid funds from Google Sheets (falls back to defaults if unavailable)
        valid_funds = get_valid_funds_from_sheet()

        # Detect anomalies (modifies records in place)
        detect_anomalies(records, valid_funds=valid_funds)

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

        # Count anomalies
        flagged_count = sum(1 for r in records if r.anomalies)

        # Convert LoanRecord dataclass objects to dictionaries for Google Sheets
        records_as_dicts = []
        for record in records:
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

        # Write to Google Sheets
        clear_and_write_review_queue(records_as_dicts)

        # Append to Audit Log (log every pipeline run, not just draft creation)
        audit_records = []
        for rd in records_as_dicts:
            audit_records.append({
                "batch_id": rd.get("batch_id", batch_id),
                "loan_id": rd.get("loan_id", ""),
                "borrower_name": rd.get("borrower_name", ""),
                "originating_fund": rd.get("originating_fund", ""),
                "contact_email": rd.get("contact_email", ""),
                "notice_type": rd.get("notice_type", ""),
                "ai_flags": rd.get("ai_flags", ""),
                "resolution": "QUEUED",
                "notice_date": rd.get("notice_date", ""),
                "reviewer": "",
                "review_notes": "",
                "draft_created": "FALSE",
                "pdf_path": "",
                "email_draft_id": ""
            })
        try:
            append_to_audit_log(audit_records)
        except Exception as e:
            print(f"  Warning: Could not update audit log: {e}")

        return ReviewQueueResponse(
            success=True,
            batch_id=batch_id,
            records_processed=len(records),
            notice_type_1=type_counts["1"],
            notice_type_2=type_counts["2"],
            notice_type_3=type_counts["3"],
            records_flagged=flagged_count,
            spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit",
            message=f"Review queue generated successfully. {len(records)} records processed, {flagged_count} flagged."
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating review queue: {str(e)}"
        )


@app.post("/api/create-drafts", response_model=CreateDraftsResponse)
async def create_drafts_for_approved(request: CreateDraftsRequest):
    """
    Create documents and Gmail drafts for approved records.

    This is Step 2 of the two-step approval workflow:
    1. Fetch approved records from Google Sheets
    2. Generate Word documents
    3. Convert to PDF
    4. Create Gmail drafts
    5. Update Review Queue and Audit Log

    Returns summary of processing results.
    """
    try:
        source_csv = request.source_csv or str(config.DEFAULT_CSV)
        dry_run = request.dry_run

        # Verify source CSV exists
        if not os.path.exists(source_csv):
            raise HTTPException(
                status_code=404,
                detail=f"Source CSV not found: {source_csv}"
            )

        # Get approved records
        approved_records = get_approved_records()

        if not approved_records:
            return CreateDraftsResponse(
                success=True,
                approved_records=0,
                successfully_processed=0,
                failed=0,
                documents_created=0,
                pdfs_created=0,
                drafts_created=0,
                message="No approved records found (Status = 'APPROVED' and Draft Created != 'TRUE')",
                spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit"
            )

        if dry_run:
            return CreateDraftsResponse(
                success=True,
                approved_records=len(approved_records),
                successfully_processed=len(approved_records),
                failed=0,
                documents_created=0,
                pdfs_created=0,
                drafts_created=0,
                message=f"DRY RUN: Would process {len(approved_records)} approved records",
                spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit"
            )

        # Process each approved record
        successful = 0
        failed = 0
        documents_created = 0
        pdfs_created = 0
        drafts_created = 0

        for record in approved_records:
            loan_id = record.get('Loan ID', 'UNKNOWN')
            borrower_name = record.get('Borrower Name', 'UNKNOWN')
            notice_type = record.get('Notice Type', '1')
            row_index = record.get('_row_index', 0)

            try:
                # Generate Word document
                docx_path = generate_document_for_record(record, source_csv)

                if not docx_path:
                    failed += 1
                    continue

                documents_created += 1

                # Convert to PDF
                pdf_path = convert_to_pdf(docx_path)

                if not pdf_path:
                    pdf_path = docx_path  # Fallback to DOCX

                if pdf_path.endswith('.pdf'):
                    pdfs_created += 1

                # Create Gmail draft
                draft_record = {
                    'loan_id': loan_id,
                    'borrower_name': borrower_name,
                    'contact_name': record.get('Contact Name', ''),
                    'notice_type': notice_type,
                    'total_past_due': record.get('Total Past Due', ''),
                    'delinquency_status': record.get('Delinquency Status', ''),
                    'contact_email': record.get('Contact Email', '')
                }

                result = send_notice_email(draft_record, pdf_path)

                if result:
                    draft_id = result.get('message_id', '')
                    drafts_created += 1

                    # Update Review Queue
                    update_review_queue_row(row_index, draft_created=True, pdf_path=pdf_path)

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
                    append_to_audit_log([audit_record])

                    successful += 1
                else:
                    failed += 1

            except Exception as e:
                failed += 1
                continue

        return CreateDraftsResponse(
            success=True,
            approved_records=len(approved_records),
            successfully_processed=successful,
            failed=failed,
            documents_created=documents_created,
            pdfs_created=pdfs_created,
            drafts_created=drafts_created,
            message=f"Processed {successful}/{len(approved_records)} approved records successfully",
            spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error creating drafts: {str(e)}"
        )


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc.detail) if hasattr(exc, "detail") else "Not found"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
