
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestFreeSpaceManagement(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "free_space.db"
        self.manager = PageManager(self.database_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_records(self):
        locations = []

        for value in ("A", "B", "C"):
            locations.append(
                self.manager.insert_record(
                    Record([value * 1000])
                )
            )

        return locations

    def assert_free_space_consistent(self, manager=None):
        manager = manager or self.manager

        for page_id in manager.get_all_page_ids():
            expected = manager.get_page(
                page_id
            ).calculate_free_space()

            actual = manager.get_page_free_space(page_id)

            self.assertEqual(
                actual,
                expected,
                f"Free-space mismatch on page {page_id}"
            )

    def test_01_tracking_after_insert(self):
        self.create_records()

        self.assert_free_space_consistent()

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

    def test_02_tracking_after_delete(self):
        location_a, _, _ = self.create_records()

        self.manager.delete_record(*location_a)

        self.assert_free_space_consistent()

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

    def test_03_tracking_after_update(self):
        _, location_b, _ = self.create_records()

        updated_location = self.manager.update_record(
            *location_b,
            Record(["B" * 1200])
        )

        self.assert_free_space_consistent()

        self.assertEqual(
            self.manager.read_record(*updated_location).values,
            ["B" * 1200]
        )

    def test_04_tracking_after_compaction(self):
        location_a, _, _ = self.create_records()

        self.manager.delete_record(*location_a)

        self.manager.compact_page(0)

        self.assert_free_space_consistent()

        self.assertTrue(
            self.manager.get_page(0).validate()
        )

    def test_05_select_page_with_sufficient_space(self):
        self.create_records()

        selected_page = self.manager.find_page_with_free_space(100)

        self.assertIsNotNone(selected_page)

        self.assertGreaterEqual(
            self.manager.get_page_free_space(
                selected_page.header.page_id
            ),
            100
        )

    def test_06_rebuild_free_space_map(self):
        self.create_records()

        rebuilt_map = self.manager.rebuild_free_space_map()

        for page_id, free_space in rebuilt_map.items():
            self.assertEqual(
                free_space,
                self.manager.get_page(page_id).calculate_free_space()
            )

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

    def test_07_persistence_after_reload(self):
        self.create_records()

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assert_free_space_consistent(recovered_manager)

        self.assertTrue(
            recovered_manager.validate_free_space_map()
        )

    def test_08_zero_space_request(self):
        self.create_records()

        selected_page = self.manager.find_page_with_free_space(0)

        self.assertIsNotNone(selected_page)

    def test_09_negative_space_request(self):
        with self.assertRaises(ValueError):
            self.manager.find_page_with_free_space(-1)

    def test_10_invalid_space_request_types(self):
        invalid_values = [
            None,
            "100",
            1.5,
            True,
            False,
            [],
            {}
        ]

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises((TypeError, ValueError)):
                    self.manager.find_page_with_free_space(value)

    def test_11_excluded_page_ids(self):
        self.create_records()

        page_ids = self.manager.get_all_page_ids()

        self.assertTrue(page_ids)

        excluded_ids = set(page_ids)

        selected_page = self.manager.find_page_with_free_space(
            0,
            exclude_page_ids=excluded_ids
        )

        self.assertIsNone(selected_page)

    def test_12_repeated_map_rebuild(self):
        self.create_records()

        first_map = self.manager.rebuild_free_space_map().copy()
        second_map = self.manager.rebuild_free_space_map().copy()

        self.assertEqual(first_map, second_map)

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

    def test_13_tracking_after_page_reuse(self):
        locations = self.create_records()

        for location in locations:
            self.manager.delete_record(*location)

        self.assertIn(0, self.manager.get_reusable_pages())

        self.manager.insert_record(
            Record(["D" * 1000])
        )

        self.assert_free_space_consistent()

        self.assertTrue(
            self.manager.validate_free_space_map()
        )

    def test_14_exact_available_space_boundary(self):
        self.create_records()

        page_id = self.manager.get_all_page_ids()[0]
        available_space = self.manager.get_page_free_space(page_id)

        selected_page = self.manager.find_page_with_free_space(
            available_space
        )

        self.assertIsNotNone(selected_page)
        self.assertGreaterEqual(
            selected_page.calculate_free_space(),
            available_space
        )

    def test_15_request_above_available_space(self):
        self.create_records()

        total_free_space = sum(
            self.manager.get_free_space_map().values()
        )

        selected_page = self.manager.find_page_with_free_space(
            total_free_space + 1
        )

        self.assertIsNone(selected_page)


if __name__ == "__main__":
    unittest.main(verbosity=2)
