
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestPageReuse(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "page_reuse.db"
        self.manager = PageManager(self.database_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def assert_metadata_valid(self, manager=None):
        manager = manager or self.manager

        self.assertTrue(manager.validate_free_space_map())
        self.assertTrue(manager.validate_reusable_pages())

        for page_id in manager.get_all_page_ids():
            self.assertTrue(
                manager.get_page(page_id).validate(),
                f"Page {page_id} is invalid"
            )

    def test_01_fill_first_page(self):
        locations = []

        for name in ("A", "B", "C"):
            locations.append(
                self.manager.insert_record(
                    Record([name * 1000])
                )
            )

        self.assertEqual(self.manager.get_page_count(), 1)
        self.assertEqual(self.manager.get_all_page_ids(), [0])
        self.assert_metadata_valid()

    def test_02_delete_all_records(self):
        locations = [
            self.manager.insert_record(Record([name * 1000]))
            for name in ("A", "B", "C")
        ]

        for location in locations:
            self.manager.delete_record(*location)

        self.assertEqual(
            self.manager.get_page(0).header.record_count,
            0
        )
        self.assertEqual(self.manager.get_reusable_pages(), [0])
        self.assert_metadata_valid()

    def test_03_reuse_empty_page(self):
        locations = [
            self.manager.insert_record(Record([name * 1000]))
            for name in ("A", "B", "C")
        ]

        for location in locations:
            self.manager.delete_record(*location)

        new_record = Record(["D" * 3500])
        new_location = self.manager.insert_record(new_record)

        self.assertEqual(new_location, (0, 0))
        self.assertEqual(self.manager.get_page_count(), 1)
        self.assertEqual(
            self.manager.read_record(*new_location).values,
            new_record.values
        )
        self.assertEqual(self.manager.get_reusable_pages(), [])
        self.assert_metadata_valid()

    def test_04_delete_reused_record_and_save(self):
        location = self.manager.insert_record(
            Record(["A" * 3500])
        )

        self.manager.delete_record(*location)
        self.manager.save_all_pages()

        self.assertEqual(self.manager.get_reusable_pages(), [0])

    def test_05_recover_reusable_page_after_reload(self):
        location = self.manager.insert_record(
            Record(["A" * 3500])
        )

        self.manager.delete_record(*location)
        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assertEqual(
            recovered_manager.get_all_page_ids(),
            [0]
        )
        self.assertEqual(
            recovered_manager.get_reusable_pages(),
            [0]
        )
        self.assert_metadata_valid(recovered_manager)

    def test_06_reuse_recovered_page(self):
        location = self.manager.insert_record(
            Record(["A" * 3500])
        )

        self.manager.delete_record(*location)
        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        record = Record(["E" * 3500])
        new_location = recovered_manager.insert_record(record)

        self.assertEqual(new_location, (0, 0))
        self.assertEqual(
            recovered_manager.read_record(*new_location).values,
            record.values
        )
        self.assertEqual(recovered_manager.get_page_count(), 1)
        self.assertEqual(recovered_manager.get_reusable_pages(), [])

    def test_07_validate_free_space_after_reuse(self):
        location = self.manager.insert_record(
            Record(["A" * 3500])
        )

        self.manager.delete_record(*location)

        new_location = self.manager.insert_record(
            Record(["B" * 3500])
        )

        self.assertEqual(new_location, (0, 0))
        self.assert_metadata_valid()

    def test_08_empty_database_has_no_reusable_pages(self):
        self.assertEqual(self.manager.get_all_page_ids(), [])
        self.assertEqual(self.manager.get_reusable_pages(), [])

    def test_09_deleting_one_of_multiple_records_does_not_empty_page(self):
        first = self.manager.insert_record(Record(["A" * 500]))
        second = self.manager.insert_record(Record(["B" * 500]))

        self.assertEqual(first[0], second[0])

        self.manager.delete_record(*first)

        self.assertEqual(
            self.manager.get_page(first[0]).header.record_count,
            1
        )
        self.assertNotIn(
            first[0],
            self.manager.get_reusable_pages()
        )
        self.assertEqual(
            self.manager.read_record(*second).values,
            ["B" * 500]
        )

    def test_10_multiple_empty_pages_are_tracked(self):
        locations = []

        for value in ("A", "B", "C"):
            locations.append(
                self.manager.insert_record(
                    Record([value * 4000])
                )
            )

        self.assertEqual(
            [location[0] for location in locations],
            [0, 1, 2]
        )

        for location in locations:
            self.manager.delete_record(*location)

        self.assertEqual(
            self.manager.get_reusable_pages(),
            [0, 1, 2]
        )
        self.assert_metadata_valid()

    def test_11_reuse_one_of_multiple_empty_pages(self):
        locations = []

        for value in ("A", "B", "C"):
            locations.append(
                self.manager.insert_record(
                    Record([value * 4000])
                )
            )

        for location in locations:
            self.manager.delete_record(*location)

        new_record = Record(["D" * 3500])
        new_location = self.manager.insert_record(new_record)

        self.assertEqual(new_location, (0, 0))
        self.assertEqual(
            self.manager.get_reusable_pages(),
            [1, 2]
        )
        self.assertEqual(
            self.manager.read_record(*new_location).values,
            new_record.values
        )
        self.assert_metadata_valid()

    def test_12_repeated_reuse_cycles(self):
        for index in range(5):
            record = Record([str(index) * 3500])

            location = self.manager.insert_record(record)

            self.assertEqual(location, (0, 0))
            self.assertEqual(
                self.manager.read_record(*location).values,
                record.values
            )

            self.manager.delete_record(*location)

            self.assertEqual(
                self.manager.get_reusable_pages(),
                [0]
            )

        self.assertEqual(self.manager.get_page_count(), 1)
        self.assert_metadata_valid()

    def test_13_reusable_page_state_survives_multiple_reloads(self):
        location = self.manager.insert_record(
            Record(["A" * 3500])
        )

        self.manager.delete_record(*location)
        self.manager.save_all_pages()

        first_reload = PageManager(self.database_file)

        self.assertEqual(first_reload.get_reusable_pages(), [0])

        first_reload.save_all_pages()

        second_reload = PageManager(self.database_file)

        self.assertEqual(second_reload.get_reusable_pages(), [0])
        self.assert_metadata_valid(second_reload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
