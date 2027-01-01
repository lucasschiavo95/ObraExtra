import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from unittest import TestCase

from .backup import backup


class BackupTest(TestCase):
    def test_restore_and_protect_existing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "original"
            target = Path(folder) / "backup"
            with closing(sqlite3.connect(source)) as conn:
                conn.execute("PRAGMA journal_mode=WAL")
                for table in [
                    "django_migrations",
                    "obras_job",
                    "obras_proposal",
                    "obras_payment",
                ]:
                    conn.execute(f"CREATE TABLE {table}(value TEXT)")
                    conn.execute(f"INSERT INTO {table} VALUES ('amostra')")
                conn.commit()
                backup(source, target)
                with self.assertRaises(FileExistsError):
                    backup(source, target)
                conn.execute("DELETE FROM obras_payment")
                conn.commit()
            with closing(sqlite3.connect(target)) as copy:
                self.assertEqual(
                    copy.execute("SELECT value FROM obras_payment").fetchone(),
                    ("amostra",),
                )
