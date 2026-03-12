#!/usr/bin/env python3
"""
PDF Conversion Utility for Troubled Loan Notice Agent
Converts .docx notice files to PDF format using macOS's built-in conversion
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Tuple


def convert_docx_to_pdf_macos(docx_path: str, pdf_path: str) -> bool:
    """
    Convert a .docx file to PDF using macOS's Microsoft Word.

    Args:
        docx_path: Path to the input .docx file
        pdf_path: Path to the output .pdf file

    Returns:
        True if successful, False otherwise
    """
    try:
        # Use AppleScript to convert via Microsoft Word if available
        applescript = f'''
        tell application "Microsoft Word"
            set doc to open POSIX file "{docx_path}"
            save as doc file name "{pdf_path}" file format format PDF
            close doc
        end tell
        '''

        result = subprocess.run(
            ['osascript', '-e', applescript],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0 and os.path.exists(pdf_path):
            return True
        else:
            return convert_with_libreoffice(docx_path, pdf_path)

    except subprocess.TimeoutExpired:
        print(f"  ✗ Timeout converting {os.path.basename(docx_path)}")
        return False
    except Exception as e:
        return convert_with_libreoffice(docx_path, pdf_path)


def convert_with_libreoffice(docx_path: str, pdf_path: str) -> bool:
    """
    Convert using LibreOffice/soffice command line tool.
    """
    try:
        soffice_paths = [
            '/Applications/LibreOffice.app/Contents/MacOS/soffice',  # macOS app
            '/usr/bin/soffice',  # Linux (apt-get install)
            '/usr/local/bin/soffice',  # Homebrew
        ]

        soffice = None
        for path in soffice_paths:
            if os.path.exists(path):
                soffice = path
                break

        # Fallback: check system PATH
        if not soffice:
            soffice = shutil.which('soffice')

        if not soffice:
            return False

        output_dir = os.path.dirname(pdf_path)
        result = subprocess.run(
            [soffice, '--headless', '--convert-to', 'pdf', '--outdir', output_dir, docx_path],
            capture_output=True,
            text=True,
            timeout=30
        )

        expected_pdf = os.path.join(output_dir, os.path.basename(docx_path).replace('.docx', '.pdf'))

        if os.path.exists(expected_pdf):
            if expected_pdf != pdf_path:
                os.rename(expected_pdf, pdf_path)
            return True

        return False

    except:
        return False


def convert_notices_to_pdf(notices_dir: str = None,
                          pdf_dir: str = None) -> Tuple[int, int]:
    """Convert all .docx files in the notices directory to PDF."""
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import GENERATED_NOTICES_DIR, GENERATED_PDF_DIR
    if notices_dir is None:
        notices_dir = str(GENERATED_NOTICES_DIR)
    if pdf_dir is None:
        pdf_dir = str(GENERATED_PDF_DIR)
    os.makedirs(pdf_dir, exist_ok=True)

    docx_files = list(Path(notices_dir).glob('*.docx'))

    if not docx_files:
        print(f"No .docx files found in {notices_dir}/")
        return 0, 0

    print(f"Found {len(docx_files)} .docx files to convert")
    print()

    successful = 0
    failed = 0

    for docx_path in docx_files:
        pdf_filename = docx_path.stem + '.pdf'
        pdf_path = os.path.join(pdf_dir, pdf_filename)

        print(f"Converting: {docx_path.name}")

        if convert_docx_to_pdf_macos(str(docx_path), pdf_path):
            successful += 1
            print(f"  ✓ Created: {pdf_filename}")
        else:
            failed += 1
            print(f"  ✗ Failed: {docx_path.name}")

    return successful, failed


def main():
    """Main execution"""
    print("=" * 70)
    print("PDF CONVERSION UTILITY")
    print("Troubled Loan Notice Agent")
    print("=" * 70)
    print()

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import GENERATED_NOTICES_DIR, GENERATED_PDF_DIR

    if len(sys.argv) > 1:
        notices_dir = sys.argv[1]
    else:
        notices_dir = str(GENERATED_NOTICES_DIR)

    if len(sys.argv) > 2:
        pdf_dir = sys.argv[2]
    else:
        pdf_dir = str(GENERATED_PDF_DIR)

    if not os.path.exists(notices_dir):
        print(f"✗ Directory not found: {notices_dir}")
        print()
        print("Usage: python3 pdf_conversion.py [NOTICES_DIR] [PDF_DIR]")
        sys.exit(1)

    print(f"Input directory:  {notices_dir}/")
    print(f"Output directory: {pdf_dir}/")
    print()

    successful, failed = convert_notices_to_pdf(notices_dir, pdf_dir)

    print()
    print("=" * 70)
    print("CONVERSION COMPLETE")
    print("=" * 70)
    print(f"  Successful: {successful}")
    print(f"  Failed:     {failed}")
    print(f"  Total:      {successful + failed}")
    print()

    if successful > 0:
        print(f"PDF files saved to: {pdf_dir}/")

    if failed > 0:
        print()
        print("NOTE: PDF conversion requires either:")
        print("  1. Microsoft Word installed on macOS")
        print("  2. LibreOffice (brew install --cask libreoffice)")

    print()
    print("=" * 70)

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
