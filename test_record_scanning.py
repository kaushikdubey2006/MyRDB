import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestRecordScanning(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "scan_test.db"
        self.manager = PageManager(self.database_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_scan_empty_database(self):
        self.assertEqual(self.manager.scan_records(), [])

    def test_02_scan_records_in_slot_order(self):
        self.manager.insert_record(Record(["A"]))
        self.manager.insert_record(Record(["B"]))
        self.manager.insert_record(Record(["C"]))

        results = self.manager.scan_records()

        self.assertEqual(
            [(location, record.values) for location, record in results],
            [
                ((0, 0), ["A"]),
                ((0, 1), ["B"]),
                ((0, 2), ["C"]),
            ]
        )

    def test_03_skip_deleted_records(self):
        first = self.manager.insert_record(Record(["A"]))
        second = self.manager.insert_record(Record(["B"]))
        third = self.manager.insert_record(Record(["C"]))

        self.manager.delete_record(*second)

        results = self.manager.scan_records()

        self.assertEqual(
            [(location, record.values) for location, record in results],
            [
                (first, ["A"]),
                (third, ["C"]),
            ]
        )

    def test_04_scan_records_across_pages(self):
        self.manager.insert_record(Record(["A" * 4000]))
        self.manager.insert_record(Record(["B" * 3000]))
        self.manager.insert_record(Record(["C" * 900]))

        results = self.manager.scan_records()

        self.assertEqual(
            [(location, record.values) for location, record in results],
            [
                ((0, 0), ["A" * 4000]),
                ((1, 0), ["B" * 3000]),
                ((1, 1), ["C" * 900]),
            ]
        )
    def test_05_scan_after_record_relocation(self):
        self.manager.insert_record(Record(["A" * 4000]))

        original_location = self.manager.insert_record(
            Record(["B" * 3000])
        )

        # Fill the remaining space on page 1.
        self.manager.insert_record(Record(["C" * 900]))

        new_location = self.manager.update_record(
            *original_location,
            Record(["D" * 4000])
        )

        results = self.manager.scan_records()

        scanned_locations = [
            location for location, _ in results
        ]

        scanned_values = [
            record.values for _, record in results
        ]

        self.assertNotEqual(original_location, new_location)
        self.assertIn(new_location, scanned_locations)
        self.assertNotIn(original_location, scanned_locations)
        self.assertIn(["D" * 4000], scanned_values)

    def test_06_scan_after_persistence_reload(self):
        self.manager.insert_record(Record(["A"]))
        self.manager.insert_record(Record(["B"]))
        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        results = recovered_manager.scan_records()

        self.assertEqual(
            [(location, record.values) for location, record in results],
            [
                ((0, 0), ["A"]),
                ((0, 1), ["B"]),
            ]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)