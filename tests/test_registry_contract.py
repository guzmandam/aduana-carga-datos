from __future__ import annotations

import unittest

from db.schemas import (
    get_expected_headers,
    get_fk_graph,
    get_table_schema,
    load_registry,
    load_registry_model,
    validate_registry_contract,
)


class RegistryContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = load_registry(validate=True)

    def test_has_exactly_23_tables(self) -> None:
        self.assertEqual(23, len(self.registry["tables"]))

    def test_header_variants_are_preserved(self) -> None:
        self.assertEqual("FechaValidacionPagoR", get_expected_headers("506", self.registry)[-1])
        self.assertEqual("FechaValidacionPagoR", get_expected_headers("507", self.registry)[-1])
        self.assertEqual("FechaValidacionPagoR", get_expected_headers("511", self.registry)[-1])
        self.assertIn("MunicpioDestinatario", get_expected_headers("520", self.registry))

    def test_empty_allowed_tables_are_marked(self) -> None:
        for file_id in ("508", "512", "552", "555"):
            self.assertTrue(get_table_schema(file_id, self.registry)["allows_empty"])

    def test_fk_graph_core_relationships(self) -> None:
        graph = get_fk_graph(self.registry)
        self.assertIn("501", graph["502"])
        self.assertIn("501", graph["520"])
        self.assertIn("501", graph["551"])
        self.assertIn("551", graph["552"])
        self.assertIn("551", graph["558"])
        self.assertIn("501", graph["701"])
        self.assertIn("501", graph["702"])

    def test_pydantic_model_loads(self) -> None:
        model = load_registry_model()
        self.assertEqual("1.0.0", model.schema_version)
        self.assertEqual(23, len(model.tables))

    def test_contract_validation_function(self) -> None:
        validate_registry_contract(self.registry)


if __name__ == "__main__":
    unittest.main()
