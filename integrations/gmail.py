"""
Gmail Integration for MDF Troubled Loan Notice Agent
Handles sending notice emails with attachments.

TEST MODE: All emails are sent to TEST_RECIPIENT_EMAIL.
To switch to production (Gmail drafts to borrower), see CLAUDE.md.
"""

import os
import sys
import base64
import pickle
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Add project root for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OAUTH_CREDENTIALS, GMAIL_TOKEN

# Test mode: ALL emails go here. Never to borrower contact emails.
TEST_RECIPIENT_EMAIL = "bhushan@missiondrivenfinance.com"
TEST_CC_EMAIL = "bhushan@missiondrivenfinance.com"

# Configuration
SCOPES = ["https://www.googleapis.com/auth/gmail.compose"]

# Path to OAuth credentials
OAUTH_CREDENTIALS_FILE = str(OAUTH_CREDENTIALS)
TOKEN_FILE = str(GMAIL_TOKEN)


def get_gmail_service():
    """
    Authenticate and return a Gmail API service object.
    Uses OAuth flow - will open browser on first run.
    """
    creds = None
    
    # Check for existing token
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "rb") as token:
            creds = pickle.load(token)
    
    # If no valid credentials, do OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                # Token refresh failed, need new auth
                creds = None
        
        if not creds:
            if not os.path.exists(OAUTH_CREDENTIALS_FILE):
                raise FileNotFoundError(
                    f"OAuth credentials not found at: {OAUTH_CREDENTIALS_FILE}\n"
                    "Please ensure 'oauth_credentials.json' is in the project folder."
                )
            
            flow = InstalledAppFlow.from_client_secrets_file(
                OAUTH_CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        with open(TOKEN_FILE, "wb") as token:
            pickle.dump(creds, token)
    
    service = build("gmail", "v1", credentials=creds)
    return service


def send_email_with_attachment(
    to_email,
    subject,
    body_text,
    attachment_path,
    cc_email=None
):
    """
    Send an email with an attachment via Gmail API.

    Args:
        to_email: Recipient email address
        subject: Email subject line
        body_text: Plain text email body
        attachment_path: Path to file to attach
        cc_email: Optional CC email address

    Returns:
        Dictionary with message_id, or None if failed
    """
    service = get_gmail_service()

    # Create message
    message = MIMEMultipart()
    message["to"] = to_email
    message["subject"] = subject
    if cc_email:
        message["cc"] = cc_email

    # Add body
    message.attach(MIMEText(body_text, "plain"))

    # Add attachment
    if attachment_path and os.path.exists(attachment_path):
        filename = os.path.basename(attachment_path)

        with open(attachment_path, "rb") as f:
            attachment = MIMEBase("application", "octet-stream")
            attachment.set_payload(f.read())

        encoders.encode_base64(attachment)
        attachment.add_header(
            "Content-Disposition",
            f"attachment; filename={filename}"
        )
        message.attach(attachment)
    else:
        print(f"  Warning: Attachment not found: {attachment_path}")

    # Encode message
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    try:
        sent = service.users().messages().send(
            userId="me",
            body={"raw": raw_message}
        ).execute()

        return {
            "message_id": sent["id"]
        }

    except HttpError as e:
        print(f"  ✗ Error sending email: {e}")
        return None


def send_notice_email(record, attachment_path):
    """
    Send a notice email with attachment.

    TEST MODE: All emails are sent to TEST_RECIPIENT_EMAIL.
    The original borrower contact email is noted in the body for reference.

    Args:
        record: Dictionary with loan data
        attachment_path: Path to the notice document

    Returns:
        Dictionary with message_id, or None if failed
    """
    borrower_name = record.get("borrower_name", "Borrower")
    loan_id = record.get("loan_id", "Unknown")
    notice_type = record.get("notice_type", "1")
    contact_email = record.get("contact_email", "")

    # Determine notice type name
    notice_names = {
        "1": "Notice of Breach",
        "2": "Notice of Default",
        "3": "Final Notice of Default"
    }
    notice_name = notice_names.get(notice_type, "Notice")

    # Build subject line — clearly marked as test
    subject = f"[TEST] {notice_name} - Loan #{loan_id} - {borrower_name}"

    # Build email body with test banner
    body = f"""[TEST EMAIL - This is an automated test. Do not forward.]
[Original borrower contact email: {contact_email or 'N/A'}]

Dear Borrower,

Please find attached the {notice_name} regarding Loan #{loan_id}.

This notice requires your immediate attention. Please review the attached document carefully and contact us if you have any questions.

Sincerely,
Mission Driven Finance
"""

    return send_email_with_attachment(
        to_email=TEST_RECIPIENT_EMAIL,
        subject=subject,
        body_text=body,
        attachment_path=attachment_path,
        cc_email=TEST_CC_EMAIL
    )


def send_notices_for_batch(records_with_paths):
    """
    Send notice emails for a batch of records.

    Args:
        records_with_paths: List of tuples (record, attachment_path)

    Returns:
        Dictionary with counts and message IDs
    """
    results = {
        "total": len(records_with_paths),
        "success": 0,
        "failed": 0,
        "messages": []
    }

    print(f"  *** TEST MODE: All emails sent to {TEST_RECIPIENT_EMAIL} ***")
    print(f"  Sending {len(records_with_paths)} notice emails...")

    for record, attachment_path in records_with_paths:
        loan_id = record.get("loan_id", "Unknown")

        send_result = send_notice_email(record, attachment_path)

        if send_result:
            results["success"] += 1
            results["messages"].append({
                "loan_id": loan_id,
                "message_id": send_result["message_id"],
                "borrower": record.get("borrower_name", "")
            })
        else:
            results["failed"] += 1

    print(f"  ✓ Sent: {results['success']} emails")
    if results["failed"] > 0:
        print(f"  ✗ Failed: {results['failed']} emails")

    return results


def test_gmail_connection():
    """
    Test the Gmail API connection.
    """
    print("Testing Gmail connection...")
    print(f"  OAuth Credentials: {OAUTH_CREDENTIALS_FILE}")
    print(f"  Token File: {TOKEN_FILE}")
    
    try:
        service = get_gmail_service()
        
        # Get user profile to verify connection
        profile = service.users().getProfile(userId="me").execute()
        email = profile.get("emailAddress", "Unknown")
        
        print(f"  ✓ Connected successfully!")
        print(f"  Authenticated as: {email}")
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


def test_create_draft():
    """
    Create a test draft to verify everything works.
    """
    print("Creating test draft...")
    
    try:
        service = get_gmail_service()
        
        # Create a simple test message
        message = MIMEText("This is a test draft from the MDF Notice Agent. You can delete this.")
        message["to"] = "sean@nudesk.ai"
        message["subject"] = "TEST - MDF Notice Agent Draft Creation"
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
        
        draft = service.users().drafts().create(
            userId="me",
            body={"message": {"raw": raw_message}}
        ).execute()
        
        print(f"  ✓ Test draft created!")
        print(f"  Draft ID: {draft['id']}")
        print(f"  Check your Gmail Drafts folder.")
        return True
        
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


# Allow running this file directly to test
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--test-draft":
        test_gmail_connection()
        print()
        test_create_draft()
    else:
        test_gmail_connection()
        print()
        print("To create a test draft, run:")
        print("  python3 gmail_integration.py --test-draft")
