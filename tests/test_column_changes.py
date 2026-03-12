"""
Unit tests for Feb 2026 column/field changes:
- Fund → Originating Fund rename
- Contact Email column added
- Timestamp PST
- Notice Date MM/DD/YYYY formatting
- Audit log column alignment (15 columns everywhere)
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestNoticeDateFormatting(unittest.TestCase):
    """Test the _format_notice_date helper in generator.py"""

    def setUp(self):
        from notices.generator import _format_notice_date
        self.fmt = _format_notice_date

    def test_mm_dd_yyyy_passthrough(self):
        self.assertEqual(self.fmt("02/17/2026"), "02/17/2026")

    def test_iso_format(self):
        self.assertEqual(self.fmt("2026-02-17"), "02/17/2026")

    def test_long_month_format(self):
        self.assertEqual(self.fmt("February 17, 2026"), "02/17/2026")

    def test_short_year(self):
        self.assertEqual(self.fmt("02/17/26"), "02/17/2026")

    def test_empty_string(self):
        self.assertEqual(self.fmt(""), "")

    def test_whitespace(self):
        self.assertEqual(self.fmt("  02/17/2026  "), "02/17/2026")

    def test_unrecognized_format_passthrough(self):
        # Should return as-is if no format matches
        self.assertEqual(self.fmt("17th Feb 2026"), "17th Feb 2026")


class TestReviewQueueHeaders(unittest.TestCase):
    """Test that Review Queue headers match the expected 15-column layout."""

    @patch("integrations.google_sheets.get_sheets_service")
    @patch("integrations.google_sheets.ensure_sheet_exists")
    def test_review_queue_has_15_columns(self, mock_ensure, mock_service):
        mock_svc = MagicMock()
        mock_service.return_value = mock_svc
        mock_svc.spreadsheets.return_value.values.return_value.clear.return_value.execute.return_value = {}
        mock_svc.spreadsheets.return_value.values.return_value.update.return_value.execute.return_value = {}

        from integrations.google_sheets import clear_and_write_review_queue

        test_record = {
            "loan_id": "1234",
            "borrower_name": "Test Borrower",
            "originating_fund": "MDF Fund I, LP",
            "contact_email": "test@example.com",
            "delinquency_status": "30 days",
            "total_past_due": "$1,000.00",
            "notice_type": "1",
            "ai_flags": "",
            "status": "PENDING",
            "notice_date": "",
            "reviewer": "",
            "review_notes": "",
            "draft_created": "FALSE",
            "pdf_path": "",
            "batch_id": "BATCH-TEST",
        }

        clear_and_write_review_queue([test_record])

        # Get the values that were written
        call_args = mock_svc.spreadsheets().values().update.call_args
        written_rows = call_args[1]["body"]["values"]

        headers = written_rows[0]
        data_row = written_rows[1]

        # Verify 15 columns
        self.assertEqual(len(headers), 15, f"Expected 15 headers, got {len(headers)}: {headers}")
        self.assertEqual(len(data_row), 15, f"Expected 15 data columns, got {len(data_row)}")

        # Verify renamed column
        self.assertIn("Originating Fund", headers)
        self.assertNotIn("Fund", headers)

        # Verify Contact Email column exists and is right after Originating Fund
        self.assertIn("Contact Email", headers)
        fund_idx = headers.index("Originating Fund")
        email_idx = headers.index("Contact Email")
        self.assertEqual(email_idx, fund_idx + 1, "Contact Email should be right after Originating Fund")

        # Verify data maps correctly
        self.assertEqual(data_row[fund_idx], "MDF Fund I, LP")
        self.assertEqual(data_row[email_idx], "test@example.com")


class TestAuditLogHeaders(unittest.TestCase):
    """Test that Audit Log headers match the expected 15-column layout."""

    @patch("integrations.google_sheets.get_sheets_service")
    @patch("integrations.google_sheets.ensure_sheet_exists")
    def test_audit_log_has_15_columns(self, mock_ensure, mock_service):
        mock_svc = MagicMock()
        mock_service.return_value = mock_svc

        # Simulate empty sheet (no existing headers) — triggers header update
        mock_svc.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {}
        mock_svc.spreadsheets.return_value.values.return_value.update.return_value.execute.return_value = {}
        mock_svc.spreadsheets.return_value.values.return_value.append.return_value.execute.return_value = {}

        from integrations.google_sheets import append_to_audit_log

        test_record = {
            "batch_id": "BATCH-TEST",
            "loan_id": "1234",
            "borrower_name": "Test Borrower",
            "originating_fund": "MDF Fund I, LP",
            "contact_email": "test@example.com",
            "notice_type": "1",
            "ai_flags": "",
            "resolution": "GENERATED",
            "notice_date": "",
            "reviewer": "",
            "review_notes": "",
            "draft_created": "TRUE",
            "pdf_path": "/app/output/test.pdf",
            "email_draft_id": "abc123",
        }

        append_to_audit_log([test_record])

        # Headers are now written via update() (not append), check that call
        update_args = mock_svc.spreadsheets().values().update.call_args
        headers = update_args[1]["body"]["values"][0]

        # Data rows are appended separately
        append_args = mock_svc.spreadsheets().values().append.call_args
        data_row = append_args[1]["body"]["values"][0]

        # Verify 15 columns
        self.assertEqual(len(headers), 15, f"Expected 15 headers, got {len(headers)}: {headers}")
        self.assertEqual(len(data_row), 15, f"Expected 15 data columns, got {len(data_row)}")

        # Verify renamed columns
        self.assertIn("Timestamp PST", headers)
        self.assertNotIn("Timestamp", headers)
        self.assertIn("Originating Fund", headers)
        self.assertNotIn("Fund", headers)
        self.assertIn("Contact Email", headers)
        self.assertIn("Notice Date", headers)

        # Verify column ordering: Originating Fund then Contact Email
        fund_idx = headers.index("Originating Fund")
        email_idx = headers.index("Contact Email")
        self.assertEqual(email_idx, fund_idx + 1)

        # Verify Notice Date is before Reviewer
        nd_idx = headers.index("Notice Date")
        rev_idx = headers.index("Reviewer")
        self.assertLess(nd_idx, rev_idx, "Notice Date should be before Reviewer")

        # Verify append range is A:O
        self.assertIn("A:O", append_args[1].get("range", append_args[0][0] if append_args[0] else ""))

    @patch("integrations.google_sheets.get_sheets_service")
    @patch("integrations.google_sheets.ensure_sheet_exists")
    def test_audit_log_timestamp_is_pst(self, mock_ensure, mock_service):
        mock_svc = MagicMock()
        mock_service.return_value = mock_svc
        mock_svc.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {
            "values": [["Timestamp PST"]]  # Sheet already has headers
        }
        mock_svc.spreadsheets.return_value.values.return_value.append.return_value.execute.return_value = {}

        from integrations.google_sheets import append_to_audit_log

        test_record = {
            "batch_id": "BATCH-TEST",
            "loan_id": "1234",
            "borrower_name": "Test",
            "originating_fund": "",
            "contact_email": "",
            "notice_type": "1",
            "ai_flags": "",
            "resolution": "GENERATED",
            "notice_date": "",
            "reviewer": "",
            "review_notes": "",
            "draft_created": "FALSE",
            "pdf_path": "",
            "email_draft_id": "",
        }

        append_to_audit_log([test_record])

        call_args = mock_svc.spreadsheets().values().append.call_args
        written_rows = call_args[1]["body"]["values"]
        data_row = written_rows[0]  # No header row since sheet already has data

        # Timestamp (first column) should be in PST format YYYY-MM-DD HH:MM:SS
        timestamp = data_row[0]
        # Should be parseable and not ISO format with T
        self.assertNotIn("T", timestamp, "Timestamp should not be ISO format")
        self.assertRegex(timestamp, r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")


class TestLocalAuditLogFieldnames(unittest.TestCase):
    """Test that local CSV audit log has correct fieldnames."""

    def test_fieldnames_have_15_columns(self):
        import csv
        import tempfile
        from notices.audit_log import append_to_audit_log

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        # Delete the file so append_to_audit_log sees it as new and writes headers
        os.unlink(temp_path)

        try:
            # Write a record
            test_record = {
                'Timestamp PST': '2026-02-16 10:00:00',
                'Batch ID': 'TEST',
                'Loan ID': '1234',
                'Borrower Name': 'Test',
                'Originating Fund': 'MDF Fund I, LP',
                'Contact Email': 'test@example.com',
                'Notice Type': '1',
                'AI Flags': '',
                'Resolution': 'GENERATED',
                'Notice Date': '',
                'Reviewer': '',
                'Review Notes': '',
                'Draft Created': 'FALSE',
                'PDF Path': '',
                'Email Draft ID': '',
            }

            append_to_audit_log([test_record], temp_path, 'BATCH-TEST')

            # Read back and verify
            with open(temp_path, 'r') as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames

            self.assertEqual(len(fieldnames), 15, f"Expected 15 fieldnames, got {len(fieldnames)}: {fieldnames}")
            self.assertIn('Timestamp PST', fieldnames)
            self.assertNotIn('Timestamp', fieldnames)
            self.assertIn('Originating Fund', fieldnames)
            self.assertNotIn('Fund', fieldnames)
            self.assertIn('Contact Email', fieldnames)
            self.assertIn('Notice Date', fieldnames)
        finally:
            os.unlink(temp_path)


class TestGeneratorNoticeDateIntegration(unittest.TestCase):
    """Test that generator uses notice_date correctly."""

    def test_notice_date_placeholder_kept_when_empty(self):
        """When no notice_date provided, [Notice Date] stays literal."""
        from notices.generator import generate_notice
        import tempfile
        from docx import Document

        # Create a minimal template
        doc = Document()
        doc.add_paragraph("[Notice Date]")
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            template_path = f.name
            doc.save(template_path)

        output_path = template_path.replace('.docx', '_output.docx')

        try:
            record = {"Loan ID": "1234", "Borrower Name": "Test", "Amount Due": "1000"}
            loan_details = {
                "Agreement Date": "2025-01-01",
                "Last Payment Due Date": "2025-12-01",
                "Street Address": "123 Main St",
                "City": "San Diego",
                "State": "CA",
                "Zip": "92101",
                "Originating Fund": "Test Fund",
                "Contact Email": "test@example.com",
            }

            replacements, flags = generate_notice(
                record, loan_details, template_path, output_path, 1, notice_date=""
            )

            # [Notice Date] should map to itself (literal)
            self.assertEqual(replacements['[Notice Date]'], '[Notice Date]')
        finally:
            os.unlink(template_path)
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_notice_date_formatted_mm_dd_yyyy(self):
        """When notice_date provided, it should be formatted as MM/DD/YYYY."""
        from notices.generator import generate_notice
        import tempfile
        from docx import Document

        doc = Document()
        doc.add_paragraph("[Notice Date]")
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            template_path = f.name
            doc.save(template_path)

        output_path = template_path.replace('.docx', '_output.docx')

        try:
            record = {"Loan ID": "1234", "Borrower Name": "Test", "Amount Due": "1000"}
            loan_details = {
                "Agreement Date": "2025-01-01",
                "Last Payment Due Date": "2025-12-01",
                "Street Address": "123 Main St",
                "City": "San Diego",
                "State": "CA",
                "Zip": "92101",
                "Originating Fund": "Test Fund",
                "Contact Email": "test@example.com",
            }

            replacements, flags = generate_notice(
                record, loan_details, template_path, output_path, 1, notice_date="2/17/2026"
            )

            self.assertEqual(replacements['[Notice Date]'], '02/17/2026')
        finally:
            os.unlink(template_path)
            if os.path.exists(output_path):
                os.unlink(output_path)


class TestInvestorStatementsRemoved(unittest.TestCase):
    """Verify investor_statements folder is gone."""

    def test_folder_does_not_exist(self):
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(project_root, "investor_statements")
        self.assertFalse(os.path.exists(path), "investor_statements/ should be removed")

    def test_no_import_in_api(self):
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        api_path = os.path.join(project_root, "api", "main.py")
        with open(api_path, 'r') as f:
            content = f.read()
        self.assertNotIn("investor_statements", content)


class TestScriptAuditRecordKeys(unittest.TestCase):
    """Verify that scripts build audit records with the new key names."""

    def test_run_notice_agent_sheets_uses_originating_fund(self):
        """Check that run_notice_agent_sheets.py uses originating_fund not fund."""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(project_root, "scripts", "run_notice_agent_sheets.py")
        with open(path, 'r') as f:
            content = f.read()

        # Audit records should use originating_fund
        self.assertIn('"originating_fund":', content)
        self.assertIn('"contact_email":', content)
        # Should NOT have old "fund": key in audit records (but "fund" may appear in other contexts)
        # Check that "fund": doesn't appear as a dict key in audit_records
        # More targeted: no "timestamp" key in audit dicts (timestamp is auto-generated by google_sheets)
        self.assertNotIn('"timestamp": datetime', content)

    def test_api_main_uses_originating_fund(self):
        """Check that api/main.py uses originating_fund not fund."""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(project_root, "api", "main.py")
        with open(path, 'r') as f:
            content = f.read()

        self.assertIn('"originating_fund":', content)
        self.assertIn('"contact_email":', content)


if __name__ == "__main__":
    unittest.main()
