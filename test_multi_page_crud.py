
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestMultiPageCRUD(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "crud_test.db"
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

    def test_01_insert_records_across_pages(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        self.assertEqual(location_a, (0, 0))
        self.assertEqual(location_b, (1, 0))
        self.assertEqual(location_c, (1, 1))
        self.assertEqual(self.manager.get_all_page_ids(), [0, 1])

    def test_02_read_inserted_records(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        self.assertEqual(
            self.manager.read_record(*location_a).values,
            ["A" * 4000]
        )
        self.assertEqual(
            self.manager.read_record(*location_b).values,
            ["B" * 3000]
        )
        self.assertEqual(
            self.manager.read_record(*location_c).values,
            ["C" * 900]
        )

    def test_03_update_with_relocation(self):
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

    def test_04_old_location_after_relocation(self):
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

    def test_05_delete_record_from_another_page(self):
        location_a, _, _ = self.create_initial_records()

        self.manager.delete_record(*location_a)

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*location_a)

    def test_06_persistence_after_reload(self):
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

    def test_07_unmodified_records_survive_relocation(self):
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

    def test_08_repeated_updates(self):
        _, location, _ = self.create_initial_records()

        first_update = self.manager.update_record(
            *location,
            Record(["D" * 200])
        )

        self.assertEqual(
            self.manager.read_record(*first_update).values,
            ["D" * 200]
        )

        second_update = self.manager.update_record(
            *first_update,
            Record(["E" * 300])
        )

        self.assertEqual(
            self.manager.read_record(*second_update).values,
            ["E" * 300]
        )

    def test_09_multiple_record_deletions(self):
        locations = [
            self.manager.insert_record(Record([value * 100]))
            for value in ("A", "B", "C")
        ]

        for location in locations:
            self.manager.delete_record(*location)

        for location in locations:
            with self.subTest(location=location):
                with self.assertRaisesRegex(
                    ValueError,
                    "Record has been deleted"
                ):
                    self.manager.read_record(*location)

    def test_10_invalid_page_id(self):
        with self.assertRaises((ValueError, IndexError)):
            self.manager.read_record(999, 0)

    def test_11_invalid_slot_id(self):
        location = self.manager.insert_record(
            Record(["A" * 100])
        )

        with self.assertRaises((ValueError, IndexError)):
            self.manager.read_record(location[0], 999)

    def test_12_persistence_after_delete(self):
        location = self.manager.insert_record(
            Record(["A" * 100])
        )

        self.manager.delete_record(*location)
        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            recovered_manager.read_record(*location)

    def test_13_metadata_consistency_after_crud(self):
        location_a, location_b, _ = self.create_initial_records()

        self.manager.update_record(
            *location_b,
            Record(["D" * 4000])
        )

        self.manager.delete_record(*location_a)

        self.assertTrue(self.manager.validate_free_space_map())
        self.assertTrue(self.manager.validate_reusable_pages())

        for page_id in self.manager.get_all_page_ids():
            self.assertTrue(
                self.manager.get_page(page_id).validate()
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
