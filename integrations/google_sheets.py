"""
Google Sheets Integration for MDF Troubled Loan Notice Agent
Handles reading/writing to the Review Queue spreadsheet.
"""

import os
import sys
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

# Add project root for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import SERVICE_ACCOUNT_KEY

# Configuration
SPREADSHEET_ID = "1z3Kv0NH73h8K7qIaPo-cf5aATFwTne2UdFaQaK7Sp1k"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Sheet names
REVIEW_QUEUE_SHEET = "Review Queue"
AUDIT_LOG_SHEET = "Audit Log"
FUND_CONFIG_SHEET = "Fund Configuration"

PST = ZoneInfo("America/Los_Angeles")


def _now_pst() -> str:
    """Return current time in PST as ISO format string."""
    return datetime.now(PST).strftime("%Y-%m-%d %H:%M:%S")


# Default valid funds (used as fallback and to seed the Fund Configuration sheet)
DEFAULT_VALID_FUNDS = ["Advanced California", "Advanced New Mexico"]

# Path to service account key
SERVICE_ACCOUNT_FILE = str(SERVICE_ACCOUNT_KEY)


def get_sheets_service():
    """
    Authenticate and return a Google Sheets API service object.
    """
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        raise FileNotFoundError(
            f"Service account key not found at: {SERVICE_ACCOUNT_FILE}\n"
            "Please ensure 'service-account-key.json' is in the project folder."
        )
    
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    print("USING SERVICE ACCOUNT:", credentials.service_account_email)
    service = build("sheets", "v4", credentials=credentials)
    return service


def ensure_sheet_exists(service, sheet_name):
    """
    Check if a sheet (tab) exists, create it if not.
    """
    try:
        # Get spreadsheet metadata
        spreadsheet = service.spreadsheets().get(
            spreadsheetId=SPREADSHEET_ID
        ).execute()
        
        # Check if sheet exists
        existing_sheets = [s["properties"]["title"] for s in spreadsheet["sheets"]]
        
        if sheet_name not in existing_sheets:
            # Create the sheet
            request = {
                "requests": [{
                    "addSheet": {
                        "properties": {"title": sheet_name}
                    }
                }]
            }
            service.spreadsheets().batchUpdate(
                spreadsheetId=SPREADSHEET_ID,
                body=request
            ).execute()
            print(f"  Created new sheet: '{sheet_name}'")
            return True
        return False
    except HttpError as e:
        print(f"  Error checking/creating sheet: {e}")
        raise


def clear_and_write_review_queue(records):
    """
    Clear the Review Queue sheet and write new records.
    
    Args:
        records: List of dictionaries with loan data and AI flags
    
    Returns:
        Number of records written
    """
    service = get_sheets_service()
    ensure_sheet_exists(service, REVIEW_QUEUE_SHEET)
    
    # Define headers
    headers = [
        "Loan ID",
        "Borrower Name",
        "Originating Fund",
        "Contact Email",
        "Delinquency Status",
        "Total Past Due",
        "Notice Type",
        "AI Flags",
        "Status",
        "Notice Date",
        "Reviewer",
        "Review Notes",
        "Draft Created",
        "PDF Path",
        "Batch ID"
    ]

    # Build rows
    rows = [headers]  # Start with header row

    for record in records:
        row = [
            record.get("loan_id", ""),
            record.get("borrower_name", ""),
            record.get("originating_fund", ""),
            record.get("contact_email", ""),
            record.get("delinquency_status", ""),
            record.get("total_past_due", ""),
            record.get("notice_type", ""),
            record.get("ai_flags", ""),
            record.get("status", "PENDING"),
            record.get("notice_date", ""),
            record.get("reviewer", ""),
            record.get("review_notes", ""),
            record.get("draft_created", "FALSE"),
            record.get("pdf_path", ""),
            record.get("batch_id", "")
        ]
        rows.append(row)
    
    # Clear existing data and write new
    try:
        # Clear the sheet
        service.spreadsheets().values().clear(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{REVIEW_QUEUE_SHEET}'!A:Z"
        ).execute()
        
        # Write new data
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{REVIEW_QUEUE_SHEET}'!A1",
            valueInputOption="USER_ENTERED",
            body={"values": rows}
        ).execute()
        
        print(f"  ✓ Wrote {len(records)} records to Google Sheets")
        return len(records)
        
    except HttpError as e:
        print(f"  ✗ Error writing to Google Sheets: {e}")
        raise


