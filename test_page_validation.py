
import io
import struct
import unittest

from config import PAGE_SIZE
from storage.page_engine import (
    Page,
    Record,
    SLOT_FORMAT,
    SLOT_SIZE,
)


class TestPageValidation(unittest.TestCase):

    def sync_free_space(self, page):
        page.header.free_space = page.calculate_free_space()
        page._write_header()

    def create_saved_page(self, page):
        file = io.BytesIO()
        page.write_to_file(file)
        return file

    def test_empty_page_is_valid(self):
        page = Page(0)
        self.assertTrue(page.validate())

    def test_page_with_multiple_records_is_valid(self):
        page = Page(0)

        page.insert_record(Record(["101", "Aman", "20"]))
        page.insert_record(Record(["102", "Ravi", "21"]))

        self.assertTrue(page.validate())

    def test_overlapping_active_records_are_rejected(self):
        page = Page(0)

        page.insert_record(Record(["101", "Aman"]))
        page.insert_record(Record(["102", "Ravi"]))

        first_offset, first_length = page.slots[0]
        page.slots[1] = (first_offset, first_length)

        self.sync_free_space(page)

        with self.assertRaises(ValueError):
            page.validate()

    def test_deleted_slot_metadata_mismatch_is_rejected(self):
        page = Page(0)

        slot_id = page.insert_record(Record(["101", "Aman"]))
        page.deleted_slots.add(slot_id)

        with self.assertRaises(ValueError):
            page.validate()

    def test_record_offset_before_data_area_is_rejected(self):
        page = Page(0)

        page.insert_record(Record(["101", "Aman"]))

        offset, length = page.slots[0]
        page.slots[0] = (0, length)

        self.sync_free_space(page)

        with self.assertRaises(ValueError):
            page.validate()

    def test_invalid_magic_on_disk_is_rejected(self):
        page = Page(0)
        file = self.create_saved_page(page)

        file.seek(0)
        file.write(b"BAD!")

        file.seek(0)

        with self.assertRaises(ValueError):
            Page.read_from_file(file, 0)

    def test_unsupported_version_on_disk_is_rejected(self):
        page = Page(0)
        file = self.create_saved_page(page)

        file.seek(4)
        file.write(struct.pack("<H", 999))

        file.seek(0)

        with self.assertRaises(ValueError):
            Page.read_from_file(file, 0)

    def test_wrong_page_id_on_disk_is_rejected(self):
        page = Page(0)
        file = self.create_saved_page(page)

        file.seek(6)
        file.write(struct.pack("<I", 1))

        file.seek(0)

        with self.assertRaises(ValueError):
            Page.read_from_file(file, 0)

    def test_incomplete_page_read_is_rejected(self):
        file = io.BytesIO(b"\x00" * (PAGE_SIZE - 1))

        with self.assertRaises(ValueError):
            Page.read_from_file(file, 0)

    def test_corrupted_slot_offset_on_disk_is_rejected(self):
        page = Page(0)
        page.insert_record(Record(["101", "Aman"]))

        file = self.create_saved_page(page)

        offset = PAGE_SIZE - SLOT_SIZE
        file.seek(offset)
        file.write(struct.pack(SLOT_FORMAT, 0, page.slots[0][1]))

        file.seek(0)

        with self.assertRaises(ValueError):
            Page.read_from_file(file, 0)

    def test_overlapping_records_on_disk_are_rejected(self):
        page = Page(0)

        page.insert_record(Record(["101", "Aman"]))
        page.insert_record(Record(["102", "Ravi"]))

        file = self.create_saved_page(page)

        first_offset, first_length = page.slots[0]
        second_slot_position = PAGE_SIZE - (2 * SLOT_SIZE)

        file.seek(second_slot_position)
        file.write(
            struct.pack(
                SLOT_FORMAT,
                first_offset,
                first_length
            )
        )

        file.seek(0)

        with self.assertRaises(ValueError):
            Page.read_from_file(file, 0)


if __name__ == "__main__":
    unittest.main()
