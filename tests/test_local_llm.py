import json
import unittest

from unittest.mock import patch
from urllib.error import URLError

from dashboard.local_llm import (
    explain_payment,
    MODEL_NAME
)


class TestLocalLLM(unittest.TestCase):

    def setUp(self):

        self.facts = {
            "order_id": 1,
            "order_status": "PAID"
        }

        self.diagnosis = "Do not initiate another payment."

    @patch("dashboard.local_llm.urlopen")
    def test_valid_response(self, mock_urlopen):

        response = {
            "message": {
                "content": "The order is recorded as paid."
            }
        }

        mock_urlopen.return_value.__enter__.return_value.read.return_value = (
            json.dumps(response).encode()
        )

        result = explain_payment(
            self.facts, self.diagnosis
        )

        self.assertEqual(result["model"], MODEL_NAME)
        self.assertIn("recorded as paid", result["explanation"])
        self.assertGreaterEqual(result["latency_ms"], 0)

        request = mock_urlopen.call_args.args[0]
        payload = json.loads(request.data)

        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(payload["model"], MODEL_NAME)
        self.assertFalse(payload["stream"])

    @patch("dashboard.local_llm.urlopen")
    def test_server_unavailable(self, mock_urlopen):

        mock_urlopen.side_effect = URLError(
            "Connection refused"
        )

        with self.assertRaises(RuntimeError):

            explain_payment(self.facts, self.diagnosis)

    @patch("dashboard.local_llm.urlopen")
    def test_timeout(self, mock_urlopen):

        mock_urlopen.side_effect = TimeoutError()

        with self.assertRaises(RuntimeError):

            explain_payment(self.facts, self.diagnosis)

    @patch("dashboard.local_llm.urlopen")
    def test_invalid_json(self, mock_urlopen):

        mock_urlopen.return_value.__enter__.return_value.read.return_value = (
            b"invalid json"
        )

        with self.assertRaises(RuntimeError):

            explain_payment(self.facts, self.diagnosis)

    @patch("dashboard.local_llm.urlopen")
    def test_empty_response(self, mock_urlopen):

        mock_urlopen.return_value.__enter__.return_value.read.return_value = (
            b'{"message": {"content": ""}}'
        )

        with self.assertRaises(RuntimeError):

            explain_payment(self.facts, self.diagnosis)

    @patch("dashboard.local_llm.urlopen")
    def test_invalid_response_structure(self, mock_urlopen):

        responses = [
            [],
            {},
            {"message": None},
            {"message": {"content": None}},
            {"message": {"content": 123}}
        ]

        for response in responses:

            with self.subTest(response=response):

                mock_urlopen.return_value.__enter__.return_value.read.return_value = (
                    json.dumps(response).encode()
                )

                with self.assertRaises(RuntimeError):

                    explain_payment(
                        self.facts, self.diagnosis
                    )


if __name__ == "__main__":
    unittest.main()
