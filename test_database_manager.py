from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

from engine.database_manager import DatabaseManager


class TestDatabaseManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_dir = Path(self.temp_dir.name) / "databases"
        self.manager = DatabaseManager(self.database_dir)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_database(self):
        path = self.manager.create_database("college")

        self.assertTrue(path.is_dir())
        self.assertTrue((path / "tables").is_dir())

    def test_open_database(self):
        created = self.manager.create_database("college")
        opened = self.manager.open_database("college")

        self.assertEqual(created, opened)

    def test_database_exists(self):
        self.manager.create_database("college")

        self.assertTrue(
            self.manager.database_exists("college")
        )

    def test_database_does_not_exist(self):
        self.assertFalse(
            self.manager.database_exists("college")
        )

    def test_list_databases(self):
        self.manager.create_database("college")
        self.manager.create_database("university")

        self.assertEqual(
            self.manager.list_databases(),
            ["college", "university"]
        )

    def test_duplicate_database_creation(self):
        self.manager.create_database("college")

        with self.assertRaises(FileExistsError):
            self.manager.create_database("college")

    def test_invalid_database_name(self):
        invalid_names = [
            "",
            "123college",
            "college-name",
            "../outside",
            "college/test"
        ]

        for name in invalid_names:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.manager.create_database(name)

    def test_open_nonexistent_database(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.open_database("college")

    def test_drop_database(self):
        self.manager.create_database("college")
        self.manager.drop_database("college")

        self.assertFalse(
            self.manager.database_exists("college")
        )

    def test_drop_nonexistent_database(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.drop_database("college")




    def test_create_database_rolls_back_on_tables_failure(self):
        original_mkdir = Path.mkdir

        def fail_tables_directory(path, *args, **kwargs):
            if path.name == "tables":
                raise OSError("Simulated directory creation failure")

            return original_mkdir(path, *args, **kwargs)

        with patch.object(Path, "mkdir", new=fail_tables_directory):
            with self.assertRaises(OSError):
                self.manager.create_database("college")

        self.assertFalse(
            (self.database_dir / "college").exists()
        )
if __name__ == "__main__":
    unittest.main(verbosity=2)
