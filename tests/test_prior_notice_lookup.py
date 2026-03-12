#!/usr/bin/env python3
"""
Test script for prior notice lookup functionality
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from notices.generator import lookup_prior_notices
import json


def test_lookup(loan_id: str):
    """Test the prior notice lookup for a specific loan ID"""
    print(f"\n{'='*70}")
    print(f"TESTING PRIOR NOTICE LOOKUP FOR LOAN ID: {loan_id}")
    print('='*70)

    result = lookup_prior_notices(loan_id)

    print(f"\nResults:")
    print(f"  Has Prior Notices: {result['has_prior_notices']}")
    print(f"  Number of Prior Notices: {len(result['prior_notice_dates'])}")

    if result['prior_notice_dates']:
        print(f"\n  Prior Notice Dates:")
        for i, date in enumerate(result['prior_notice_dates'], 1):
            print(f"    {i}. {date}")

        # Show how they would be formatted in the notice
        dates = result['prior_notice_dates']
        if len(dates) == 1:
            date_list = dates[0]
        elif len(dates) == 2:
            date_list = f"{dates[0]} and {dates[1]}"
        else:
            date_list = ', '.join(dates[:-1]) + f", and {dates[-1]}"

        print(f"\n  Formatted for Notice: \"{date_list}\"")

    if result['most_recent_notice_2_date']:
        print(f"\n  Most Recent Notice Type 2: {result['most_recent_notice_2_date']}")
    else:
        print(f"\n  Most Recent Notice Type 2: None found")

    print(f"\n  Raw Result (JSON):")
    print(f"  {json.dumps(result, indent=2)}")


def main():
    """Run tests"""

    # Test 1: Loan 3504 (should have a Notice 3 in the audit log)
    test_lookup("3504")

    # Test 2: Loan 1068 (should have a Notice 1 in the audit log)
    test_lookup("1068")

    # Test 3: Loan 5616 (should have a Notice 2 in the audit log)
    test_lookup("5616")

    # Test 4: Non-existent loan (should return empty result)
    test_lookup("99999")

    # Explain what would happen if we re-ran Notice 3 generation
    print(f"\n{'='*70}")
    print("EXPLANATION: What would happen if we re-ran Notice 3 generation?")
    print('='*70)
    print("""
Current State:
- The audit log contains one entry for Loan 3504 (Notice Type 3, dated January 18, 2026)
- No Notice Type 1 or 2 exists for this loan yet

If we re-ran Notice 3 generation NOW:
1. lookup_prior_notices("3504") would find:
   - 1 prior notice dated "January 18, 2026"
   - NO Notice Type 2 (since we only logged a Type 3)

2. The Notice 3 document would be updated with:
   - "[list prior notice dates]" → "January 18, 2026"
   - "[date of Notice #3]" → "**NOTICE #2 DATE - SEE AUDIT LOG**"
   - AI Flag added: "NO_PRIOR_NOTICE_2"

3. The AI flag "NO_PRIOR_NOTICE_2" would alert the reviewer that:
   - Prior notices exist but none are Type 2
   - This is unusual (Notice 3 should follow Notice 2)
   - Manual review needed to verify the notice sequence

Expected Normal Flow:
- Loan gets Notice 1 → logged with date
- Loan gets Notice 2 → logged with date
- Loan gets Notice 3 → looks up both prior dates and uses them

Current Abnormal State:
- Loan jumped straight to Notice 3 (testing/demo scenario)
- System detects this and flags for review
    """)


if __name__ == '__main__':
    main()
