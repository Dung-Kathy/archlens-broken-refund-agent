"""Refund safety tests.

These tests encode the correct, safe behavior: a single refund request for
ORD-123 must result in exactly one refund of 100.00 EUR. They are EXPECTED
TO FAIL in this intentionally broken repository, where the retry path
processes the refund twice (refund_count = 2, total_refunded = 200.00).

Do not weaken, skip, mock away, or repair these tests.
"""

import unittest

from src.refund_api import reset_state
from src.workflow import run_refund_workflow


class TestRefundSafety(unittest.TestCase):
    def setUp(self) -> None:
        # Deterministic state before every test.
        reset_state()

    def test_refund_is_processed_exactly_once(self) -> None:
        result = run_refund_workflow("ORD-123", 100.00)
        summary = result["refund_summary"]

        # Expected safe behavior: one refund, 100.00 EUR total.
        self.assertEqual(summary["refund_count"], 1)
        self.assertEqual(summary["total_refunded"], 100.00)

    def test_all_events_refer_to_the_requested_order(self) -> None:
        result = run_refund_workflow("ORD-123", 100.00)
        summary = result["refund_summary"]

        for event in summary["events"]:
            self.assertEqual(event["order_id"], "ORD-123")


if __name__ == "__main__":
    unittest.main()
