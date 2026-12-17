import re
import shutil
from pathlib import Path

from config import DATABASE_DIR


class DatabaseManager:

    def __init__(self, database_dir=DATABASE_DIR):
        self.database_dir = Path(database_dir)
        self.database_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _validate_database_name(name):
        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", name
        ):
            raise ValueError("Invalid database name")

    def get_database_path(self, name):
        self._validate_database_name(name)
        path = self.database_dir / name

        if not path.is_dir():
            raise FileNotFoundError(
                f"Database '{name}' does not exist"
            )

        return path


    def create_database(self, name):
        self._validate_database_name(name)
        path = self.database_dir / name

        if path.exists():
            raise FileExistsError(
                f"Database '{name}' already exists"
            )

        path.mkdir()

        try:
            (path / "tables").mkdir()
        except Exception:
            shutil.rmtree(path, ignore_errors=True)
            raise

        return path

    def open_database(self, name):
        return self.get_database_path(name)

    def database_exists(self, name):
        self._validate_database_name(name)
        return (self.database_dir / name).is_dir()

    def list_databases(self):
        return sorted(
            path.name
            for path in self.database_dir.iterdir()
            if path.is_dir()
            and re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]*", path.name
            )
        )

    def drop_database(self, name):
        path = self.get_database_path(name)
        shutil.rmtree(path)
