
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestRecordRelocation(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "relocation.db"
        self.manager = PageManager(self.database_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_initial_records(self):
        location_a = self.manager.insert_record(
            Record(["A" * 4000])
        )

        location_b = self.manager.insert_record(
            Record(["B" * 3000])
        )

        location_c = self.manager.insert_record(
            Record(["C" * 900])
        )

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

    def test_01_initial_page_allocation(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        self.assertEqual(location_a, (0, 0))
        self.assertEqual(location_b, (1, 0))
        self.assertEqual(location_c, (1, 1))
        self.assertEqual(self.manager.get_all_page_ids(), [0, 1])

    def test_02_relocate_record_when_page_is_full(self):
        _, location_b, _ = self.create_initial_records()

        updated_location = self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.assertNotEqual(updated_location, location_b)
        self.assertEqual(updated_location[0], 2)

        self.assertEqual(
            self.manager.read_record(*updated_location).values,
            ["D" * 4000]
        )

    def test_03_relocated_record_has_exact_content(self):
        _, location_b, _ = self.create_initial_records()

        expected_record = Record(["D" * 4000])

        updated_location = self.manager.update_record(
            *location_b,
            expected_record
        )

        recovered = self.manager.read_record(*updated_location)

        self.assertEqual(recovered.values, expected_record.values)
        self.assertEqual(len(recovered.values[0]), 4000)

    def test_04_old_location_is_deleted_after_relocation(self):
        _, location_b, _ = self.create_initial_records()

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*location_b)

    def test_05_neighboring_records_remain_unchanged(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.assertEqual(
            self.manager.read_record(*location_a).values,
            ["A" * 4000]
        )

        self.assertEqual(
            self.manager.read_record(*location_c).values,
            ["C" * 900]
        )

    def test_06_relocation_preserves_page_metadata(self):
        _, location_b, _ = self.create_initial_records()

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.assert_metadata_valid()

    def test_07_persistence_after_relocation(self):
        _, location_b, location_c = self.create_initial_records()

        updated_location = self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assertEqual(
            recovered_manager.read_record(*updated_location).values,
            ["D" * 4000]
        )

        self.assertEqual(
            recovered_manager.read_record(*location_c).values,
            ["C" * 900]
        )

        self.assertEqual(
            recovered_manager.get_all_page_ids(),
            [0, 1, 2]
        )

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            recovered_manager.read_record(*location_b)

        self.assert_metadata_valid(recovered_manager)

    def test_08_repeated_update_after_relocation(self):
        _, location_b, _ = self.create_initial_records()

        first_location = self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.assertNotEqual(first_location, location_b)

        second_location = self.manager.update_record(
            *first_location,
            Record(["E" * 4000])
        )

        # Same-page update should retain the location.
        self.assertEqual(first_location, second_location)

        self.assertEqual(
            self.manager.read_record(*second_location).values,
            ["E" * 4000]
        )

        # Original location must remain deleted.
        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*location_b)

    def test_09_relocation_followed_by_delete(self):
        _, location_b, _ = self.create_initial_records()

        relocated_location = self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.manager.delete_record(*relocated_location)

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*relocated_location)

        self.assert_metadata_valid()

    def test_10_relocation_after_reload(self):
        _, location_b, _ = self.create_initial_records()

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        relocated_location = recovered_manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.assertNotEqual(relocated_location, location_b)

        self.assertEqual(
            recovered_manager.read_record(*relocated_location).values,
            ["D" * 4000]
        )

        self.assert_metadata_valid(recovered_manager)

    def test_11_page_count_after_relocation(self):
        _, location_b, _ = self.create_initial_records()

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.assertEqual(self.manager.get_page_count(), 3)
        self.assertEqual(
            self.manager.get_all_page_ids(),
            [0, 1, 2]
        )

    def test_12_relocation_does_not_corrupt_other_pages(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        for page_id in self.manager.get_all_page_ids():
            self.assertTrue(
                self.manager.get_page(page_id).validate()
            )

        self.assertEqual(
            self.manager.read_record(*location_a).values,
            ["A" * 4000]
        )

        self.assertEqual(
            self.manager.read_record(*location_c).values,
            ["C" * 900]
        )

    def test_13_free_space_map_after_relocation_and_reload(self):
        _, location_b, _ = self.create_initial_records()

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assertTrue(
            recovered_manager.validate_free_space_map()
        )

        self.assertTrue(
            recovered_manager.validate_reusable_pages()
        )

        for page_id in recovered_manager.get_all_page_ids():
            self.assertEqual(
                recovered_manager.get_page_free_space(page_id),
                recovered_manager.get_page(page_id).calculate_free_space()
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
