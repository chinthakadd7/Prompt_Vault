"""SQLite connection, schema creation, persistent data location and backups."""
import os
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

APP_NAME = "PromptVault"
DEFAULT_CATEGORIES = [
    "Coding & Development",
    "AI & Machine Learning",
    "Research",
    "Documentation",
    "Learning & Education",
    "Business",
    "General",
]


def resource_path(relative: str) -> Path:
    """Resolve a bundled file both in development and inside a PyInstaller exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative


def app_data_dir() -> Path:
    """Persistent per-user folder (never the temporary PyInstaller extraction dir)."""
    override = os.environ.get("PROMPTVAULT_DATA_DIR")
    if override:
        base = Path(override)
    else:
        root = os.environ.get("APPDATA") or str(Path.home() / ".local" / "share")
        base = Path(root) / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Database:
    def __init__(self, path: "str | Path | None" = None):
        self.path = Path(path) if path else app_data_dir() / "promptvault.db"
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        if str(self.path) != ":memory:":
            self.conn.execute("PRAGMA journal_mode = WAL")
        self._init_schema()

    def _init_schema(self) -> None:
        schema = resource_path("database/schema.sql").read_text(encoding="utf-8")
        self.conn.executescript(schema)
        self.conn.execute("PRAGMA user_version = 1")
        seeded = self.conn.execute(
            "SELECT 1 FROM settings WHERE setting_key = 'defaults_seeded'"
        ).fetchone()
        if not seeded:  # seed once, so deleted defaults never come back
            for name in DEFAULT_CATEGORIES:
                self.conn.execute(
                    "INSERT OR IGNORE INTO categories (name, created_at) VALUES (?, ?)",
                    (name, now_iso()),
                )
            self.conn.execute(
                "INSERT INTO settings (setting_key, setting_value) VALUES ('defaults_seeded', '1')"
            )
        self.conn.commit()

    @contextmanager
    def transaction(self):
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def backup_to(self, folder: "str | Path", keep: int = 10) -> Path:
        """Write a consistent timestamped copy of the database and prune old backups."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"PromptVault_backup_{datetime.now():%Y%m%d_%H%M%S}.db"
        dest = sqlite3.connect(str(target))
        try:
            self.conn.backup(dest)
        finally:
            dest.close()
        for old in sorted(folder.glob("PromptVault_backup_*.db"), reverse=True)[keep:]:
            try:
                old.unlink()
            except OSError:
                pass
        return target

    def close(self) -> None:
        self.conn.close()
