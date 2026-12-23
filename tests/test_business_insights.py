import unittest

import pandas as pd

from dashboard.business_insights import summarize_priorities


class TestBusinessInsights(unittest.TestCase):

    def setUp(self):
        self.orders = pd.DataFrame({
            "order_id": [1, 2, 3],
            "order_status": ["EXPIRED", "PAID", "CREATED"],
            "order_amount": [100, 200, 300],
            "attempts": [2, 2, 0]
        })

        self.payments = pd.DataFrame({
            "order_id": [1, 1, 2, 2],
            "payment_status": [
                "FAILED", "FAILED", "FAILED", "SUCCESS"
            ],
            "failure_reason": [
                "Bank Decline", "Bank Decline",
                "Bank Decline", None
            ]
        })

    def test_unique_unpaid_orders(self):
        result = summarize_priorities(self.orders, self.payments)

        self.assertEqual(result["unpaid_after_failure"], 1)
        self.assertEqual(result["outstanding_value"], 100)
        self.assertEqual(result["top_reason"], "Bank Decline")
        self.assertEqual(result["top_reason_count"], 1)
        self.assertEqual(result["no_attempt"], 1)

    def test_filtered_orders(self):
        result = summarize_priorities(
            self.orders[self.orders["order_id"] == 2],
            self.payments
        )

        self.assertEqual(result["unpaid_after_failure"], 0)
        self.assertIsNone(result["top_reason"])

    def test_empty_payment_history(self):
        result = summarize_priorities(
            self.orders[self.orders["order_id"] == 3],
            self.payments.iloc[0:0]
        )

        self.assertEqual(result["no_attempt"], 1)
        self.assertEqual(result["unpaid_after_failure"], 0)


if __name__ == "__main__":
    unittest.main()
