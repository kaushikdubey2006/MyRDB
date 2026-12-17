
import tempfile
import unittest
from pathlib import Path

from config import PAGE_SIZE, PAGE_MAGIC
from engine.storage_engine import StorageEngine
from storage.page_engine import Record


class TestStorageEngineIntegration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_dir = Path(self.temp_dir.name) / "databases"

        self.engine = StorageEngine(self.database_dir)

        self.engine.create_database("college")
        self.engine.use_database("college")
        self.engine.create_table("students")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_record_persists_after_reopening_engine(self):
        record = Record([101, "Aman", "CSE"])

        location = self.engine.insert_record(record)

        # Open the same database using a fresh engine instance.
        new_engine = StorageEngine(self.database_dir)
        new_engine.use_database("college")
        new_engine.use_table("students")

        recovered = new_engine.read_record(*location)

        self.assertEqual(
            recovered.values,
            ["101", "Aman", "CSE"]
        )

    def test_database_file_has_valid_binary_page(self):
        self.engine.insert_record(
            Record([102, "Ravi", "IT"])
        )

        database_file = (
            self.database_dir
            / "college"
            / "tables"
            / "students.db"
        )

        self.assertTrue(database_file.exists())

        file_size = database_file.stat().st_size

        self.assertGreater(file_size, 0)
        self.assertEqual(file_size % PAGE_SIZE, 0)

        with open(database_file, "rb") as file:
            magic = file.read(len(PAGE_MAGIC))

        self.assertEqual(magic, PAGE_MAGIC)

    def test_update_persists_after_reopening_engine(self):
        location = self.engine.insert_record(
            Record([103, "Rahul", "CSE"])
        )

        updated_location = self.engine.update_record(
            *location,
            Record([103, "Rahul Sharma", "Computer Science"])
        )

        new_engine = StorageEngine(self.database_dir)
        new_engine.use_database("college")
        new_engine.use_table("students")

        recovered = new_engine.read_record(*updated_location)

        self.assertEqual(
            recovered.values,
            ["103", "Rahul Sharma", "Computer Science"]
        )

    def test_delete_persists_after_reopening_engine(self):
        location = self.engine.insert_record(
            Record([104, "Neha", "ECE"])
        )

        self.engine.delete_record(*location)

        new_engine = StorageEngine(self.database_dir)
        new_engine.use_database("college")
        new_engine.use_table("students")

        with self.assertRaises(ValueError):
            new_engine.read_record(*location)

    def test_multiple_tables_have_separate_storage(self):
        students_location = self.engine.insert_record(
            Record([105, "Aman", "CSE"])
        )

        self.engine.create_table("teachers")
        self.engine.insert_record(
            Record([201, "Meera", "Mathematics"])
        )

        self.engine.use_table("students")

        student = self.engine.read_record(*students_location)

        self.assertEqual(
            student.values,
            ["105", "Aman", "CSE"]
        )

        self.engine.use_table("teachers")

        self.assertEqual(
            self.engine.get_page_count(),
            1
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
