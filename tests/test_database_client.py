import unittest
import subprocess

from unittest.mock import patch

from dashboard.database_client import (
    DatabaseError,
    query_dataframe,
    execute_sql
)


class TestDatabaseClient(unittest.TestCase):

    @patch("dashboard.database_client.subprocess.run")
    def test_query_result(self, mock_run):

        mock_run.return_value.stdout = "total_orders\n20000\n"

        with patch.dict("os.environ", {
            "PAYLENS_DB_NAME": "test_database"
        }):

            result = query_dataframe(
                "SELECT COUNT(*) FROM orders"
            )

        self.assertEqual(result.iloc[0, 0], 20000)

        command = mock_run.call_args.args[0]

        self.assertIn("test_database", command)
        self.assertEqual(
            mock_run.call_args.kwargs["timeout"], 30
        )

    @patch("dashboard.database_client.subprocess.run")
    def test_parameterized_execution(self, mock_run):

        sql = "SELECT :'order_id'::bigint"

        execute_sql(sql, {"order_id": 1})

        command = mock_run.call_args.args[0]

        self.assertIn("order_id=1", command)
        self.assertEqual(
            mock_run.call_args.kwargs["input"], sql
        )

    @patch("dashboard.database_client.subprocess.run")
    def test_database_errors(self, mock_run):

        errors = [
            FileNotFoundError(),
            subprocess.TimeoutExpired("psql", 30),
            subprocess.CalledProcessError(1, "psql")
        ]

        for error in errors:

            with self.subTest(error=type(error).__name__):

                mock_run.side_effect = error

                with self.assertRaises(DatabaseError):

                    query_dataframe("SELECT 1")

    @patch("dashboard.database_client.subprocess.run")
    def test_empty_database_response(self, mock_run):

        mock_run.return_value.stdout = ""

        with self.assertRaises(DatabaseError):

            query_dataframe("SELECT 1")


if __name__ == "__main__":
    unittest.main()
