
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestStorageEngine(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "integration.db"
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

    def test_01_multi_page_insert(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        self.assertEqual(location_a, (0, 0))
        self.assertEqual(location_b, (1, 0))
        self.assertEqual(location_c, (1, 1))

        self.assertEqual(
            self.manager.get_all_page_ids(),
            [0, 1]
        )

        self.assertEqual(self.manager.get_page_count(), 2)

    def test_02_multi_page_read(self):
        location_a, location_b, location_c = (
            self.create_initial_records()
        )

        record_a = self.manager.read_record(*location_a)
        record_b = self.manager.read_record(*location_b)
        record_c = self.manager.read_record(*location_c)

        self.assertEqual(record_a.values, ["A" * 4000])
        self.assertEqual(record_b.values, ["B" * 3000])
        self.assertEqual(record_c.values, ["C" * 900])

    def test_03_update_on_same_page(self):
        _, location_b, _ = self.create_initial_records()

        updated_location = self.manager.update_record(
            *location_b,
            Record(["D" * 2500])
        )

        self.assertEqual(updated_location, location_b)

        updated_record = self.manager.read_record(
            *updated_location
        )

        self.assertEqual(updated_record.values, ["D" * 2500])

    def test_04_update_with_relocation(self):
        _, location_b, _ = self.create_initial_records()

        updated_location = self.manager.update_record(
            *location_b,
            Record(["E" * 4000])
        )

        self.assertNotEqual(updated_location, location_b)
        self.assertEqual(updated_location[0], 2)

        updated_record = self.manager.read_record(
            *updated_location
        )

        self.assertEqual(updated_record.values, ["E" * 4000])

    def test_05_old_location_after_relocation(self):
        _, location_b, _ = self.create_initial_records()

        self.manager.update_record(
            *location_b,
            Record(["E" * 4000])
        )

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*location_b)

    def test_06_multi_page_delete(self):
        location_a, _, _ = self.create_initial_records()

        self.manager.delete_record(*location_a)

        with self.assertRaisesRegex(
            ValueError,
            "Record has been deleted"
        ):
            self.manager.read_record(*location_a)

    def test_07_persistence_after_reload(self):
        _, location_b, location_c = self.create_initial_records()

        relocated_location = self.manager.update_record(
            *location_b,
            Record(["E" * 4000])
        )

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assertEqual(
            recovered_manager.get_all_page_ids(),
            [0, 1, 2]
        )

        recovered_record = recovered_manager.read_record(
            *relocated_location
        )

        self.assertEqual(
            recovered_record.values,
            ["E" * 4000]
        )

        recovered_c = recovered_manager.read_record(*location_c)

        self.assertEqual(recovered_c.values, ["C" * 900])

    def test_08_page_validation(self):
        self.create_initial_records()

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        for page_id in recovered_manager.get_all_page_ids():
            page = recovered_manager.get_page(page_id)

            self.assertTrue(
                page.validate(),
                f"Page {page_id} failed validation"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