def append_to_audit_log(audit_records):
    """
    Append records to the Audit Log sheet (preserves history).
    
    Args:
        audit_records: List of dictionaries with audit data
    
    Returns:
        Number of records appended
    """
    service = get_sheets_service()
    sheet_is_new = ensure_sheet_exists(service, AUDIT_LOG_SHEET)
    
    # Define headers
    headers = [
        "Timestamp PST",
        "Batch ID",
        "Loan ID",
        "Borrower Name",
        "Originating Fund",
        "Contact Email",
        "Notice Type",
        "AI Flags",
        "Resolution",
        "Notice Date",
        "Reviewer",
        "Review Notes",
        "Draft Created",
        "PDF Path",
        "Email Draft ID"
    ]
    
    # Check if headers need to be written or updated
    try:
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{AUDIT_LOG_SHEET}'!A1:O1"
        ).execute()
        existing_headers = result.get("values", [[]])[0] if "values" in result else []
    except HttpError:
        existing_headers = []

    # Write/update headers if missing or stale
    if existing_headers != headers:
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{AUDIT_LOG_SHEET}'!A1:O1",
            valueInputOption="USER_ENTERED",
            body={"values": [headers]}
        ).execute()

    # Build data rows (headers handled above via update, not append)
    rows = []
    
    for record in audit_records:
        row = [
            record.get("timestamp_pst", _now_pst()),
            record.get("batch_id", ""),
            record.get("loan_id", ""),
            record.get("borrower_name", ""),
            record.get("originating_fund", ""),
            record.get("contact_email", ""),
            record.get("notice_type", ""),
            record.get("ai_flags", ""),
            record.get("resolution", "GENERATED"),
            record.get("notice_date", ""),
            record.get("reviewer", ""),
            record.get("review_notes", ""),
            record.get("draft_created", "FALSE"),
            record.get("pdf_path", ""),
            record.get("email_draft_id", "")
        ]
        rows.append(row)
    
    # Append to sheet
    try:
        service.spreadsheets().values().append(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{AUDIT_LOG_SHEET}'!A:O",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": rows}
        ).execute()
        
        print(f"  ✓ Appended {len(audit_records)} records to Audit Log")
        return len(audit_records)
        
    except HttpError as e:
        print(f"  ✗ Error appending to Audit Log: {e}")
        raise


def get_prior_notices_from_sheet(loan_id):
    """
    Look up prior notices for a loan from the Audit Log sheet.
    
    Args:
        loan_id: The loan ID to search for
    
    Returns:
        Dictionary with:
        - prior_notice_dates: List of formatted date strings
        - most_recent_notice_2_date: Date string or None
        - has_prior_notices: Boolean
    """
    service = get_sheets_service()
    
    try:
        # Ensure sheet exists
        ensure_sheet_exists(service, AUDIT_LOG_SHEET)
        
        # Get all audit log data
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{AUDIT_LOG_SHEET}'!A:F"  # Timestamp through Notice Type
        ).execute()
        
        rows = result.get("values", [])
        if len(rows) <= 1:  # Only header or empty
            return {
                "prior_notice_dates": [],
                "most_recent_notice_2_date": None,
                "has_prior_notices": False
            }
        
        # Find matching records (skip header)
        prior_notices = []
        notice_2_dates = []
        
        for row in rows[1:]:
            if len(row) >= 6:
                row_loan_id = str(row[2]).strip()  # Column C = Loan ID
                if row_loan_id == str(loan_id).strip():
                    timestamp = row[0]  # Column A = Timestamp
                    notice_type = row[5] if len(row) > 5 else ""  # Column F = Notice Type
                    
                    # Parse timestamp
                    try:
                        dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                        formatted_date = dt.strftime("%B %d, %Y")
                        prior_notices.append({
                            "date": formatted_date,
                            "datetime": dt,
                            "notice_type": notice_type
                        })
                        
                        if "2" in str(notice_type):
                            notice_2_dates.append({
                                "date": formatted_date,
                                "datetime": dt
                            })
                    except (ValueError, TypeError):
                        continue
        
        # Sort by date
        prior_notices.sort(key=lambda x: x["datetime"])
        notice_2_dates.sort(key=lambda x: x["datetime"])
        
        # Format the list of dates
        date_list = [n["date"] for n in prior_notices]
        
        # Get most recent Notice 2 date
        most_recent_notice_2 = notice_2_dates[-1]["date"] if notice_2_dates else None
        
        return {
            "prior_notice_dates": date_list,
            "most_recent_notice_2_date": most_recent_notice_2,
            "has_prior_notices": len(prior_notices) > 0
        }
        
    except HttpError as e:
        print(f"  Warning: Could not check prior notices: {e}")
        return {
            "prior_notice_dates": [],
            "most_recent_notice_2_date": None,
            "has_prior_notices": False
        }


