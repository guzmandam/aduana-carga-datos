from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from orchestrator import load_pipeline_config, run_pipeline


class OrchestratorTests(unittest.TestCase):
    def test_load_pipeline_config(self) -> None:
        config = load_pipeline_config(Path("config/pipeline_config.yaml"))
        self.assertIn(config.error_handling.mode, {"strict", "permissive"})
        self.assertIn(config.output.report_format, {"json", "html", "both"})

    def test_run_pipeline_end_to_end(self) -> None:
        config = load_pipeline_config(Path("config/pipeline_config.yaml"))
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            config.output.report_dir = str(tmp / "reports")
            config.output.log_dir = str(tmp / "logs")
            config.error_handling.mode = "permissive"
            config.error_handling.stop_on_structural_error = False
            config.error_handling.stop_on_business_error = False
            config.error_handling.stop_on_referential_error = False

            result = run_pipeline(input_dir=Path("data/example"), config=config, output_dir=tmp / "reports")

            self.assertGreater(result.metrics.files_processed, 0)
            self.assertIn("json", result.consolidated_report_paths)
            self.assertIn("html", result.consolidated_report_paths)
            self.assertTrue(Path(result.consolidated_report_paths["json"]).exists())
            self.assertTrue(Path(result.consolidated_report_paths["html"]).exists())

    def test_run_pipeline_permissive_collects_structural_issues(self) -> None:
        config = load_pipeline_config(Path("config/pipeline_config.yaml"))
        config.error_handling.mode = "permissive"
        config.error_handling.stop_on_structural_error = False
        config.error_handling.stop_on_business_error = False
        config.error_handling.stop_on_referential_error = False

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            input_dir = tmp / "input"
            input_dir.mkdir(parents=True, exist_ok=True)
            (input_dir / "501.asc").write_text("Patente|Pedimento|\n1|\n", encoding="latin-1")
            (input_dir / "502.asc").write_text("Patente|Pedimento|SeccionAduanera|RfcTransportista|CurpTransportista|NombreTransportista|PaisTransporte|IdentificadorTransporte|FechaPagoReal\n", encoding="latin-1")

            config.output.report_dir = str(tmp / "reports")
            config.output.log_dir = str(tmp / "logs")
            result = run_pipeline(input_dir=input_dir, config=config, output_dir=tmp / "reports")

            self.assertFalse(result.success)
            self.assertGreater(result.metrics.structural_issue_count, 0)
            self.assertIn("501", result.structural_issues)


if __name__ == "__main__":
    unittest.main()
