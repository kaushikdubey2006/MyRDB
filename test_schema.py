
import unittest

from engine.schema import ColumnDefinition, TableSchema


class TestColumnDefinition(unittest.TestCase):

    def test_create_int_column(self):
        column = ColumnDefinition("id", "INT")

        self.assertEqual(column.name, "id")
        self.assertEqual(column.data_type, "INT")
        self.assertIsNone(column.length)

    def test_create_varchar_column(self):
        column = ColumnDefinition("name", "VARCHAR", 100)

        self.assertEqual(column.name, "name")
        self.assertEqual(column.data_type, "VARCHAR")
        self.assertEqual(column.length, 100)

    def test_data_type_is_normalized(self):
        column = ColumnDefinition("name", "varchar", 50)

        self.assertEqual(column.data_type, "VARCHAR")

    def test_int_rejects_length(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("id", "INT", 10)

    def test_varchar_requires_length(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("name", "VARCHAR")

    def test_varchar_rejects_zero_length(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("name", "VARCHAR", 0)

    def test_varchar_rejects_negative_length(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("name", "VARCHAR", -5)

    def test_varchar_rejects_string_length(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("name", "VARCHAR", "50")

    def test_varchar_rejects_boolean_length(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("name", "VARCHAR", True)

    def test_unsupported_data_type(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("price", "FLOAT")

    def test_non_string_data_type(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("id", 123)

    def test_invalid_column_name(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("123name", "INT")

    def test_column_name_with_spaces(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("first name", "VARCHAR", 50)

    def test_empty_column_name(self):
        with self.assertRaises(ValueError):
            ColumnDefinition("", "INT")

    def test_column_name_starting_with_underscore(self):
        column = ColumnDefinition("_id", "INT")

        self.assertEqual(column.name, "_id")

    def test_column_to_dict(self):
        column = ColumnDefinition("name", "VARCHAR", 50)

        self.assertEqual(
            column.to_dict(),
            {
                "name": "name",
                "data_type": "VARCHAR",
                "length": 50
            }
        )

    def test_column_from_dict(self):
        data = {
            "name": "age",
            "data_type": "INT",
            "length": None
        }

        column = ColumnDefinition.from_dict(data)

        self.assertEqual(column.name, "age")
        self.assertEqual(column.data_type, "INT")

    def test_column_from_dict_rejects_non_dict(self):
        with self.assertRaises(ValueError):
            ColumnDefinition.from_dict("invalid")

    def test_column_from_dict_rejects_missing_keys(self):
        with self.assertRaises(ValueError):
            ColumnDefinition.from_dict({
                "name": "id",
                "data_type": "INT"
            })

    def test_column_from_dict_rejects_extra_keys(self):
        with self.assertRaises(ValueError):
            ColumnDefinition.from_dict({
                "name": "id",
                "data_type": "INT",
                "length": None,
                "extra": True
            })


class TestTableSchema(unittest.TestCase):

    def setUp(self):
        self.columns = [
            ColumnDefinition("id", "INT"),
            ColumnDefinition("name", "VARCHAR", 100),
            ColumnDefinition("age", "INT")
        ]

    def test_create_table_schema(self):
        schema = TableSchema(self.columns)

        self.assertEqual(len(schema.columns), 3)

    def test_schema_accepts_tuple(self):
        schema = TableSchema(tuple(self.columns))

        self.assertEqual(len(schema.columns), 3)

    def test_schema_rejects_empty_columns(self):
        with self.assertRaises(ValueError):
            TableSchema([])

    def test_schema_rejects_non_list_or_tuple(self):
        with self.assertRaises(ValueError):
            TableSchema("invalid")

    def test_schema_rejects_invalid_column_object(self):
        with self.assertRaises(ValueError):
            TableSchema([self.columns[0], "name"])

    def test_schema_rejects_duplicate_column_names(self):
        columns = [
            ColumnDefinition("id", "INT"),
            ColumnDefinition("id", "VARCHAR", 20)
        ]

        with self.assertRaises(ValueError):
            TableSchema(columns)

    def test_schema_rejects_case_insensitive_duplicates(self):
        columns = [
            ColumnDefinition("id", "INT"),
            ColumnDefinition("ID", "VARCHAR", 20)
        ]

        with self.assertRaises(ValueError):
            TableSchema(columns)

    def test_schema_to_dict(self):
        schema = TableSchema(self.columns)

        expected = {
            "columns": [
                {"name": "id", "data_type": "INT", "length": None},
                {"name": "name", "data_type": "VARCHAR", "length": 100},
                {"name": "age", "data_type": "INT", "length": None}
            ]
        }

        self.assertEqual(schema.to_dict(), expected)

    def test_schema_from_dict(self):
        data = {
            "columns": [
                {"name": "id", "data_type": "INT", "length": None},
                {"name": "name", "data_type": "VARCHAR", "length": 100}
            ]
        }

        schema = TableSchema.from_dict(data)

        self.assertEqual(len(schema.columns), 2)
        self.assertEqual(schema.columns[1].length, 100)

    def test_schema_from_dict_rejects_non_dict(self):
        with self.assertRaises(ValueError):
            TableSchema.from_dict([])

    def test_schema_from_dict_rejects_missing_columns_key(self):
        with self.assertRaises(ValueError):
            TableSchema.from_dict({})

    def test_schema_from_dict_rejects_non_list_columns(self):
        with self.assertRaises(ValueError):
            TableSchema.from_dict({"columns": "invalid"})

    def test_schema_from_dict_rejects_invalid_column(self):
        with self.assertRaises(ValueError):
            TableSchema.from_dict({
                "columns": ["invalid"]
            })

    def test_schema_round_trip(self):
        original = TableSchema(self.columns)

        restored = TableSchema.from_dict(original.to_dict())

        self.assertEqual(
            restored.to_dict(),
            original.to_dict()
        )


if __name__ == "__main__":
    unittest.main()
