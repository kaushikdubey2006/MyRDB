
import json
import os
import re
from pathlib import Path

from engine.schema import TableSchema


class SchemaManager:

    SCHEMA_FILE = "schemas.json"

    def __init__(self, database_path):

        self.database_path = Path(database_path)

        if not self.database_path.is_dir():
            raise FileNotFoundError(
                "Database directory does not exist"
            )

        self.schema_path = (
            self.database_path / self.SCHEMA_FILE
        )

        if not self.schema_path.exists():
            self._write_schemas({})

        self.schemas = self._load_schemas()

    # =========================
    # Table Name Validation
    # =========================

    @staticmethod
    def _validate_table_name(name):

        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", name
        ):
            raise ValueError("Invalid table name")

    # =========================
    # Load Schemas
    # =========================

    def _load_schemas(self):

        try:
            with open(
                self.schema_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

        except json.JSONDecodeError as error:
            raise ValueError(
                "Schema metadata is corrupted"
            ) from error

        if not isinstance(data, dict):
            raise ValueError("Invalid schema metadata format")

        schemas = {}

        for table_name, schema_data in data.items():

            self._validate_table_name(table_name)

            schemas[table_name] = TableSchema.from_dict(
                schema_data
            )

        return schemas

    # =========================
    # Write Schemas
    # =========================

    def _write_schemas(self, schemas):

        temporary_path = self.schema_path.with_name(
            self.SCHEMA_FILE + ".tmp"
        )

        data = {
            table_name: schema.to_dict()
            for table_name, schema in schemas.items()
        }

        try:
            with open(
                temporary_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    indent=4,
                    sort_keys=True
                )

                file.flush()

            os.replace(
                temporary_path,
                self.schema_path
            )

        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    # =========================
    # Save Schema
    # =========================

    def save_schema(self, table_name, schema):

        self._validate_table_name(table_name)

        if not isinstance(schema, TableSchema):
            raise ValueError("Invalid table schema")

        if table_name in self.schemas:
            raise FileExistsError(
                f"Schema for table '{table_name}' already exists"
            )

        new_schemas = self.schemas.copy()
        new_schemas[table_name] = schema

        self._write_schemas(new_schemas)

        self.schemas = new_schemas

    # =========================
    # Get Schema
    # =========================

    def get_schema(self, table_name):

        self._validate_table_name(table_name)

        if table_name not in self.schemas:
            raise FileNotFoundError(
                f"Schema for table '{table_name}' does not exist"
            )

        return self.schemas[table_name]

    # =========================
    # Check Schema
    # =========================

    def schema_exists(self, table_name):

        self._validate_table_name(table_name)

        return table_name in self.schemas

    # =========================
    # Drop Schema
    # =========================

    def drop_schema(self, table_name):

        self._validate_table_name(table_name)

        if table_name not in self.schemas:
            raise FileNotFoundError(
                f"Schema for table '{table_name}' does not exist"
            )

        new_schemas = self.schemas.copy()
        del new_schemas[table_name]

        self._write_schemas(new_schemas)

        self.schemas = new_schemas
