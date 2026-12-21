from unittest.mock import patch
import json
import tempfile
import unittest
from pathlib import Path

from engine.table_manager import TableManager
from engine.schema import ColumnDefinition, TableSchema
from storage.page_manager import PageManager

class TestTableManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "college"
        self.database_path.mkdir()

        self.manager = TableManager(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_table(self):
        page_manager = self.manager.create_table("students")

        self.assertIsInstance(page_manager, PageManager)
        self.assertTrue(
            (self.database_path / "tables" / "students.db").is_file()
        )

    def test_create_table_adds_catalog_entry(self):
        self.manager.create_table("students")

        self.assertEqual(
            self.manager.catalog,
            {"students": "students.db"}
        )

    def test_open_table(self):
        created = self.manager.create_table("students")
        opened = self.manager.open_table("students")

        self.assertIs(created, opened)

    def test_table_exists(self):
        self.manager.create_table("students")

        self.assertTrue(self.manager.table_exists("students"))
        self.assertFalse(self.manager.table_exists("teachers"))

    def test_list_tables(self):
        self.manager.create_table("teachers")
        self.manager.create_table("students")

        self.assertEqual(
            self.manager.list_tables(),
            ["students", "teachers"]
        )

    def test_duplicate_table_creation(self):
        self.manager.create_table("students")

        with self.assertRaises(FileExistsError):
            self.manager.create_table("students")

    def test_invalid_table_name(self):
        invalid_names = [
            "",
            "123students",
            "student-records",
            "../outside",
            "students/marks"
        ]

        for name in invalid_names:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.manager.create_table(name)

    def test_open_nonexistent_table(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.open_table("students")

    def test_drop_table(self):
        self.manager.create_table("students")
        self.manager.drop_table("students")

        self.assertFalse(self.manager.table_exists("students"))
        self.assertFalse(
            (self.database_path / "tables" / "students.db").exists()
        )

    def test_drop_nonexistent_table(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.drop_table("students")

    def test_catalog_persists_after_reopening(self):
        self.manager.create_table("students")

        reopened_manager = TableManager(self.database_path)

        self.assertEqual(
            reopened_manager.list_tables(),
            ["students"]
        )

        self.assertIsInstance(
            reopened_manager.open_table("students"),
            PageManager
        )

    def test_catalog_file_is_valid_json(self):
        self.manager.create_table("students")

        with open(
            self.database_path / "catalog.json",
            "r",
            encoding="utf-8"
        ) as file:
            catalog = json.load(file)

        self.assertEqual(catalog["students"], "students.db")

    def test_corrupted_catalog(self):
        catalog_path = self.database_path / "catalog.json"
        catalog_path.write_text("{invalid json", encoding="utf-8")

        with self.assertRaises(ValueError):
            TableManager(self.database_path)

    def test_missing_table_storage_file(self):
        self.manager.create_table("students")

        table_file = (
            self.database_path / "tables" / "students.db"
        )
        table_file.unlink()

        reopened_manager = TableManager(self.database_path)

        with self.assertRaises(FileNotFoundError):
            reopened_manager.open_table("students")

    def test_create_table_rolls_back_on_page_manager_failure(self):
        with patch(
            "engine.table_manager.PageManager",
            side_effect=OSError("Simulated initialization failure")
        ):
            with self.assertRaises(OSError):
                self.manager.create_table("students")

        self.assertFalse(
            (self.database_path / "tables" / "students.db").exists()
        )

        self.assertNotIn("students", self.manager.catalog)
        self.assertEqual(self.manager.list_tables(), [])

    def test_drop_table_preserves_catalog_on_file_deletion_failure(self):
        manager = self.manager.create_table("students")
        table_file = (
            self.database_path / "tables" / "students.db"
        )

        original_rename = Path.rename

        def fail_table_rename(path, target, *args, **kwargs):
            if path.name == "students.db":
                raise OSError("Simulated file deletion failure")

            return original_rename(path, target, *args, **kwargs)

        with patch.object(Path, "rename", new=fail_table_rename):
            with self.assertRaises(OSError):
                self.manager.drop_table("students")

        self.assertTrue(table_file.exists())
        self.assertTrue(self.manager.table_exists("students"))
        self.assertIs(self.manager.open_table("students"), manager)

    def test_drop_table_rolls_back_on_catalog_write_failure(self):
        manager = self.manager.create_table("students")
        table_file = (
            self.database_path / "tables" / "students.db"
        )

        with patch.object(
            self.manager,
            "_write_catalog",
            side_effect=OSError("Simulated catalog write failure")
        ):
            with self.assertRaises(OSError):
                self.manager.drop_table("students")

        self.assertTrue(table_file.exists())
        self.assertTrue(self.manager.table_exists("students"))
        self.assertIs(self.manager.open_table("students"), manager)

        temporary_file = table_file.with_name(
            table_file.name + ".deleting"
        )
        self.assertFalse(temporary_file.exists())

    def test_catalog_rejects_invalid_storage_mapping(self):
        catalog_path = self.database_path / "catalog.json"
        catalog_path.write_text(
            json.dumps({"students": "../outside.db"}),
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            TableManager(self.database_path)

    def test_catalog_rejects_invalid_table_name(self):
        catalog_path = self.database_path / "catalog.json"
        catalog_path.write_text(
            json.dumps({"../outside": "../outside.db"}),
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            TableManager(self.database_path)

    # =========================
    # Schema Integration Tests
    # =========================

    def test_create_table_with_schema(self):

        schema = TableSchema([
            ColumnDefinition("id", "INT"),
            ColumnDefinition("name", "VARCHAR", 100)
        ])

        self.manager.create_table("students", schema)

        self.assertTrue(
            self.manager.schema_manager.schema_exists("students")
        )

        self.assertEqual(
            self.manager.schema_manager.get_schema("students").to_dict(),
            schema.to_dict()
        )

    def test_create_table_without_schema_remains_supported(self):

        self.manager.create_table("students")

        self.assertTrue(self.manager.table_exists("students"))
        self.assertFalse(
            self.manager.schema_manager.schema_exists("students")
        )

    def test_schema_persists_after_reopening_table_manager(self):

        schema = TableSchema([
            ColumnDefinition("id", "INT"),
            ColumnDefinition("name", "VARCHAR", 50)
        ])

        self.manager.create_table("students", schema)

        reopened_manager = TableManager(self.database_path)

        self.assertTrue(
            reopened_manager.schema_manager.schema_exists("students")
        )

        self.assertEqual(
            reopened_manager.schema_manager.get_schema(
                "students"
            ).to_dict(),
            schema.to_dict()
        )

    def test_drop_table_removes_schema(self):

        schema = TableSchema([
            ColumnDefinition("id", "INT")
        ])

        self.manager.create_table("students", schema)
        self.manager.drop_table("students")

        self.assertFalse(
            self.manager.schema_manager.schema_exists("students")
        )

    def test_drop_table_rolls_back_schema_on_catalog_failure(self):

        schema = TableSchema([
            ColumnDefinition("id", "INT")
        ])

        self.manager.create_table("students", schema)

        with patch.object(
            self.manager,
            "_write_catalog",
            side_effect=OSError("Simulated catalog failure")
        ):
            with self.assertRaises(OSError):
                self.manager.drop_table("students")

        self.assertTrue(self.manager.table_exists("students"))

        self.assertEqual(
            self.manager.schema_manager.get_schema(
                "students"
            ).to_dict(),
            schema.to_dict()
        )

    def test_create_table_rolls_back_schema_on_catalog_failure(self):

        schema = TableSchema([
            ColumnDefinition("id", "INT")
        ])

        with patch.object(
            self.manager,
            "_write_catalog",
            side_effect=OSError("Simulated catalog failure")
        ):
            with self.assertRaises(OSError):
                self.manager.create_table("students", schema)

        self.assertFalse(self.manager.table_exists("students"))

        self.assertFalse(
            self.manager.schema_manager.schema_exists("students")
        )

        self.assertFalse(
            (
                self.database_path
                / "tables"
                / "students.db"
            ).exists()
        )

    def test_multiple_tables_keep_separate_schemas(self):

        students_schema = TableSchema([
            ColumnDefinition("student_id", "INT")
        ])

        teachers_schema = TableSchema([
            ColumnDefinition("teacher_id", "INT"),
            ColumnDefinition("name", "VARCHAR", 80)
        ])

        self.manager.create_table("students", students_schema)
        self.manager.create_table("teachers", teachers_schema)

        self.assertEqual(
            self.manager.schema_manager.get_schema(
                "students"
            ).to_dict(),
            students_schema.to_dict()
        )

        self.assertEqual(
            self.manager.schema_manager.get_schema(
                "teachers"
            ).to_dict(),
            teachers_schema.to_dict()
        )

    def test_dropping_one_table_preserves_other_schema(self):

        students_schema = TableSchema([
            ColumnDefinition("student_id", "INT")
        ])

        teachers_schema = TableSchema([
            ColumnDefinition("teacher_id", "INT")
        ])

        self.manager.create_table("students", students_schema)
        self.manager.create_table("teachers", teachers_schema)

        self.manager.drop_table("students")

        self.assertFalse(
            self.manager.schema_manager.schema_exists("students")
        )

        self.assertEqual(
            self.manager.schema_manager.get_schema(
                "teachers"
            ).to_dict(),
            teachers_schema.to_dict()
        )



if __name__ == "__main__":
    unittest.main(verbosity=2)
