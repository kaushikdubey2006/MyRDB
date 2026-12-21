import json
import os
import re
from pathlib import Path
from engine.schema_manager import SchemaManager

from config import DATABASE_EXTENSION
from storage.page_manager import PageManager


class TableManager:

    CATALOG_FILE = "catalog.json"

    def __init__(self, database_path):

        self.database_path = Path(database_path)

        if not self.database_path.is_dir():
            raise FileNotFoundError(
                "Database directory does not exist"
            )

        self.tables_dir = self.database_path / "tables"
        self.tables_dir.mkdir(exist_ok=True)

        self.catalog_path = (
            self.database_path / self.CATALOG_FILE
        )

        self._page_managers = {}

        if not self.catalog_path.exists():
            self._write_catalog({})

        self.catalog = self._load_catalog()
        self.schema_manager = SchemaManager(self.database_path)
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
    # Load Catalog
    # =========================

    def _load_catalog(self):

        try:
            with open(self.catalog_path, "r", encoding="utf-8") as file:
                catalog = json.load(file)

        except json.JSONDecodeError as error:
            raise ValueError(
                "Table catalog is corrupted"
            ) from error

        if not isinstance(catalog, dict):
            raise ValueError("Invalid table catalog format")

        for table_name, file_name in catalog.items():

            self._validate_table_name(table_name)

            expected_file = table_name + DATABASE_EXTENSION

            if file_name != expected_file:
                raise ValueError(
                    f"Invalid storage mapping for table '{table_name}'"
                )

        return catalog

    # =========================
    # Save Catalog
    # =========================

    def _write_catalog(self, catalog):

        temporary_path = self.catalog_path.with_name(
            self.CATALOG_FILE + ".tmp"
        )

        try:
            with open(
                temporary_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    catalog,
                    file,
                    indent=4,
                    sort_keys=True
                )

                file.flush()

            os.replace(
                temporary_path,
                self.catalog_path
            )

        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    # =========================
    # Create Table
    # =========================
    def create_table(self, name, schema=None):

        self._validate_table_name(name)

        if name in self.catalog:
            raise FileExistsError(
                f"Table '{name}' already exists"
            )

        file_name = name + DATABASE_EXTENSION
        table_file = self.tables_dir / file_name

        if table_file.exists():
            raise FileExistsError(
                f"Storage file for table '{name}' already exists"
            )

        new_catalog = self.catalog.copy()
        new_catalog[name] = file_name

        with open(table_file, "xb"):
            pass

        schema_saved = False

        try:
            manager = PageManager(table_file)

            if schema is not None:
                self.schema_manager.save_schema(name, schema)
                schema_saved = True

            self._write_catalog(new_catalog)

        except Exception:
            if schema_saved:
                self.schema_manager.drop_schema(name)

            table_file.unlink(missing_ok=True)
            raise

        self.catalog = new_catalog
        self._page_managers[name] = manager

        return manager



    # =========================
    # Open Table
    # =========================

    def open_table(self, name):

        self._validate_table_name(name)

        if name not in self.catalog:
            raise FileNotFoundError(
                f"Table '{name}' does not exist"
            )

        if name in self._page_managers:
            return self._page_managers[name]

        table_file = (
            self.tables_dir / self.catalog[name]
        )

        if not table_file.is_file():
            raise FileNotFoundError(
                f"Storage file for table '{name}' is missing"
            )

        manager = PageManager(table_file)
        self._page_managers[name] = manager

        return manager

    # =========================
    # Check Table
    # =========================

    def table_exists(self, name):

        self._validate_table_name(name)
        return name in self.catalog

    # =========================
    # List Tables
    # =========================

    def list_tables(self):

        return sorted(self.catalog.keys())

    # =========================
    # Drop Table
    # =========================

    def drop_table(self, name):

        self._validate_table_name(name)

        if name not in self.catalog:
            raise FileNotFoundError(
                f"Table '{name}' does not exist"
            )

        table_file = (
            self.tables_dir / self.catalog[name]
        )

        temporary_file = table_file.with_name(
            table_file.name + ".deleting"
        )

        if temporary_file.exists():
            raise FileExistsError(
                "Temporary deletion file already exists"
            )

        new_catalog = self.catalog.copy()
        del new_catalog[name]

        schema_exists = self.schema_manager.schema_exists(name)

        old_schema = None

        if schema_exists:
            old_schema = self.schema_manager.get_schema(name)

        if table_file.exists():
            table_file.rename(temporary_file)

        try:
            if schema_exists:
                self.schema_manager.drop_schema(name)

            self._write_catalog(new_catalog)

        except Exception:
            if schema_exists and not self.schema_manager.schema_exists(name):
                self.schema_manager.save_schema(name, old_schema)

            if temporary_file.exists():
                temporary_file.rename(table_file)

            raise

        self.catalog = new_catalog
        self._page_managers.pop(name, None)

        if temporary_file.exists():
            temporary_file.unlink()
