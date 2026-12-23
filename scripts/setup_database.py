import argparse
import os
import re
import subprocess
import sys
import tempfile

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

MIGRATIONS = [
    "schema.sql",
    "002_orders.sql",
    "003_payment_attempts.sql",
    "004_agent_events.sql",
    "005_agent_metrics.sql",
    "006_agent_analytics.sql",
    "007_data_quality.sql"
]


def run(command, **kwargs):

    env = os.environ.copy()
    env.setdefault("PGCONNECT_TIMEOUT", "5")

    return subprocess.run(
        command,
        check=True,
        text=True,
        env=env,
        **kwargs
    )


def setup(database):

    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", database):
        raise ValueError("Invalid database name")

    psql = [
        "psql", "-X", "-w",
        "-d", database,
        "-v", "ON_ERROR_STOP=1"
    ]

    print(f"Creating database: {database}", flush=True)

    # Fails safely if the database already exists.
    run(["createdb", "-w", database])

    try:

        for migration in MIGRATIONS:

            run(
                psql + [
                    "-f",
                    str(ROOT / "database" / migration)
                ]
            )

        with tempfile.TemporaryDirectory(
            prefix="paylens-"
        ) as directory:

            work = Path(directory)
            (work / "data").mkdir()

            def generate(filename):

                run(
                    [
                        sys.executable,
                        str(ROOT / "scripts" / filename)
                    ],
                    cwd=work
                )

            def import_csv(table, columns):

                command = (
                    f"\\copy {table} ({columns}) "
                    f"FROM 'data/{table}.csv' "
                    "WITH CSV HEADER"
                )

                run(
                    psql + ["-c", command],
                    cwd=work
                )

            def export_csv(filename, query):

                path = work / "data" / filename

                with path.open("w", encoding="utf-8") as file:

                    run(
                        psql + ["--csv", "-c", query],
                        stdout=file
                    )

            generate("generate_merchants.py")

            import_csv(
                "merchants",
                "merchant_name, industry, registered_at"
            )

            export_csv(
                "merchant_reference.csv",
                """
                SELECT merchant_id, industry, registered_at
                FROM merchants
                ORDER BY merchant_id
                """
            )

            generate("generate_orders.py")

            import_csv(
                "orders",
                "merchant_id, order_amount, order_status, created_at"
            )

            export_csv(
                "order_reference.csv",
                """
                SELECT order_id, order_status, created_at
                FROM orders
                ORDER BY order_id
                """
            )

            generate("generate_payments.py")

            import_csv(
                "payment_attempts",
                "order_id, attempt_number, payment_method, "
                "payment_status, failure_reason, attempted_at, "
                "completed_at"
            )

        counts = run(
            psql + [
                "-At", "-F", ",", "-c",
                """
                SELECT
                    (SELECT COUNT(*) FROM merchants),
                    (SELECT COUNT(*) FROM orders),
                    (SELECT COUNT(*) FROM payment_attempts)
                """
            ],
            capture_output=True
        ).stdout.strip().split(",")

        merchants, orders, attempts = map(int, counts)

        if merchants != 500 or orders != 20000 or attempts <= 0:
            raise RuntimeError("Unexpected dataset counts")

        failures = run(
            psql + [
                "-At", "-c",
                """
                SELECT COUNT(*)
                FROM data_quality_checks
                WHERE status = 'FAIL'
                """
            ],
            capture_output=True
        ).stdout.strip()

        if failures != "0":
            raise RuntimeError("Data quality validation failed")

        print("\nSetup completed successfully.")
        print(f"Merchants: {merchants}")
        print(f"Orders: {orders}")
        print(f"Payment attempts: {attempts}")
        print("Failed data quality checks: 0")

        run(
            psql + [
                "-c",
                """
                SELECT status, COUNT(*)
                FROM data_quality_checks
                GROUP BY status
                """
            ]
        )

    except (Exception, KeyboardInterrupt):

        print(
            "Setup failed. Removing the newly created database.",
            file=sys.stderr
        )

        subprocess.run(["dropdb", "-w", database])

        raise


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Initialize a fresh PayLens demo database"
    )

    parser.add_argument(
        "--database",
        default="paylens_analytics"
    )

    args = parser.parse_args()

    setup(args.database)
