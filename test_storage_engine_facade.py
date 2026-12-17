from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

from engine.storage_engine import StorageEngine
from storage.page_engine import Record


class TestStorageEngineFacade(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_dir = Path(self.temp_dir.name) / "databases"

        self.engine = StorageEngine(self.database_dir)

        self.engine.create_database("college")
        self.engine.use_database("college")
        self.engine.create_table("students")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_database(self):
        path = self.engine.create_database("university")

        self.assertTrue(path.is_dir())

    def test_list_databases(self):
        self.engine.create_database("university")

        self.assertEqual(
            self.engine.list_databases(),
            ["college", "university"]
        )

    def test_database_selection(self):
        self.assertEqual(
            self.engine.current_database,
            "college"
        )

    def test_create_table(self):
        self.engine.create_table("teachers")

        self.assertIn(
            "teachers",
            self.engine.list_tables()
        )

    def test_table_selection(self):
        self.assertEqual(
            self.engine.current_table,
            "students"
        )

    def test_list_tables(self):
        self.engine.create_table("teachers")

        self.assertEqual(
            self.engine.list_tables(),
            ["students", "teachers"]
        )

    def test_insert_and_read_record(self):
        record = Record([1, "Kaushik", "CSE"])

        page_id, slot_id = self.engine.insert_record(record)

        result = self.engine.read_record(page_id, slot_id)

        self.assertEqual(
    result.values,
    ["1", "Kaushik", "CSE"]
)

    def test_update_record(self):
        record = Record([1, "Kaushik"])

        page_id, slot_id = self.engine.insert_record(record)

        updated = Record([1, "Kaushik Dubey"])

        new_page_id, new_slot_id = self.engine.update_record(
            page_id,
            slot_id,
            updated
        )

        result = self.engine.read_record(
            new_page_id,
            new_slot_id
        )

        self.assertEqual(
    result.values,
    ["1", "Kaushik Dubey"]
)

    def test_delete_record(self):
        record = Record([1, "Kaushik"])

        page_id, slot_id = self.engine.insert_record(record)

        self.engine.delete_record(page_id, slot_id)

        with self.assertRaises(ValueError):
            self.engine.read_record(page_id, slot_id)

    def test_page_count(self):
        self.engine.insert_record(Record([1, "Kaushik"]))

        self.assertEqual(
            self.engine.get_page_count(),
            1
        )

    def test_page_ids(self):
        self.engine.insert_record(Record([1, "Kaushik"]))

        self.assertEqual(
            self.engine.get_all_page_ids(),
            [0]
        )

    def test_switch_table(self):
        self.engine.create_table("teachers")
        self.engine.use_table("students")

        self.engine.insert_record(Record([1, "Student"]))

        self.engine.use_table("teachers")

        self.assertEqual(
            self.engine.get_page_count(),
            0
        )

    def test_switch_database(self):
        self.engine.create_database("university")
        self.engine.use_database("university")

        self.assertEqual(
            self.engine.current_database,
            "university"
        )

        self.assertEqual(
            self.engine.list_tables(),
            []
        )

    def test_no_database_selected(self):
        engine = StorageEngine(self.database_dir)

        with self.assertRaises(RuntimeError):
            engine.list_tables()

    def test_no_table_selected(self):
        self.engine.table_manager = self.engine.table_manager
        self.engine.current_table = None
        self.engine.page_manager = None

        with self.assertRaises(RuntimeError):
            self.engine.insert_record(Record([1]))

    def test_drop_table(self):
        self.engine.drop_table("students")

        self.assertNotIn(
            "students",
            self.engine.list_tables()
        )

        self.assertIsNone(self.engine.page_manager)

    def test_drop_database(self):
        self.engine.drop_database("college")

        self.assertIsNone(self.engine.current_database)
        self.assertFalse(
            (self.database_dir / "college").exists()
        )


    def test_failed_drop_database_preserves_active_session(self):
        with patch.object(
            self.engine.database_manager,
            "drop_database",
            side_effect=OSError("Simulated deletion failure")
        ):
            with self.assertRaises(OSError):
                self.engine.drop_database("college")

        self.assertEqual(self.engine.current_database, "college")
        self.assertEqual(self.engine.current_table, "students")
        self.assertIsNotNone(self.engine.table_manager)
        self.assertIsNotNone(self.engine.page_manager)

if __name__ == "__main__":
    unittest.main(verbosity=2)
