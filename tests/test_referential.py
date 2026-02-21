from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from exceptions import ReferentialIntegrityError
from parsers import parse_asc_directory
from reports.referential_report import (
    write_referential_report_html,
    write_referential_report_json,
)
from validators import validate_foreign_keys


class ReferentialValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.example_dir = Path("data/example")
        cls.data_dict = parse_asc_directory(cls.example_dir, mode="strict")

    def test_strict_passes_for_example_dataset(self) -> None:
        report = validate_foreign_keys(self.data_dict, strict=True)
        self.assertEqual(0, report.total_violations)

    def test_permissive_reports_orphans(self) -> None:
        mutated = {key: value.copy() for key, value in self.data_dict.items()}
        mutated["502"].loc[0, "Patente"] = "XXXX"

        report = validate_foreign_keys(mutated, strict=False)
        self.assertGreater(report.total_violations, 0)
        self.assertIn("502", report.violations_by_table)

    def test_strict_raises_for_orphans(self) -> None:
        mutated = {key: value.copy() for key, value in self.data_dict.items()}
        mutated["553"].loc[0, "SecuenciaFraccion"] = 999999

        with self.assertRaises(ReferentialIntegrityError):
            validate_foreign_keys(mutated, strict=True)

    def test_missing_parent_table_is_reported(self) -> None:
        mutated = {key: value.copy() for key, value in self.data_dict.items()}
        mutated.pop("551")

        report = validate_foreign_keys(mutated, strict=False)
        reasons = {violation.reason for violation in report.violations}
        self.assertIn("missing_parent_table", reasons)

    def test_report_writers(self) -> None:
        mutated = {key: value.copy() for key, value in self.data_dict.items()}
        mutated["702"].loc[0, "Pedimento"] = "9999999"
        report = validate_foreign_keys(mutated, strict=False)

        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "validation_report_referential.json"
            html_path = Path(tmp_dir) / "validation_report_referential.html"
            write_referential_report_json(report, json_path)
            write_referential_report_html(report, html_path)
            self.assertTrue(json_path.exists())
            self.assertTrue(html_path.exists())
            self.assertGreater(json_path.stat().st_size, 0)
            self.assertGreater(html_path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
