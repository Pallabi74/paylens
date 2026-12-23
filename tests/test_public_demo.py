import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "dashboard")
)

from database_client import (
    public_demo,
    execute_sql,
    DatabaseError
)

from assistant import show_assistant


class TestPublicDemo(unittest.TestCase):

    def test_local_mode(self):
        with patch.dict(os.environ, {"PAYLENS_PUBLIC_DEMO": "0"}):
            self.assertFalse(public_demo())

    @patch("database_client.run_psql")
    def test_public_demo_blocks_writes(self, run_psql):
        with patch.dict(os.environ, {"PAYLENS_PUBLIC_DEMO": "1"}):
            with self.assertRaises(DatabaseError):
                execute_sql("INSERT INTO agent_events DEFAULT VALUES", {})

        run_psql.assert_not_called()

    @patch("assistant.show_public_assistant")
    def test_public_assistant(self, public_assistant):
        with patch.dict(os.environ, {"PAYLENS_PUBLIC_DEMO": "1"}):
            show_assistant(None, None, None)

        public_assistant.assert_called_once_with(None, None)


if __name__ == "__main__":
    unittest.main()
