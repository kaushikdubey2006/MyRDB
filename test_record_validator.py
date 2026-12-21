import unittest

from engine.schema import ColumnDefinition, TableSchema
from engine.record_validator import RecordValidator


class TestRecordValidator(unittest.TestCase):

    def setUp(self):

        self.schema = TableSchema([
            ColumnDefinition("id", "INT"),
            ColumnDefinition("name", "VARCHAR", 20),
            ColumnDefinition("age", "INT")
        ])

    def test_valid_record(self):

        values = [101, "Kaushik", 21]

        result = RecordValidator.validate(self.schema, values)

        self.assertEqual(result, values)

    def test_valid_record_with_tuple(self):

        values = (101, "Kaushik", 21)

        result = RecordValidator.validate(self.schema, values)

        self.assertEqual(result, list(values))

    def test_reject_non_list_or_tuple(self):

        with self.assertRaises(TypeError):
            RecordValidator.validate(self.schema, "invalid")

    def test_reject_too_few_values(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [101, "Kaushik"]
            )

    def test_reject_too_many_values(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [101, "Kaushik", 21, "extra"]
            )

    def test_reject_string_for_int(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                ["101", "Kaushik", 21]
            )

    def test_reject_boolean_for_int(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [True, "Kaushik", 21]
            )

    def test_reject_float_for_int(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [101.5, "Kaushik", 21]
            )

    def test_reject_integer_for_varchar(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [101, 123, 21]
            )

    def test_accept_varchar_at_maximum_length(self):

        values = [101, "A" * 20, 21]

        result = RecordValidator.validate(self.schema, values)

        self.assertEqual(result, values)

    def test_reject_varchar_exceeding_maximum_length(self):

        values = [101, "A" * 21, 21]

        with self.assertRaises(ValueError):
            RecordValidator.validate(self.schema, values)

    def test_accept_empty_varchar(self):

        values = [101, "", 21]

        result = RecordValidator.validate(self.schema, values)

        self.assertEqual(result, values)
    def test_reject_none_values(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [None, "Kaushik", 21]
            )

    def test_accept_zero_integer(self):

        values = [0, "Kaushik", 0]

        result = RecordValidator.validate(self.schema, values)

        self.assertEqual(result, values)

    def test_accept_negative_integer(self):

        values = [-101, "Kaushik", -21]

        result = RecordValidator.validate(self.schema, values)

        self.assertEqual(result, values)

    def test_reject_non_integer_for_age(self):

        with self.assertRaises(ValueError):
            RecordValidator.validate(
                self.schema,
                [101, "Kaushik", "21"]
            )

    def test_reject_none_as_values_container(self):

        with self.assertRaises(TypeError):
            RecordValidator.validate(self.schema, None)

    def test_validation_does_not_modify_input(self):

        values = [101, "Kaushik", 21]
        original = values.copy()

        RecordValidator.validate(self.schema, values)

        self.assertEqual(values, original)

    def test_reject_invalid_schema_object(self):

        with self.assertRaises(TypeError):
            RecordValidator.validate(None, [101, "Kaushik", 21])


if __name__ == "__main__":
    unittest.main()
