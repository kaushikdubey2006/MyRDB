
import tempfile
import unittest
from pathlib import Path

from storage.page_manager import PageManager
from storage.page_engine import Record


class TestMultiPageAllocation(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_file = Path(self.temp_dir.name) / "multi_page.db"
        self.manager = PageManager(self.database_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_first_large_record_allocation(self):
        location = self.manager.insert_record(
            Record(["A" * 4000])
        )

        self.assertEqual(location, (0, 0))
        self.assertEqual(self.manager.get_page_count(), 1)
        self.assertEqual(self.manager.get_all_page_ids(), [0])

    def test_02_second_record_allocation(self):
        first_location = self.manager.insert_record(
            Record(["A" * 4000])
        )

        second_location = self.manager.insert_record(
            Record(["B" * 100])
        )

        self.assertEqual(first_location, (0, 0))
        self.assertEqual(second_location, (1, 0))
        self.assertEqual(self.manager.get_page_count(), 2)

    def test_03_page_id_sequence(self):
        self.manager.insert_record(Record(["A" * 4000]))
        self.manager.insert_record(Record(["B" * 100]))

        self.assertEqual(
            self.manager.get_all_page_ids(),
            [0, 1]
        )

    def test_04_read_first_page_record(self):
        location = self.manager.insert_record(
            Record(["A" * 4000])
        )

        recovered = self.manager.read_record(*location)

        self.assertEqual(recovered.values, ["A" * 4000])

    def test_05_read_second_page_record(self):
        self.manager.insert_record(Record(["A" * 4000]))

        location = self.manager.insert_record(
            Record(["B" * 100])
        )

        recovered = self.manager.read_record(*location)

        self.assertEqual(recovered.values, ["B" * 100])

    def test_06_multiple_records_across_pages(self):
        records = [
            Record(["A" * 4000]),
            Record(["B" * 100]),
            Record(["C" * 200]),
        ]

        locations = [
            self.manager.insert_record(record)
            for record in records
        ]

        self.assertEqual(locations, [(0, 0), (1, 0), (1, 1)])

        for location, expected in zip(locations, records):
            actual = self.manager.read_record(*location)
            self.assertEqual(actual.values, expected.values)

    def test_07_persistence_after_reload(self):
        record_a = Record(["A" * 4000])
        record_b = Record(["B" * 100])

        location_a = self.manager.insert_record(record_a)
        location_b = self.manager.insert_record(record_b)

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        self.assertEqual(
            recovered_manager.get_all_page_ids(),
            [0, 1]
        )

        self.assertEqual(
            recovered_manager.read_record(*location_a).values,
            record_a.values
        )

        self.assertEqual(
            recovered_manager.read_record(*location_b).values,
            record_b.values
        )

    def test_08_page_validation_after_reload(self):
        self.manager.insert_record(Record(["A" * 4000]))
        self.manager.insert_record(Record(["B" * 100]))

        self.manager.save_all_pages()

        recovered_manager = PageManager(self.database_file)

        for page_id in recovered_manager.get_all_page_ids():
            self.assertTrue(
                recovered_manager.get_page(page_id).validate(),
                f"Page {page_id} is invalid"
            )

    def test_09_page_count_matches_page_ids(self):
        self.manager.insert_record(Record(["A" * 4000]))
        self.manager.insert_record(Record(["B" * 100]))

        self.assertEqual(
            self.manager.get_page_count(),
            len(self.manager.get_all_page_ids())
        )

    def test_10_empty_database_initial_state(self):
        self.assertEqual(self.manager.get_page_count(), 0)
        self.assertEqual(self.manager.get_all_page_ids(), [])

    def test_11_sequential_page_allocation(self):
        locations = []

        for index in range(3):
            locations.append(
                self.manager.insert_record(
                    Record([str(index) * 4000])
                )
            )

        self.assertEqual(
            [location[0] for location in locations],
            [0, 1, 2]
        )

        self.assertEqual(self.manager.get_page_count(), 3)

    def test_12_page_metadata_consistency(self):
        self.manager.insert_record(Record(["A" * 4000]))
        self.manager.insert_record(Record(["B" * 100]))

        for page_id in self.manager.get_all_page_ids():
            page = self.manager.get_page(page_id)

            self.assertTrue(page.validate())

            self.assertEqual(
                page.header.page_id,
                page_id
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
