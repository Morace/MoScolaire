"""Accès à la table annee_scolaire."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class AnneeScolaire:
    id: int
    libelle: str
    active: bool


class AnneeScolaireRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def lister(self) -> list[AnneeScolaire]:
        rows = self.conn.execute(
            "SELECT id, libelle, active FROM annee_scolaire ORDER BY libelle"
        ).fetchall()
        return [
            AnneeScolaire(r["id"], r["libelle"], bool(r["active"])) for r in rows
        ]

    def obtenir(self, annee_id: int) -> AnneeScolaire | None:
        row = self.conn.execute(
            "SELECT id, libelle, active FROM annee_scolaire WHERE id = ?",
            (annee_id,),
        ).fetchone()
        return None if row is None else AnneeScolaire(
            row["id"], row["libelle"], bool(row["active"])
        )

    def active(self) -> AnneeScolaire | None:
        row = self.conn.execute(
            "SELECT id, libelle, active FROM annee_scolaire "
            "WHERE active = 1 LIMIT 1"
        ).fetchone()
        return None if row is None else AnneeScolaire(
            row["id"], row["libelle"], True
        )

    def creer(self, libelle: str, active: bool = False) -> AnneeScolaire:
        libelle = libelle.strip()
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO annee_scolaire(libelle, active) VALUES (?, ?)",
                (libelle, 1 if active else 0),
            )
        annee = self.obtenir(cur.lastrowid)
        assert annee is not None
        return annee

    def activer(self, annee_id: int) -> None:
        with self.conn:
            self.conn.execute("UPDATE annee_scolaire SET active = 0")
            self.conn.execute(
                "UPDATE annee_scolaire SET active = 1 WHERE id = ?",
                (annee_id,),
            )
