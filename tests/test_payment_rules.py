import unittest

import pandas as pd

from dashboard.payment_rules import diagnose_payment


def make_history(attempts):

    return pd.DataFrame(
        [
            {
                "attempt_number": number,
                "payment_status": status,
                "failure_reason": reason
            }
            for number, status, reason in attempts
        ],
        columns=[
            "attempt_number",
            "payment_status",
            "failure_reason"
        ]
    )


class TestPaymentDiagnosis(unittest.TestCase):

    def diagnose(self, status, attempts):

        return diagnose_payment(
            {"order_status": status},
            make_history(attempts)
        ).lower()

    def test_successful_payment(self):

        result = self.diagnose(
            "PAID", [(1, "SUCCESS", None)]
        )

        self.assertIn("successful attempts recorded: 1", result)
        self.assertIn("duplicate-charge risk", result)
        self.assertIn("do not initiate another payment", result)

    def test_payment_recovery(self):

        result = self.diagnose(
            "PAID",
            [
                (1, "FAILED", "Bank Decline"),
                (2, "SUCCESS", None)
            ]
        )

        self.assertIn("followed a failed attempt", result)
        self.assertIn("bank decline", result)

    def test_pending_payment(self):

        result = self.diagnose(
            "CREATED", [(1, "PENDING", None)]
        )

        self.assertIn("pending attempts: 1", result)
        self.assertIn("do not initiate another payment", result)

    def test_order_payment_mismatch(self):

        result = self.diagnose(
            "CREATED", [(1, "SUCCESS", None)]
        )

        self.assertIn("not marked as paid", result)
        self.assertIn("reconcile", result)

    def test_paid_order_missing_history(self):

        result = self.diagnose("PAID", [])

        self.assertIn("reconciliation", result)
        self.assertIn("do not initiate another payment", result)

    def test_paid_order_without_success(self):

        result = self.diagnose(
            "PAID", [(1, "FAILED", "Bank Decline")]
        )

        self.assertIn("no recorded successful attempt", result)
        self.assertIn("reconcile", result)

    def test_multiple_successful_attempts(self):

        result = self.diagnose(
            "PAID",
            [
                (1, "SUCCESS", None),
                (2, "SUCCESS", None)
            ]
        )

        self.assertIn("multiple successful attempts", result)
        self.assertIn("reconciliation", result)

    def test_missing_failure_reason(self):

        result = self.diagnose(
            "EXPIRED", [(1, "FAILED", None)]
        )

        self.assertIn("reason unavailable", result)

    def test_customer_abandonment(self):

        result = self.diagnose(
            "EXPIRED", [(1, "USER_DROPPED", None)]
        )

        self.assertIn("customer-dropped attempts: 1", result)

    def test_cancelled_order(self):

        result = self.diagnose(
            "CANCELLED", [(1, "FAILED", "Bank Timeout")]
        )

        self.assertIn("order status: cancelled", result)
        self.assertIn("verify eligibility", result)


if __name__ == "__main__":
    unittest.main()
