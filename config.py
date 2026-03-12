"""
Centralized path configuration for MDF Notice Agent.

All file paths used across the project are defined here.
Paths are resolved relative to PROJECT_ROOT so they work
regardless of which script is the entry point.
"""

import os
from pathlib import Path

# Project root is the directory containing this config.py file
PROJECT_ROOT = Path(os.path.dirname(os.path.abspath(__file__)))

# --- Input Data ---
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_CSV = DATA_DIR / "Troubled Loan Notices_Feb 16 2026.csv"

# --- Templates ---
TEMPLATES_DIR = PROJECT_ROOT / "templates"
TEMPLATE_FILES = {
    1: TEMPLATES_DIR / "Template_Notice of Breach (#1).docx",
    2: TEMPLATES_DIR / "Template_Notice of Default (#2).docx",
    3: TEMPLATES_DIR / "Template_Final Notice of Default (#3).docx",
}

# --- Output Directories ---
OUTPUT_DIR = PROJECT_ROOT / "output"
GENERATED_NOTICES_DIR = OUTPUT_DIR / "notices"
GENERATED_PDF_DIR = OUTPUT_DIR / "pdf"
TEST_OUTPUT_DIR = OUTPUT_DIR / "test"

# --- Intermediate / Output CSVs ---
REVIEW_QUEUE_CSV = OUTPUT_DIR / "Review_Queue_Output.csv"
AUDIT_LOG_CSV = OUTPUT_DIR / "Notice_Audit_Log.csv"

# --- Credentials ---
CREDENTIALS_DIR = PROJECT_ROOT / "credentials"
SERVICE_ACCOUNT_KEY = CREDENTIALS_DIR / "service-account-key.json"
OAUTH_CREDENTIALS = CREDENTIALS_DIR / "oauth_credentials.json"
GMAIL_TOKEN = CREDENTIALS_DIR / "gmail_token.pickle"


# --- Email Testing ---
# All notice emails are currently sent to TEST_RECIPIENT_EMAIL in
# integrations/gmail.py. To switch to production (drafts to borrower
# contact emails), update that file.
TEST_RECIPIENT_EMAIL = "bhushan@missiondrivenfinance.com"


def ensure_output_dirs():
    """Create output directories if they don't exist."""
    for d in [OUTPUT_DIR, GENERATED_NOTICES_DIR, GENERATED_PDF_DIR, TEST_OUTPUT_DIR]:
        d.mkdir(parents=True, exist_ok=True)