def format_prior_notice_dates(date_list):
    """
    Format a list of dates into natural language.
    
    Examples:
        ["January 15, 2026"] -> "January 15, 2026"
        ["January 15, 2026", "January 30, 2026"] -> "January 15, 2026 and January 30, 2026"
        ["Jan 15", "Jan 30", "Feb 5"] -> "January 15, 2026, January 30, 2026, and February 5, 2026"
    """
    if not date_list:
        return ""
    elif len(date_list) == 1:
        return date_list[0]
    elif len(date_list) == 2:
        return f"{date_list[0]} and {date_list[1]}"
    else:
        return ", ".join(date_list[:-1]) + f", and {date_list[-1]}"


def seed_fund_configuration(service):
    """
    Write default fund names to the Fund Configuration sheet.
    Called automatically when the sheet is empty or newly created.
    """
    rows = [["Valid Fund Names"]]  # Header
    for fund in DEFAULT_VALID_FUNDS:
        rows.append([fund])

    service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{FUND_CONFIG_SHEET}'!A1",
        valueInputOption="USER_ENTERED",
        body={"values": rows}
    ).execute()
    print(f"  Seeded Fund Configuration with defaults: {DEFAULT_VALID_FUNDS}")


def get_valid_funds_from_sheet():
    """
    Read valid fund names from the Fund Configuration sheet (Column A).

    Returns:
        List of fund name strings, or None if the sheet can't be read
        (signals callers to use hardcoded fallback).
    """
    try:
        service = get_sheets_service()
        ensure_sheet_exists(service, FUND_CONFIG_SHEET)

        # Read Column A
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{FUND_CONFIG_SHEET}'!A:A"
        ).execute()

        rows = result.get("values", [])

        # If empty or only header, seed with defaults
        if len(rows) <= 1:
            seed_fund_configuration(service)
            return list(DEFAULT_VALID_FUNDS)

        # Skip header row, collect non-empty fund names
        funds = [row[0].strip() for row in rows[1:] if row and row[0].strip()]

        if not funds:
            seed_fund_configuration(service)
            return list(DEFAULT_VALID_FUNDS)

        print(f"  Loaded {len(funds)} valid funds from Google Sheets: {funds}")
        return funds

    except HttpError as e:
        print(f"  Warning: Could not read Fund Configuration sheet: {e}")
        return None
    except Exception as e:
        print(f"  Warning: Could not read Fund Configuration sheet: {e}")
        return None


def test_connection():
    """
    Test the Google Sheets connection.
    """
    print("Testing Google Sheets connection...")
    print(f"  Spreadsheet ID: {SPREADSHEET_ID}")
    print(f"  Service Account Key: {SERVICE_ACCOUNT_FILE}")
    
    try:
        service = get_sheets_service()
        
        # Get spreadsheet title
        spreadsheet = service.spreadsheets().get(
            spreadsheetId=SPREADSHEET_ID
        ).execute()
        
        title = spreadsheet.get("properties", {}).get("title", "Unknown")
        sheets = [s["properties"]["title"] for s in spreadsheet.get("sheets", [])]
        
        print(f"  ✓ Connected successfully!")
        print(f"  Spreadsheet title: {title}")
        print(f"  Existing sheets: {sheets}")
        return True
        
    except FileNotFoundError as e:
        print(f"  ✗ {e}") 
        return False
    except HttpError as e:
        print(f"  ✗ API Error: {e}")
        return False
    except Exception as e:
        print(f"  ✗ Unexpected error: {e}")
        return False


# Allow running this file directly to test connection
if __name__ == "__main__":
    test_connection()
