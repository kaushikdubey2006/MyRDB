
from pathlib import Path

from config import DATABASE_DIR
from engine.database_manager import DatabaseManager
from engine.table_manager import TableManager


class StorageEngine:

    def __init__(self, database_dir=DATABASE_DIR):

        self.database_manager = DatabaseManager(database_dir)

        self.current_database = None
        self.table_manager = None

        self.current_table = None
        self.page_manager = None

    # =========================
    # Database Operations
    # =========================

    def create_database(self, name):
        return self.database_manager.create_database(name)

    def use_database(self, name):

        database_path = (
            self.database_manager.open_database(name)
        )

        self.table_manager = TableManager(database_path)

        self.current_database = name

        self.current_table = None
        self.page_manager = None

        return database_path

    def list_databases(self):
        return self.database_manager.list_databases()

    def drop_database(self, name):

        if name == self.current_database:
            self.current_database = None
            self.current_table = None
            self.page_manager = None
            self.table_manager = None

        self.database_manager.drop_database(name)

    # =========================
    # Table Operations
    # =========================

    def create_table(self, name):

        self._require_database()

        manager = self.table_manager.create_table(name)

        self.current_table = name
        self.page_manager = manager

        return manager

    def use_table(self, name):

        self._require_database()

        manager = self.table_manager.open_table(name)

        self.current_table = name
        self.page_manager = manager

        return manager

    def list_tables(self):

        self._require_database()

        return self.table_manager.list_tables()

    def drop_table(self, name):

        self._require_database()

        self.table_manager.drop_table(name)

        if name == self.current_table:
            self.current_table = None
            self.page_manager = None

    # =========================
    # Record Operations
    # =========================

    def insert_record(self, record):

        manager = self._require_table()

        return manager.insert_record(record)

    def read_record(self, page_id, slot_id):

        manager = self._require_table()

        return manager.read_record(page_id, slot_id)

    def update_record(self, page_id, slot_id, record):

        manager = self._require_table()

        return manager.update_record(
            page_id,
            slot_id,
            record
        )

    def delete_record(self, page_id, slot_id):

        manager = self._require_table()

        return manager.delete_record(
            page_id,
            slot_id
        )

    # =========================
    # Page Operations
    # =========================

    def save_all_pages(self):

        manager = self._require_table()

        return manager.save_all_pages()

    def get_page_count(self):

        manager = self._require_table()

        return manager.get_page_count()

    def get_all_page_ids(self):

        manager = self._require_table()

        return manager.get_all_page_ids()

    # =========================
    # State Validation
    # =========================

    def _require_database(self):

        if self.table_manager is None:
            raise RuntimeError(
                "No database selected. Use use_database() first"
            )

    def _require_table(self):

        self._require_database()

        if self.page_manager is None:
            raise RuntimeError(
                "No table selected. Use use_table() first"
            )

        return self.page_manager
