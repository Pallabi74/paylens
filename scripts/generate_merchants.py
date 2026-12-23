import csv
import random
from datetime import datetime, timedelta, timezone

random.seed(42)

industries = [
    "Fashion",
    "Electronics",
    "Education",
    "Food",
    "Healthcare",
    "Travel"
]

total_merchants = 500

ist = timezone(timedelta(hours=5, minutes=30))
start_date = datetime(2026, 7, 1, tzinfo=ist)

with open("data/merchants.csv", "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "merchant_name",
        "industry",
        "registered_at"
    ])

    for i in range(1, total_merchants + 1):

        industry = random.choice(industries)

        merchant_name = f"{industry} Merchant {i:04d}"

        registered_at = start_date + timedelta(
            days=random.randint(0, 121)
        )

        writer.writerow([
            merchant_name,
            industry,
            registered_at.isoformat()
        ])

print(f"Generated {total_merchants} merchants.")
