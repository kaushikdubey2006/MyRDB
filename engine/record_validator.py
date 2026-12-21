from engine.schema import TableSchema


class RecordValidator:

    @staticmethod
    def validate(schema, values):

        if not isinstance(schema, TableSchema):
            raise TypeError("Schema must be a TableSchema instance")

        if not isinstance(values, (list, tuple)):
            raise TypeError("Record values must be a list or tuple")

        if len(values) != len(schema.columns):
            raise ValueError(
                "Record value count does not match table schema"
            )

        validated_values = []

        for column, value in zip(schema.columns, values):

            if column.data_type == "INT":

                if isinstance(value, bool) or not isinstance(value, int):
                    raise ValueError(
                        f"Column '{column.name}' requires an integer"
                    )

            elif column.data_type == "VARCHAR":

                if not isinstance(value, str):
                    raise ValueError(
                        f"Column '{column.name}' requires a string"
                    )

                if len(value) > column.length:
                    raise ValueError(
                        f"Value exceeds VARCHAR({column.length}) "
                        f"for column '{column.name}'"
                    )

            validated_values.append(value)

        return validated_values