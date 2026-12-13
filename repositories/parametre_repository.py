"""Accès à la table paramètre (clé/valeur, stockage texte)."""
from __future__ import annotations

import sqlite3


class ParametreRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def obtenir(self, cle: str, defaut: str | None = None) -> str | None:
        row = self.conn.execute(
            "SELECT valeur FROM parametre WHERE cle = ?", (cle,)
        ).fetchone()
        return defaut if row is None else row["valeur"]

    def definir(self, cle: str, valeur: str) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO parametre(cle, valeur) VALUES (?, ?) "
                "ON CONFLICT(cle) DO UPDATE SET valeur = excluded.valeur",
                (cle, valeur),
            )
