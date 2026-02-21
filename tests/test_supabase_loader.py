from __future__ import annotations

import unittest
from unittest.mock import patch

import pandas as pd

from loaders.models import LoadConfig
from loaders.supabase_loader import load_to_supabase


class _FakeTableApi:
    def __init__(self, table_name: str, call_log: list[dict]):
        self.table_name = table_name
        self.call_log = call_log

    def insert(self, batch):
        self.call_log.append({"table": self.table_name, "op": "insert", "size": len(batch)})
        return self

    def upsert(self, batch, on_conflict):
        self.call_log.append(
            {"table": self.table_name, "op": "upsert", "size": len(batch), "on_conflict": on_conflict}
        )
        return self

    def execute(self):
        return {"status": "ok"}


class _FakeSupabaseClient:
    def __init__(self, call_log: list[dict]):
        self.call_log = call_log

    def table(self, table_name: str):
        return _FakeTableApi(table_name, self.call_log)


class SupabaseLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = {
            "tables": {
                "501": {
                    "primary_key": ["Patente", "Pedimento", "SeccionAduanera"],
                    "foreign_keys": [],
                },
                "502": {
                    "primary_key": ["Patente", "Pedimento", "SeccionAduanera", "RfcTransportista"],
                    "foreign_keys": [
                        {
                            "references": {"table": "501"},
                            "column_mapping": [
                                {"child_column": "Patente", "parent_column": "Patente"},
                                {"child_column": "Pedimento", "parent_column": "Pedimento"},
                                {"child_column": "SeccionAduanera", "parent_column": "SeccionAduanera"},
                            ],
                        }
                    ],
                },
            }
        }
        self.data_dict = {
            "501": pd.DataFrame(
                [
                    {"Patente": "3072", "Pedimento": "4003618", "SeccionAduanera": "160"},
                    {"Patente": "3901", "Pedimento": "4001042", "SeccionAduanera": "430"},
                ]
            ),
            "502": pd.DataFrame(
                [
                    {
                        "Patente": "3072",
                        "Pedimento": "4003618",
                        "SeccionAduanera": "160",
                        "RfcTransportista": "AAA010101AAA",
                    }
                ]
            ),
        }

    def test_dry_run_does_not_call_supabase(self) -> None:
        with patch("loaders.supabase_loader.get_supabase_client") as mock_client:
            result = load_to_supabase(
                self.data_dict,
                self.registry,
                LoadConfig(mode="upsert", batch_size=1000, dry_run=True),
            )
            mock_client.assert_not_called()
            self.assertTrue(result.success)
            self.assertEqual(3, result.total_rows_loaded)
            self.assertEqual(["501", "502"], result.load_order)

    def test_upsert_uses_primary_key_on_conflict(self) -> None:
        calls: list[dict] = []
        fake_client = _FakeSupabaseClient(calls)
        with patch("loaders.supabase_loader.get_supabase_client", return_value=fake_client):
            result = load_to_supabase(
                self.data_dict,
                self.registry,
                LoadConfig(mode="upsert", batch_size=1, dry_run=False),
            )
            self.assertTrue(result.success)
            self.assertGreaterEqual(len(calls), 3)
            upsert_calls = [call for call in calls if call["op"] == "upsert" and call["table"] == "asc_501"]
            self.assertTrue(upsert_calls)
            self.assertEqual("Patente,Pedimento,SeccionAduanera", upsert_calls[0]["on_conflict"])

    def test_insert_mode_uses_insert_operation(self) -> None:
        calls: list[dict] = []
        fake_client = _FakeSupabaseClient(calls)
        with patch("loaders.supabase_loader.get_supabase_client", return_value=fake_client):
            result = load_to_supabase(
                self.data_dict,
                self.registry,
                LoadConfig(mode="insert", batch_size=2, dry_run=False),
            )
            self.assertTrue(result.success)
            self.assertTrue(all(call["op"] == "insert" for call in calls))


if __name__ == "__main__":
    unittest.main()
