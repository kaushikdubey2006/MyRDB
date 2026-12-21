
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.schema import ColumnDefinition, TableSchema
from engine.schema_manager import SchemaManager


class TestSchemaManager(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name)

        self.manager = SchemaManager(self.database_path)

        self.schema = TableSchema([
            ColumnDefinition("id", "INT"),
            ColumnDefinition("name", "VARCHAR", 100)
        ])

    def tearDown(self):

        self.temp_dir.cleanup()

    # =========================
    # Initialization
    # =========================

    def test_initialization_creates_schema_file(self):

        self.assertTrue(
            (self.database_path / "schemas.json").exists()
        )

    def test_initialization_creates_empty_schema_metadata(self):

        with open(
            self.database_path / "schemas.json",
            "r",
            encoding="utf-8"
        ) as file:

            self.assertEqual(json.load(file), {})

    def test_initialization_rejects_missing_database_directory(self):

        missing_path = self.database_path / "missing"

        with self.assertRaises(FileNotFoundError):
            SchemaManager(missing_path)

    # =========================
    # Save Schema
    # =========================

    def test_save_schema(self):

        self.manager.save_schema("students", self.schema)

        self.assertTrue(
            self.manager.schema_exists("students")
        )

    def test_save_schema_persists_metadata(self):

        self.manager.save_schema("students", self.schema)

        with open(
            self.database_path / "schemas.json",
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        self.assertIn("students", data)
        self.assertEqual(
            data["students"],
            self.schema.to_dict()
        )

    def test_save_schema_rejects_duplicate(self):

        self.manager.save_schema("students", self.schema)

        with self.assertRaises(FileExistsError):
            self.manager.save_schema("students", self.schema)

    def test_save_schema_rejects_invalid_schema(self):

        with self.assertRaises(ValueError):
            self.manager.save_schema("students", {"columns": []})

    def test_save_schema_rejects_invalid_table_name(self):

        with self.assertRaises(ValueError):
            self.manager.save_schema("student records", self.schema)

    def test_failed_save_does_not_update_memory(self):

        with patch(
            "engine.schema_manager.os.replace",
            side_effect=OSError("Simulated replacement failure")
        ):

            with self.assertRaises(OSError):
                self.manager.save_schema("students", self.schema)

        self.assertFalse(
            self.manager.schema_exists("students")
        )

    def test_failed_save_cleans_temporary_file(self):

        with patch(
            "engine.schema_manager.os.replace",
            side_effect=OSError("Simulated replacement failure")
        ):

            with self.assertRaises(OSError):
                self.manager.save_schema("students", self.schema)

        temporary_path = (
            self.database_path / "schemas.json.tmp"
        )

        self.assertFalse(temporary_path.exists())

    # =========================
    # Get Schema
    # =========================

    def test_get_schema(self):

        self.manager.save_schema("students", self.schema)

        loaded_schema = self.manager.get_schema("students")

        self.assertEqual(
            loaded_schema.to_dict(),
            self.schema.to_dict()
        )

    def test_get_missing_schema_raises_error(self):

        with self.assertRaises(FileNotFoundError):
            self.manager.get_schema("missing")

    def test_get_schema_rejects_invalid_table_name(self):

        with self.assertRaises(ValueError):
            self.manager.get_schema("invalid name")

    # =========================
    # Schema Existence
    # =========================

    def test_schema_exists_returns_true(self):

        self.manager.save_schema("students", self.schema)

        self.assertTrue(
            self.manager.schema_exists("students")
        )

    def test_schema_exists_returns_false(self):

        self.assertFalse(
            self.manager.schema_exists("students")
        )

    def test_schema_exists_rejects_invalid_table_name(self):

        with self.assertRaises(ValueError):
            self.manager.schema_exists("invalid name")

    # =========================
    # Drop Schema
    # =========================

    def test_drop_schema(self):

        self.manager.save_schema("students", self.schema)
        self.manager.drop_schema("students")

        self.assertFalse(
            self.manager.schema_exists("students")
        )

    def test_drop_schema_persists_removal(self):

        self.manager.save_schema("students", self.schema)
        self.manager.drop_schema("students")

        new_manager = SchemaManager(self.database_path)

        self.assertFalse(
            new_manager.schema_exists("students")
        )

    def test_drop_missing_schema_raises_error(self):

        with self.assertRaises(FileNotFoundError):
            self.manager.drop_schema("missing")

    def test_failed_drop_preserves_memory(self):

        self.manager.save_schema("students", self.schema)

        with patch(
            "engine.schema_manager.os.replace",
            side_effect=OSError("Simulated replacement failure")
        ):

            with self.assertRaises(OSError):
                self.manager.drop_schema("students")

        self.assertTrue(
            self.manager.schema_exists("students")
        )

    # =========================
    # Persistence and Reload
    # =========================

    def test_schema_survives_restart(self):

        self.manager.save_schema("students", self.schema)

        new_manager = SchemaManager(self.database_path)

        loaded_schema = new_manager.get_schema("students")

        self.assertEqual(
            loaded_schema.to_dict(),
            self.schema.to_dict()
        )

    def test_multiple_schemas_survive_restart(self):

        self.manager.save_schema("students", self.schema)

        employees_schema = TableSchema([
            ColumnDefinition("employee_id", "INT"),
            ColumnDefinition("department", "VARCHAR", 50)
        ])

        self.manager.save_schema("employees", employees_schema)

        new_manager = SchemaManager(self.database_path)

        self.assertTrue(new_manager.schema_exists("students"))
        self.assertTrue(new_manager.schema_exists("employees"))

    # =========================
    # Metadata Validation
    # =========================

    def test_corrupted_json_raises_error(self):

        schema_path = self.database_path / "schemas.json"
        schema_path.write_text("{invalid json", encoding="utf-8")

        with self.assertRaises(ValueError):
            SchemaManager(self.database_path)

    def test_non_dictionary_metadata_raises_error(self):

        schema_path = self.database_path / "schemas.json"
        schema_path.write_text("[]", encoding="utf-8")

        with self.assertRaises(ValueError):
            SchemaManager(self.database_path)

    def test_invalid_schema_metadata_raises_error(self):

        schema_path = self.database_path / "schemas.json"

        schema_path.write_text(
            json.dumps({"students": {"invalid": True}}),
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            SchemaManager(self.database_path)

    def test_invalid_table_name_in_metadata_raises_error(self):

        schema_path = self.database_path / "schemas.json"

        schema_path.write_text(
            json.dumps({"invalid name": self.schema.to_dict()}),
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            SchemaManager(self.database_path)


if __name__ == "__main__":
    unittest.main()
