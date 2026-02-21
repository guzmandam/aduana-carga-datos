from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
import unittest

import pandas as pd

from exceptions import StructuralValidationError
from validators.structural import validate_columns, validate_nullable, validate_types


class StructuralValidatorTests(unittest.TestCase):
    def test_validate_columns_detects_order_mismatch(self) -> None:
        with self.assertRaises(StructuralValidationError):
            validate_columns("501", ["B", "A"], ["A", "B"])

    def test_validate_types_casts_values(self) -> None:
        table_schema = {
            "columns": [
                {"name": "A", "type": "int"},
                {"name": "B", "type": "decimal"},
                {"name": "C", "type": "date"},
                {"name": "D", "type": "datetime"},
                {"name": "E", "type": "str"},
            ]
        }
        df = pd.DataFrame(
            [
                {
                    "A": "12",
                    "B": "99.50",
                    "C": "2024-12-27",
                    "D": "2024-12-27 20:32:00",
                    "E": 123,
                    "__line_number__": 2,
                }
            ]
        )
        cast_df = validate_types("999", df, table_schema)
        self.assertEqual(12, cast_df.loc[0, "A"])
        self.assertEqual(Decimal("99.50"), cast_df.loc[0, "B"])
        self.assertEqual(date(2024, 12, 27), cast_df.loc[0, "C"])
        self.assertEqual(datetime(2024, 12, 27, 20, 32, 0), cast_df.loc[0, "D"])
        self.assertEqual("123", cast_df.loc[0, "E"])

    def test_validate_nullable_raises_for_missing_required_value(self) -> None:
        table_schema = {
            "columns": [
                {"name": "A", "nullable": False},
                {"name": "B", "nullable": True},
            ]
        }
        df = pd.DataFrame([{"A": None, "B": None, "__line_number__": 7}])
        with self.assertRaises(StructuralValidationError):
            validate_nullable("999", df, table_schema)


if __name__ == "__main__":
    unittest.main()
