
import json
import tempfile
import unittest
from pathlib import Path

from engine.table_manager import TableManager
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


if __name__ == "__main__":
    unittest.main(verbosity=2)

