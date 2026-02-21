from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import pandas as pd

from exceptions import BusinessValidationError
from parsers import parse_asc_directory
from reports.business_report import write_business_report_html, write_business_report_json
from validators import validate_business_rules


class BusinessValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.example_dir = Path("data/example")
        cls.data_dict = parse_asc_directory(cls.example_dir, mode="strict")

    def test_validate_business_rules_returns_report(self) -> None:
        report = validate_business_rules("501", self.data_dict["501"].copy(), strict=False)
        self.assertEqual("business", report.phase)
        self.assertGreaterEqual(report.total_violations, 0)

    def test_strict_raises_when_error_exists(self) -> None:
        df = self.data_dict["551"].copy()
        df.loc[0, "ValorDolares"] = -1
        with self.assertRaises(BusinessValidationError):
            validate_business_rules("551", df, strict=True)

    def test_duplicates_505_report_warning(self) -> None:
        df = self.data_dict["505"].copy()
        duplicate_row = df.iloc[[0]].copy()
        df = pd.concat([df, duplicate_row], ignore_index=True)
        report = validate_business_rules("505", df, strict=False)
        self.assertGreaterEqual(report.warning_count, 1)
        self.assertTrue(any(getattr(v, "rule_name", "") == "duplicates_505_factura" for v in report.violations))

    def test_normalization_changes_known_values(self) -> None:
        df = self.data_dict["501"].copy()
        df.loc[0, "NombreContribuyente"] = "PELIKAN MEXICO S.A DE C.V"
        df.loc[0, "EntidadFedContribuyente"] = "PU"
        report = validate_business_rules("501", df, strict=False)
        self.assertEqual("PELIKAN MEXICO, S.A. DE C.V.", df.loc[0, "NombreContribuyente"])
        self.assertTrue(pd.isna(df.loc[0, "EntidadFedContribuyente"]))
        self.assertTrue(any(getattr(v, "rule_name", "") == "normalize_contribuyente_name" for v in report.violations))

    def test_business_report_writers(self) -> None:
        df = self.data_dict["551"].copy()
        df.loc[0, "ValorDolares"] = -10
        report = validate_business_rules("551", df, strict=False)
        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "validation_report_business.json"
            html_path = Path(tmp_dir) / "validation_report_business.html"
            write_business_report_json(report, json_path)
            write_business_report_html(report, html_path)
            self.assertTrue(json_path.exists())
            self.assertTrue(html_path.exists())
            self.assertGreater(json_path.stat().st_size, 0)
            self.assertGreater(html_path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
