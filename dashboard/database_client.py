import os
import subprocess
from io import StringIO

import pandas as pd


class DatabaseError(RuntimeError):
    pass


def public_demo():
    return os.getenv(
        "PAYLENS_PUBLIC_DEMO", "0"
    ).strip().lower() in ("1", "true", "yes")


def run_psql(arguments, sql_input=None):

    database_name = os.getenv(
        "PAYLENS_DB_NAME",
        "paylens_analytics"
    )

    env = os.environ.copy()
    env.setdefault("PGCONNECT_TIMEOUT", "5")

    command = [
        "psql",
        "-X",
        "-w",
        "-d", database_name,
        "-v", "ON_ERROR_STOP=1"
    ] + arguments

    try:

        return subprocess.run(
            command,
            input=sql_input,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
            env=env
        )

    except FileNotFoundError as error:

        raise DatabaseError(
            "PostgreSQL client was not found. Check the installation."
        ) from error

    except subprocess.TimeoutExpired as error:

        raise DatabaseError(
            "Database request timed out."
        ) from error

    except subprocess.CalledProcessError as error:

        raise DatabaseError(
            "Database request failed. Check the database "
            "connection and schema."
        ) from error


def query_dataframe(sql):

    result = run_psql(["--csv", "-c", sql])

    try:

        return pd.read_csv(StringIO(result.stdout))

    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:

        raise DatabaseError(
            "The database returned an unreadable result."
        ) from error


def execute_sql(sql, variables):

    if public_demo():
        raise DatabaseError(
            "Database writes are disabled in public demo mode."
        )


    arguments = []

    for key, value in variables.items():

        arguments.extend([
            "-v", f"{key}={value}"
        ])

    run_psql(arguments, sql_input=sql)
