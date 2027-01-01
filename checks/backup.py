"""Backup SQLite consistente e restauração de ensaio em um arquivo isolado."""

import argparse
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def copy_database(source: Path, target: Path):
    uri = source.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as original:
        if not original.execute("SELECT 1 FROM django_migrations LIMIT 1").fetchone():
            raise ValueError("Banco sem migrações")
        target.touch(mode=0o600, exist_ok=False)
        try:
            with closing(sqlite3.connect(target)) as copy:
                original.backup(copy)
                if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Falha de integridade")
                if copy.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("Referência inválida")
                return {
                    table: copy.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    for table in ("obras_job", "obras_proposal", "obras_payment")
                }
        except Exception:
            target.unlink(missing_ok=True)
            raise


def backup(source, target):
    counts = copy_database(source, target)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        restored = copy_database(target, Path(folder) / "ensaio.sqlite3")
        if restored != counts:
            raise ValueError("Contagens divergentes após restauração")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origem", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    backup(args.origem, args.destino)
    print("Cópia e restauração verificadas.")
