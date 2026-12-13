"""Point d'entrée unique pour ouvrir une connexion SQLite configurée."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from config import DB_PATH
from database.version import appliquer_migrations


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    chemin = Path(db_path) if db_path else DB_PATH
    chemin.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(chemin))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def initialiser_base(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Ouvre la base, applique les migrations, garantit les FK actives.

    Les migrations 002 et 003 recréent la table `note` via
    PRAGMA foreign_keys = OFF/ON. Ce ON final n'est pas fiable avec
    `executescript` (le pragma est sans effet si une transaction est
    encore ouverte). On force donc la réactivation ici, après coup.
    """
    conn = get_connection(db_path)
    appliquer_migrations(conn)

    conn.execute("PRAGMA foreign_keys = ON")
    etat = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    if etat != 1:
        raise RuntimeError(
            "Impossible d'activer les clés étrangères SQLite "
            "(une transaction est peut-être encore ouverte)."
        )
    return conn
