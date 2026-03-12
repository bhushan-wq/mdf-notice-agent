#!/usr/bin/env python3
"""
Reset Environment for Demo - Clean Slate Script
Removes all generated files to prepare for a fresh pipeline run
"""

import os
import sys
import shutil
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config


def reset_environment():
    """Clean up all generated files for a fresh demo"""

    print("="*70)
    print("RESET ENVIRONMENT FOR DEMO")
    print("="*70)
    print("\nThis will delete:")
    print(f"  • All files in {config.GENERATED_NOTICES_DIR}/")
    print(f"  • All files in {config.GENERATED_PDF_DIR}/")
    print(f"  • All files in {config.TEST_OUTPUT_DIR}/")
    print(f"  • {config.REVIEW_QUEUE_CSV}")
    print(f"  • {config.AUDIT_LOG_CSV}")
    print("\nTemplate files and source CSV files will be preserved.")

    # Ask for confirmation
    response = input("\nProceed with reset? (yes/no): ").strip().lower()

    if response not in ['yes', 'y']:
        print("\n❌ Reset cancelled.")
        return

    print("\n" + "─"*70)
    print("Starting cleanup...")
    print("─"*70)

    deleted_count = 0

    # 1. Delete all files in Generated_Notices/
    notices_dir = config.GENERATED_NOTICES_DIR
    if notices_dir.exists() and notices_dir.is_dir():
        files = list(notices_dir.glob('*.docx'))
        if files:
            print(f"\n📁 {notices_dir}/")
            for file in files:
                try:
                    file.unlink()
                    deleted_count += 1
                    print(f"   ✓ Deleted: {file.name}")
                except Exception as e:
                    print(f"   ✗ Failed to delete {file.name}: {e}")
            print(f"   Total: {len(files)} files deleted")
        else:
            print(f"\n📁 {notices_dir}/ - already empty")
    else:
        print(f"\n📁 {notices_dir}/ - folder does not exist")

    # 2. Delete all files in Generated_Notices_PDF/
    pdf_dir = config.GENERATED_PDF_DIR
    if pdf_dir.exists() and pdf_dir.is_dir():
        files = list(pdf_dir.glob('*.pdf'))
        if files:
            print(f"\n📁 {pdf_dir}/")
            for file in files:
                try:
                    file.unlink()
                    deleted_count += 1
                    print(f"   ✓ Deleted: {file.name}")
                except Exception as e:
                    print(f"   ✗ Failed to delete {file.name}: {e}")
            print(f"   Total: {len(files)} files deleted")
        else:
            print(f"\n📁 {pdf_dir}/ - already empty")
    else:
        print(f"\n📁 {pdf_dir}/ - folder does not exist")

    # 3. Delete all files in Test_Output/
    test_dir = config.TEST_OUTPUT_DIR
    if test_dir.exists() and test_dir.is_dir():
        files = list(test_dir.glob('*'))
        if files:
            print(f"\n📁 {test_dir}/")
            for file in files:
                try:
                    file.unlink()
                    deleted_count += 1
                    print(f"   ✓ Deleted: {file.name}")
                except Exception as e:
                    print(f"   ✗ Failed to delete {file.name}: {e}")
            print(f"   Total: {len(files)} files deleted")
        else:
            print(f"\n📁 {test_dir}/ - already empty")
    else:
        print(f"\n📁 {test_dir}/ - folder does not exist")

    # 4. Delete Review_Queue_Output.csv
    review_queue = config.REVIEW_QUEUE_CSV
    if review_queue.exists():
        try:
            review_queue.unlink()
            deleted_count += 1
            print(f"\n📄 {review_queue}")
            print(f"   ✓ Deleted")
        except Exception as e:
            print(f"\n📄 {review_queue}")
            print(f"   ✗ Failed to delete: {e}")
    else:
        print(f"\n📄 {review_queue} - does not exist")

    # 5. Delete Notice_Audit_Log.csv
    audit_log = config.AUDIT_LOG_CSV
    if audit_log.exists():
        try:
            audit_log.unlink()
            deleted_count += 1
            print(f"\n📄 {audit_log}")
            print(f"   ✓ Deleted")
        except Exception as e:
            print(f"\n📄 {audit_log}")
            print(f"   ✗ Failed to delete: {e}")
    else:
        print(f"\n📄 {audit_log} - does not exist")

    # Summary
    print("\n" + "="*70)
    print("✅ ENVIRONMENT RESET COMPLETE")
    print("="*70)
    print(f"\nTotal items deleted: {deleted_count}")
    print("\nYou can now run the pipeline with a fresh CSV file:")
    print("  python3 run_notice_agent.py \"Your_CSV_File.csv\"")
    print("\n" + "="*70)


def main():
    """Main execution"""
    try:
        reset_environment()
    except KeyboardInterrupt:
        print("\n\n❌ Reset cancelled by user.")
    except Exception as e:
        print(f"\n❌ Error during reset: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
