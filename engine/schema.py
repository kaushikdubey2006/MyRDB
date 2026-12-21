
import re


class ColumnDefinition:

    SUPPORTED_TYPES = {"INT", "VARCHAR"}

    def __init__(self, name, data_type, length=None):

        self._validate_name(name)

        if not isinstance(data_type, str):
            raise ValueError("Invalid column data type")

        data_type = data_type.upper()

        if data_type not in self.SUPPORTED_TYPES:
            raise ValueError("Unsupported column data type")

        if data_type == "INT":

            if length is not None:
                raise ValueError("INT does not accept a length")

        elif data_type == "VARCHAR":

            if (
                not isinstance(length, int)
                or isinstance(length, bool)
                or length <= 0
            ):
                raise ValueError(
                    "VARCHAR length must be a positive integer"
                )

        self.name = name
        self.data_type = data_type
        self.length = length

    @staticmethod
    def _validate_name(name):

        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", name
        ):
            raise ValueError("Invalid column name")

    def to_dict(self):

        return {
            "name": self.name,
            "data_type": self.data_type,
            "length": self.length
        }

    @classmethod
    def from_dict(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Invalid column definition")

        if set(data) != {"name", "data_type", "length"}:
            raise ValueError("Invalid column definition format")

        return cls(
            data["name"],
            data["data_type"],
            data["length"]
        )


class TableSchema:

    def __init__(self, columns):

        if not isinstance(columns, (list, tuple)) or not columns:
            raise ValueError("A table must have at least one column")

        if not all(
            isinstance(column, ColumnDefinition)
            for column in columns
        ):
            raise ValueError("Invalid column definition")

        column_names = [column.name.lower() for column in columns]

        if len(column_names) != len(set(column_names)):
            raise ValueError("Duplicate column name")

        self.columns = list(columns)

    def to_dict(self):

        return {
            "columns": [
                column.to_dict()
                for column in self.columns
            ]
        }

    @classmethod
    def from_dict(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Invalid table schema")

        if set(data) != {"columns"}:
            raise ValueError("Invalid table schema format")

        columns = data["columns"]

        if not isinstance(columns, list):
            raise ValueError("Invalid table schema columns")

        return cls([
            ColumnDefinition.from_dict(column)
            for column in columns
        ])
