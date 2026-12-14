
import unittest

from storage.page_engine import Record


class TestRecordSerialization(unittest.TestCase):

    def check_round_trip(self, values):
        original = Record(values)
        serialized = original.serialize()
        restored = Record.deserialize(serialized)

        expected = [str(value) for value in values]

        self.assertEqual(restored.values, expected)

    def test_01_basic_string_values(self):
        self.check_round_trip(["101", "Kaushik", "21"])

    def test_02_integer_values(self):
        self.check_round_trip([101, 200, 300])

    def test_03_empty_string_value(self):
        self.check_round_trip([""])

    def test_04_multiple_empty_values(self):
        self.check_round_trip(["", "", ""])

    def test_05_value_containing_delimiter(self):
        self.check_round_trip(["Hello|World", "MyRDB"])

    def test_06_value_containing_backslash(self):
        self.check_round_trip(["C:\\MyRDB\\data", "test"])

    def test_07_unicode_values(self):
        self.check_round_trip(["Kaushik", "नमस्ते", "数据库"])

    def test_08_mixed_special_characters(self):
        self.check_round_trip([
            "A|B",
            "C\\D",
            "",
            "Hello\nWorld"
        ])

    def test_09_empty_record(self):
        self.check_round_trip([])

    def test_10_invalid_serialized_input_type(self):
        with self.assertRaises((TypeError, AttributeError)):
            Record.deserialize("not bytes")


if __name__ == "__main__":
    unittest.main()
