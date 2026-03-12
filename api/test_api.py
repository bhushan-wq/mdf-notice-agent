#!/usr/bin/env python3
"""
Test script for MDF Troubled Loan Notice Agent API
"""

import requests
import json
from time import sleep

BASE_URL = "http://localhost:8080"


def print_response(title, response):
    """Pretty print API response"""
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)
    print(f"Status Code: {response.status_code}")
    print(f"Response:")
    print(json.dumps(response.json(), indent=2))
    print()


def test_health():
    """Test health check endpoint"""
    response = requests.get(f"{BASE_URL}/api/health")
    print_response("HEALTH CHECK", response)
    return response.status_code == 200


def test_review_queue():
    """Test review queue generation"""
    payload = {
        "csv_filename": "MDF Troubled Loan Schedule_1.csv"
    }

    response = requests.post(
        f"{BASE_URL}/api/review-queue",
        json=payload
    )
    print_response("CREATE REVIEW QUEUE", response)

    if response.status_code == 200:
        data = response.json()
        print(f"✓ Batch ID: {data['batch_id']}")
        print(f"✓ Records processed: {data['records_processed']}")
        print(f"✓ Records flagged: {data['records_flagged']}")
        print(f"✓ Spreadsheet: {data['spreadsheet_url']}")

    return response.status_code == 200


def test_create_drafts_dry_run():
    """Test draft creation in dry-run mode"""
    payload = {
        "source_csv": "MDF Troubled Loan Schedule_1.csv",
        "dry_run": True
    }

    response = requests.post(
        f"{BASE_URL}/api/create-drafts",
        json=payload
    )
    print_response("CREATE DRAFTS (DRY RUN)", response)

    if response.status_code == 200:
        data = response.json()
        print(f"✓ Approved records: {data['approved_records']}")
        print(f"✓ Message: {data['message']}")

    return response.status_code == 200


def test_create_drafts():
    """Test draft creation in production mode"""
    payload = {
        "source_csv": "MDF Troubled Loan Schedule_1.csv",
        "dry_run": False
    }

    response = requests.post(
        f"{BASE_URL}/api/create-drafts",
        json=payload
    )
    print_response("CREATE DRAFTS (PRODUCTION)", response)

    if response.status_code == 200:
        data = response.json()
        print(f"✓ Approved records: {data['approved_records']}")
        print(f"✓ Successfully processed: {data['successfully_processed']}")
        print(f"✓ Documents created: {data['documents_created']}")
        print(f"✓ PDFs created: {data['pdfs_created']}")
        print(f"✓ Drafts created: {data['drafts_created']}")
        print(f"✓ Failed: {data['failed']}")

    return response.status_code == 200


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("MDF TROUBLED LOAN NOTICE AGENT API - TEST SUITE")
    print("=" * 70)
    print(f"\nTesting API at: {BASE_URL}")
    print()

    tests = [
        ("Health Check", test_health),
        ("Review Queue Generation", test_review_queue),
        ("Create Drafts (Dry Run)", test_create_drafts_dry_run),
    ]

    results = []

    for name, test_func in tests:
        print(f"\n▶ Running: {name}")
        try:
            success = test_func()
            results.append((name, success))
            if success:
                print(f"✓ {name} PASSED")
            else:
                print(f"✗ {name} FAILED")
        except requests.exceptions.ConnectionError:
            print(f"✗ {name} FAILED - Cannot connect to API")
            print(f"  Make sure the API is running at {BASE_URL}")
            results.append((name, False))
            break
        except Exception as e:
            print(f"✗ {name} FAILED - {str(e)}")
            results.append((name, False))

        sleep(1)  # Brief pause between tests

    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}  {name}")

    print()
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 70)

    return passed == total


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
