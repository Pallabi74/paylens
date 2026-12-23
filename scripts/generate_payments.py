import csv
import random
from datetime import datetime, timedelta

random.seed(44)

methods = ["UPI", "CARD", "NET_BANKING", "WALLET"]

failure_reasons = {
    "UPI": ["Bank Timeout", "Invalid UPI PIN", "Bank Decline"],
    "CARD": ["Insufficient Funds", "Authentication Failed", "Bank Decline"],
    "NET_BANKING": ["Session Expired", "Bank Timeout"],
    "WALLET": ["Insufficient Balance", "Service Unavailable"]
}

with open("data/order_reference.csv", "r") as file:
    orders = list(csv.DictReader(file))

total_attempts = 0

with open("data/payment_attempts.csv", "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "order_id",
        "attempt_number",
        "payment_method",
        "payment_status",
        "failure_reason",
        "attempted_at",
        "completed_at"
    ])

    for order in orders:

        status = order["order_status"]

        created_at = datetime.fromisoformat(
            order["created_at"]
        )

        if status == "PAID":
            failures = random.choices(
                [0, 1, 2], weights=[80, 17, 3]
            )[0]

            attempts = ["FAILED"] * failures + ["SUCCESS"]

        elif status == "EXPIRED":
            failures = random.choices(
                [0, 1, 2, 3], weights=[10, 60, 25, 5]
            )[0]

            attempts = ["FAILED"] * failures

        elif status == "CANCELLED":
            attempts = (
                ["USER_DROPPED"]
                if random.random() < 0.75 else []
            )

        else:
            attempts = (
                ["PENDING"]
                if random.random() < 0.60 else []
            )

        attempted_at = created_at

        for number, payment_status in enumerate(attempts, start=1):

            method = random.choices(
                methods, weights=[55, 30, 10, 5]
            )[0]

            attempted_at += timedelta(
                minutes=random.randint(1, 5)
            )

            failure_reason = ""
            completed_at = None

            if payment_status == "FAILED":
                failure_reason = random.choice(
                    failure_reasons[method]
                )

            if payment_status != "PENDING":
                completed_at = attempted_at + timedelta(
                    seconds=random.randint(10, 80)
                )

            writer.writerow([
                order["order_id"],
                number,
                method,
                payment_status,
                failure_reason,
                attempted_at.isoformat(),
                completed_at.isoformat() if completed_at else ""
            ])

            if completed_at:
                attempted_at = completed_at

            total_attempts += 1

print(f"Generated {total_attempts} payment attempts.")
