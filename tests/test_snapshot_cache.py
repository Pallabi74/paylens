import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "dashboard")
)

from snapshot_cache import load_snapshot, clear_snapshot


class TestSnapshotCache(unittest.TestCase):

    def setUp(self):
        clear_snapshot()

    def tearDown(self):
        clear_snapshot()

    @patch("snapshot_cache.query_dataframe")
    def test_cache_reuses_query(self, query):
        query.return_value = pd.DataFrame({"value": [1]})

        load_snapshot("SELECT 1")
        load_snapshot("SELECT 1")

        self.assertEqual(query.call_count, 1)

    @patch("snapshot_cache.query_dataframe")
    def test_manual_refresh(self, query):
        query.return_value = pd.DataFrame({"value": [1]})

        load_snapshot("SELECT 1")
        clear_snapshot()
        load_snapshot("SELECT 1")

        self.assertEqual(query.call_count, 2)

    @patch("snapshot_cache.query_dataframe")
    def test_cached_data_isolated(self, query):
        query.return_value = pd.DataFrame({"value": [1]})

        first = load_snapshot("SELECT 1")
        first.loc[0, "value"] = 99

        second = load_snapshot("SELECT 1")

        self.assertEqual(second.loc[0, "value"], 1)

    @patch("snapshot_cache.query_dataframe")
    def test_database_scope_isolation(self, query):
        query.return_value = pd.DataFrame({"value": [1]})

        with patch.dict(os.environ, {"PAYLENS_DB_NAME": "test_a"}):
            load_snapshot("SELECT 1")

        with patch.dict(os.environ, {"PAYLENS_DB_NAME": "test_b"}):
            load_snapshot("SELECT 1")

        self.assertEqual(query.call_count, 2)


if __name__ == "__main__":
    unittest.main()
