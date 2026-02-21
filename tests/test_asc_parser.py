from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from exceptions import StructuralValidationError
from parsers import parse_asc_directory, parse_asc_file


class AscParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.example_dir = Path("data/example")

    def test_parse_single_file(self) -> None:
        df = parse_asc_file("501", self.example_dir / "501.asc")
        self.assertGreater(len(df), 0)
        self.assertIn("Patente", df.columns)
        self.assertIn("FechaPagoReal", df.columns)

    def test_parse_all_example_files(self) -> None:
        parsed = parse_asc_directory(self.example_dir, mode="strict")
        self.assertEqual(23, len(parsed))
        self.assertIn("508", parsed)
        self.assertEqual(0, len(parsed["508"]))
        self.assertIn("702", parsed)

    def test_header_mismatch_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = Path(tmp_dir) / "501.asc"
            file_path.write_text("Bad|Header|\n1|2|\n", encoding="latin-1")
            with self.assertRaises(StructuralValidationError):
                parse_asc_file("501", file_path, mode="strict")

    def test_permissive_mode_collects_issues(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = Path(tmp_dir) / "509.asc"
            file_path.write_text(
                "Patente|Pedimento|SeccionAduanera|ClaveContribucion|TasaContribucion|TipoTasa|TipoPedimento|FechaPagoReal|\n"
                "3072|4003618|160|1|bad_decimal|1|1|2024-12-27 20:32:00|\n",
                encoding="latin-1",
            )
            df, issues = parse_asc_file("509", file_path, mode="permissive")
            self.assertEqual(1, len(df))
            self.assertGreaterEqual(len(issues), 1)


if __name__ == "__main__":
    unittest.main()
