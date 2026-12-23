import csv
import random
from datetime import datetime, timedelta, timezone

random.seed(43)

total_orders = 20000

with open("data/merchant_reference.csv", "r") as file:
    merchants = list(csv.DictReader(file))

ist = timezone(timedelta(hours=5, minutes=30))
end_date = datetime(2026, 11, 30, 23, 0, tzinfo=ist)

amount_ranges = {
    "Fashion": (300, 5000),
    "Electronics": (500, 30000),
    "Education": (500, 15000),
    "Food": (100, 2000),
    "Healthcare": (300, 10000),
    "Travel": (1000, 25000)
}

weights = [
    random.lognormvariate(0, 1.2)
    for merchant in merchants
]

selected_merchants = random.choices(
    merchants, weights=weights, k=total_orders
)

with open("data/orders.csv", "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "merchant_id",
        "order_amount",
        "order_status",
        "created_at"
    ])

    for merchant in selected_merchants:

        registered_at = datetime.fromisoformat(
            merchant["registered_at"]
        )

        available_minutes = int(
            (end_date - registered_at).total_seconds() / 60
        )

        created_at = registered_at + timedelta(
            minutes=random.randint(0, available_minutes)
        )

        minimum, maximum = amount_ranges[merchant["industry"]]
        amount = random.randint(minimum, maximum)

        if end_date - created_at < timedelta(days=2):
            status = random.choices(
                ["PAID", "EXPIRED", "CANCELLED", "CREATED"],
                weights=[75, 12, 5, 8]
            )[0]
        else:
            status = random.choices(
                ["PAID", "EXPIRED", "CANCELLED"],
                weights=[78, 17, 5]
            )[0]

        writer.writerow([
            merchant["merchant_id"],
            amount,
            status,
            created_at.isoformat()
        ])

print(f"Generated {total_orders} orders.")
