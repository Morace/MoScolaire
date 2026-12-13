"""Gestion de la version du schéma et application des migrations."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from config import MIGRATIONS_DIR

TABLE_VERSION = "schema_version"


def _table_existe(conn: sqlite3.Connection, nom: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nom,)
    ).fetchone()
    return row is not None


def _assurer_table_version(conn: sqlite3.Connection) -> None:
    if not _table_existe(conn, TABLE_VERSION):
        conn.execute(
            f"CREATE TABLE {TABLE_VERSION} ("
            "  version INTEGER PRIMARY KEY,"
            "  date_application TEXT NOT NULL"
            ")"
        )
        conn.commit()


def version_actuelle(conn: sqlite3.Connection) -> int:
    if not _table_existe(conn, TABLE_VERSION):
        return 0
    row = conn.execute(f"SELECT MAX(version) AS v FROM {TABLE_VERSION}").fetchone()
    return int(row["v"]) if row and row["v"] is not None else 0


def _numero_migration(chemin: Path) -> int | None:
    prefixe = chemin.name.split("_", 1)[0]
    try:
        return int(prefixe)
    except ValueError:
        return None


def appliquer_migrations(conn: sqlite3.Connection) -> int:
    """Applique dans l'ordre les migrations non encore appliquées.

    Retourne la version finale du schéma.
    """
    _assurer_table_version(conn)
    actuelle = version_actuelle(conn)

    fichiers = sorted(
        (f for f in MIGRATIONS_DIR.glob("*.sql") if _numero_migration(f) is not None),
        key=lambda f: _numero_migration(f),
    )

    for fichier in fichiers:
        numero = _numero_migration(fichier)
        if numero <= actuelle:
            continue
        sql = fichier.read_text(encoding="utf-8")
        conn.executescript(sql)
        conn.execute(
            f"INSERT INTO {TABLE_VERSION}(version, date_application) VALUES (?, ?)",
            (numero, datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
        actuelle = numero

    return actuelle
