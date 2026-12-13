"""Accès à la table classe."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Classe:
    id: int
    nom: str
    niveau: str
    annee_scolaire_id: int
    mode: str  # 'PROFESSEUR_PRINCIPAL' | 'MA_MATIERE'
    matiere_unique_id: int | None


class ClasseRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def lister(self, annee_scolaire_id: int | None = None) -> list[Classe]:
        if annee_scolaire_id is None:
            rows = self.conn.execute(
                "SELECT id, nom, niveau, annee_scolaire_id, mode, matiere_unique_id "
                "FROM classe ORDER BY niveau, nom"
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT id, nom, niveau, annee_scolaire_id, mode, matiere_unique_id "
                "FROM classe WHERE annee_scolaire_id = ? ORDER BY niveau, nom",
                (annee_scolaire_id,),
            ).fetchall()
        return [self._depuis_row(r) for r in rows]

    def obtenir(self, classe_id: int) -> Classe | None:
        row = self.conn.execute(
            "SELECT id, nom, niveau, annee_scolaire_id, mode, matiere_unique_id "
            "FROM classe WHERE id = ?",
            (classe_id,),
        ).fetchone()
        return None if row is None else self._depuis_row(row)

    def creer(
        self,
        nom: str,
        niveau: str,
        annee_scolaire_id: int,
        mode: str,
        matiere_unique_id: int | None,
    ) -> Classe:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO classe"
                "(nom, niveau, annee_scolaire_id, mode, matiere_unique_id) "
                "VALUES (?, ?, ?, ?, ?)",
                (nom, niveau, annee_scolaire_id, mode, matiere_unique_id),
            )
        classe = self.obtenir(cur.lastrowid)
        assert classe is not None
        return classe

    def modifier(
        self,
        classe_id: int,
        nom: str,
        niveau: str,
        mode: str,
        matiere_unique_id: int | None,
    ) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE classe SET nom = ?, niveau = ?, mode = ?, "
                "matiere_unique_id = ? WHERE id = ?",
                (nom, niveau, mode, matiere_unique_id, classe_id),
            )

    def supprimer(self, classe_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM classe WHERE id = ?", (classe_id,))

    def existe_nom(self, nom: str, annee_scolaire_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM classe WHERE nom = ? AND annee_scolaire_id = ?",
            (nom, annee_scolaire_id),
        ).fetchone()
        return row is not None

    @staticmethod
    def _depuis_row(row: sqlite3.Row) -> Classe:
        return Classe(
            id=row["id"],
            nom=row["nom"],
            niveau=row["niveau"],
            annee_scolaire_id=row["annee_scolaire_id"],
            mode=row["mode"],
            matiere_unique_id=row["matiere_unique_id"],
        )
