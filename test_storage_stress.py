
import tempfile
import unittest
from pathlib import Path

from storage.page_engine import Record
from storage.page_manager import PageManager


class TestStorageStress(unittest.TestCase):

    TOTAL_RECORDS = 500
    NORMAL_SIZE = 700
    UPDATED_SIZE = 1500
    REUSE_SIZE = 3000

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "stress_test.db"

        self.manager = PageManager(self.database_file)
        self.locations = {}
        self.expected_records = {}
        self.deleted_ids = set()

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_record(self, record_id, payload_size):
        return Record([
            f"record_{record_id}",
            chr(65 + (record_id % 26)) * payload_size
        ])

    def insert_records(self):
        for record_id in range(self.TOTAL_RECORDS):
            record = self.make_record(record_id, self.NORMAL_SIZE)

            location = self.manager.insert_record(record)

            self.locations[record_id] = location
            self.expected_records[record_id] = record.values

    def verify_record(self, record_id, manager=None):
        manager = manager or self.manager
        location = self.locations[record_id]

        actual = manager.read_record(*location)

        self.assertEqual(
            actual.values,
            self.expected_records[record_id]
        )

    def validate_all_pages(self, manager=None):
        manager = manager or self.manager

        for page_id in manager.get_all_page_ids():
            page = manager.get_page(page_id)
            self.assertTrue(page.validate())

    def test_01_bulk_insert_500_records(self):
        self.insert_records()

        self.assertEqual(
            len(self.locations),
            self.TOTAL_RECORDS
        )

        self.assertGreater(
            self.manager.get_page_count(),
            1
        )

        self.validate_all_pages()

    def test_02_read_all_inserted_records(self):
        self.insert_records()

        for record_id in range(self.TOTAL_RECORDS):
            self.verify_record(record_id)

    def test_03_update_every_25th_record(self):
        self.insert_records()

        updated_count = 0

        for record_id in range(0, self.TOTAL_RECORDS, 25):
            updated_record = self.make_record(
                record_id,
                self.UPDATED_SIZE
            )

            new_location = self.manager.update_record(
                *self.locations[record_id],
                updated_record
            )

            self.locations[record_id] = new_location
            self.expected_records[record_id] = updated_record.values

            updated_count += 1

        self.assertEqual(updated_count, 20)

        for record_id in range(0, self.TOTAL_RECORDS, 25):
            self.verify_record(record_id)

        self.validate_all_pages()

    def test_04_updated_records_remain_readable(self):
        self.insert_records()

        for record_id in range(0, self.TOTAL_RECORDS, 25):
            updated_record = self.make_record(
                record_id,
                self.UPDATED_SIZE
            )

            new_location = self.manager.update_record(
                *self.locations[record_id],
                updated_record
            )

            self.locations[record_id] = new_location
            self.expected_records[record_id] = updated_record.values

        for record_id in range(self.TOTAL_RECORDS):
            self.verify_record(record_id)

    def test_05_delete_all_records_from_first_page(self):
        self.insert_records()

        first_page_records = [
            record_id
            for record_id, location in self.locations.items()
            if location[0] == 0
        ]

        self.assertGreater(len(first_page_records), 0)

        for record_id in first_page_records:
            self.manager.delete_record(*self.locations[record_id])
            self.deleted_ids.add(record_id)
            self.expected_records.pop(record_id)

        page = self.manager.get_page(0)

        self.assertEqual(page.header.record_count, 0)
        self.assertIn(0, self.manager.get_reusable_pages())

        self.validate_all_pages()

    def test_06_reuse_empty_page(self):
        self.insert_records()

        first_page_records = [
            location
            for location in self.locations.values()
            if location[0] == 0
        ]

        for location in first_page_records:
            self.manager.delete_record(*location)

        new_record = Record([
            "reused_page_record",
            "R" * self.REUSE_SIZE
        ])

        new_location = self.manager.insert_record(new_record)

        self.assertEqual(new_location[0], 0)

        actual = self.manager.read_record(*new_location)

        self.assertEqual(actual.values, new_record.values)
        self.validate_all_pages()

    def test_07_delete_every_seventh_remaining_record(self):
        self.insert_records()

        for record_id in range(0, self.TOTAL_RECORDS, 7):
            self.manager.delete_record(*self.locations[record_id])
            self.deleted_ids.add(record_id)
            self.expected_records.pop(record_id)

        for record_id in range(self.TOTAL_RECORDS):
            if record_id not in self.deleted_ids:
                self.verify_record(record_id)

        self.validate_all_pages()

    def test_08_compact_all_pages_after_deletions(self):
        self.insert_records()

        for record_id in range(0, self.TOTAL_RECORDS, 7):
            self.manager.delete_record(*self.locations[record_id])
            self.deleted_ids.add(record_id)
            self.expected_records.pop(record_id)

        self.manager.compact_all_pages()

        for record_id in range(self.TOTAL_RECORDS):
            if record_id not in self.deleted_ids:
                self.verify_record(record_id)

        self.validate_all_pages()

    def test_09_persistence_after_bulk_operations(self):
        self.insert_records()

        for record_id in range(0, self.TOTAL_RECORDS, 25):
            updated_record = self.make_record(
                record_id,
                self.UPDATED_SIZE
            )

            new_location = self.manager.update_record(
                *self.locations[record_id],
                updated_record
            )

            self.locations[record_id] = new_location
            self.expected_records[record_id] = updated_record.values

        for record_id in range(0, self.TOTAL_RECORDS, 7):
            self.manager.delete_record(*self.locations[record_id])
            self.deleted_ids.add(record_id)
            self.expected_records.pop(record_id)

        self.manager.compact_all_pages()
        self.manager.save_all_pages()

        reloaded_manager = PageManager(self.database_file)

        for record_id in range(self.TOTAL_RECORDS):
            if record_id in self.deleted_ids:
                continue

            self.verify_record(record_id, reloaded_manager)

        self.validate_all_pages(reloaded_manager)

    def test_10_free_space_map_after_stress_operations(self):
        self.insert_records()

        for record_id in range(0, self.TOTAL_RECORDS, 7):
            self.manager.delete_record(*self.locations[record_id])

        self.manager.rebuild_free_space_map()

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

    def test_11_reusable_pages_after_reload(self):
        self.insert_records()

        first_page_records = [
            location
            for location in self.locations.values()
            if location[0] == 0
        ]

        for location in first_page_records:
            self.manager.delete_record(*location)

        self.manager.save_all_pages()

        reloaded_manager = PageManager(self.database_file)

        self.assertIn(
            0,
            reloaded_manager.get_reusable_pages()
        )

        self.assertTrue(
            reloaded_manager.validate_reusable_pages()
        )

    def test_12_metadata_consistency_after_stress(self):
        self.insert_records()

        for record_id in range(0, self.TOTAL_RECORDS, 25):
            updated_record = self.make_record(
                record_id,
                self.UPDATED_SIZE
            )

            new_location = self.manager.update_record(
                *self.locations[record_id],
                updated_record
            )

            self.locations[record_id] = new_location
            self.expected_records[record_id] = updated_record.values

        for record_id in range(0, self.TOTAL_RECORDS, 7):
            self.manager.delete_record(*self.locations[record_id])

        self.manager.compact_all_pages()

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

        self.assertTrue(
            self.manager.validate_reusable_pages()
        )

        self.validate_all_pages()


if __name__ == "__main__":
    unittest.main()
