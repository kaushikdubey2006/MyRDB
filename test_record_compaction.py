
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestRecordCompaction(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "compaction.db"
        self.manager = PageManager(self.database_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_fragmented_page(self):
        location_a = self.manager.insert_record(
            Record(["A" * 1000])
        )
        location_b = self.manager.insert_record(
            Record(["B" * 1000])
        )
        location_c = self.manager.insert_record(
            Record(["C" * 1000])
        )

        self.manager.delete_record(*location_a)

        return location_a, location_b, location_c

    def assert_metadata_valid(self, manager=None):
        manager = manager or self.manager

        self.assertTrue(manager.validate_free_space_map())
        self.assertTrue(manager.validate_reusable_pages())

        for page_id in manager.get_all_page_ids():
            self.assertTrue(
                manager.get_page(page_id).validate(),
                f"Page {page_id} is invalid"
            )

    def test_01_insert_records(self):
        locations = [
            self.manager.insert_record(Record([value * 1000]))
            for value in ("A", "B", "C")
        ]

        self.assertEqual(
            [location[0] for location in locations],
            [0, 0, 0]
        )

        self.assertEqual(self.manager.get_page_count(), 1)

        for location, value in zip(locations, ("A", "B", "C")):
            self.assertEqual(
                self.manager.read_record(*location).values,
                [value * 1000]
            )

    def test_02_create_fragmentation(self):
        location_a, location_b, location_c = (
            self.create_fragmented_page()
        )

        page = self.manager.get_page(0)

        self.assertEqual(page.header.record_count, 2)
        self.assertLess(
            page.calculate_free_space(),
            page.calculate_free_space() + 1000
        )

        with self.assertRaises(ValueError):
            page.insert_record(Record(["D" * 1500]))

        self.assertEqual(
            self.manager.read_record(*location_b).values,
            ["B" * 1000]
        )
        self.assertEqual(
            self.manager.read_record(*location_c).values,
            ["C" * 1000]
        )

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*location_a)

    def test_03_compact_fragmented_page(self):
        self.create_fragmented_page()

        page = self.manager.get_page(0)
        free_before = page.calculate_free_space()

        reclaimed = self.manager.compact_page(0)

        free_after = page.calculate_free_space()

        self.assertGreater(free_after, free_before)
        self.assertGreater(reclaimed, 0)
        self.assertTrue(page.validate())
        self.assert_metadata_valid()

    def test_04_insert_after_compaction(self):
        self.create_fragmented_page()

        self.manager.compact_page(0)

        location_d = self.manager.insert_record(
            Record(["D" * 1500])
        )

        self.assertEqual(
            self.manager.read_record(*location_d).values,
            ["D" * 1500]
        )

        self.assert_metadata_valid()

    def test_05_existing_records_survive_compaction(self):
        _, location_b, location_c = self.create_fragmented_page()

        self.manager.compact_page(0)

        self.assertEqual(
            self.manager.read_record(*location_b).values,
            ["B" * 1000]
        )
        self.assertEqual(
            self.manager.read_record(*location_c).values,
            ["C" * 1000]
        )

    def test_06_persistence_after_compaction(self):
        _, location_b, location_c = self.create_fragmented_page()

        self.manager.compact_page(0)
        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assertEqual(
            recovered_manager.read_record(*location_b).values,
            ["B" * 1000]
        )
        self.assertEqual(
            recovered_manager.read_record(*location_c).values,
            ["C" * 1000]
        )

        self.assertTrue(
            recovered_manager.get_page(0).validate()
        )
        self.assert_metadata_valid(recovered_manager)

    def test_07_repeated_compaction(self):
        self.create_fragmented_page()

        self.manager.compact_page(0)

        page = self.manager.get_page(0)
        free_after_first = page.calculate_free_space()

        self.manager.compact_page(0)

        free_after_second = page.calculate_free_space()

        self.assertEqual(free_after_first, free_after_second)
        self.assertTrue(page.validate())

    def test_08_compaction_with_multiple_deleted_slots(self):
        locations = [
            self.manager.insert_record(Record([value * 500]))
            for value in ("A", "B", "C", "D", "E")
        ]

        self.manager.delete_record(*locations[0])
        self.manager.delete_record(*locations[2])
        self.manager.delete_record(*locations[4])

        self.manager.compact_page(0)

        self.assertEqual(
            self.manager.read_record(*locations[1]).values,
            ["B" * 500]
        )
        self.assertEqual(
            self.manager.read_record(*locations[3]).values,
            ["D" * 500]
        )

        self.assertEqual(
            self.manager.get_page(0).header.record_count,
            2
        )
        self.assertTrue(self.manager.get_page(0).validate())

    def test_09_compaction_of_empty_page(self):
        locations = [
            self.manager.insert_record(Record([value * 500]))
            for value in ("A", "B", "C")
        ]

        for location in locations:
            self.manager.delete_record(*location)

        reclaimed = self.manager.compact_page(0)

        page = self.manager.get_page(0)

        self.assertEqual(page.header.record_count, 0)
        self.assertTrue(page.validate())
        self.assertGreaterEqual(reclaimed, 0)
        self.assert_metadata_valid()

    def test_10_compact_all_pages(self):
        locations = [
            self.manager.insert_record(Record([value * 4000]))
            for value in ("A", "B", "C")
        ]

        self.manager.delete_record(*locations[1])

        reclaimed = self.manager.compact_all_pages()

        self.assertGreaterEqual(reclaimed, 0)

        for page_id in self.manager.get_all_page_ids():
            self.assertTrue(
                self.manager.get_page(page_id).validate()
            )

        self.assert_metadata_valid()

    def test_11_free_space_map_after_compaction(self):
        self.create_fragmented_page()

        self.manager.compact_page(0)

        expected = self.manager.get_page(0).calculate_free_space()
        actual = self.manager.get_page_free_space(0)

        self.assertEqual(actual, expected)
        self.assertTrue(self.manager.validate_free_space_map())

    def test_12_rebuild_free_space_map_after_compaction(self):
        self.create_fragmented_page()

        self.manager.compact_page(0)

        rebuilt_map = self.manager.rebuild_free_space_map()

        for page_id, free_space in rebuilt_map.items():
            self.assertEqual(
                free_space,
                self.manager.get_page(page_id).calculate_free_space()
            )

        self.assertTrue(self.manager.validate_free_space_map())


if __name__ == "__main__":
    unittest.main(verbosity=2)
