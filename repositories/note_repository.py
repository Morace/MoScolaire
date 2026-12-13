"""Accès à la table note."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    id: int
    eleve_id: int
    matiere_classe_id: int
    semestre: int
    type: str
    valeur: str | None
    absente: bool


class NoteRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def lister_par_matiere(
        self, matiere_classe_id: int, semestre: int
    ) -> list[Note]:
        rows = self.conn.execute(
            "SELECT * FROM note WHERE matiere_classe_id = ? AND semestre = ?",
            (matiere_classe_id, semestre),
        ).fetchall()
        return [self._depuis_row(r) for r in rows]

    def lister_par_eleve(
        self, eleve_id: int, semestre: int
    ) -> list[Note]:
        rows = self.conn.execute(
            "SELECT * FROM note WHERE eleve_id = ? AND semestre = ?",
            (eleve_id, semestre),
        ).fetchall()
        return [self._depuis_row(r) for r in rows]

    def obtenir(
        self, eleve_id: int, matiere_classe_id: int, semestre: int, type_: str
    ) -> Note | None:
        row = self.conn.execute(
            "SELECT * FROM note WHERE eleve_id = ? AND matiere_classe_id = ? "
            "AND semestre = ? AND type = ?",
            (eleve_id, matiere_classe_id, semestre, type_),
        ).fetchone()
        return None if row is None else self._depuis_row(row)

    def upsert(
        self,
        eleve_id: int,
        matiere_classe_id: int,
        semestre: int,
        type_: str,
        valeur: str | None,
        absente: bool = False,
    ) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO note"
                "(eleve_id, matiere_classe_id, semestre, type, valeur, absente) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(eleve_id, matiere_classe_id, semestre, type) "
                "DO UPDATE SET valeur = excluded.valeur, "
                "absente = excluded.absente",
                (eleve_id, matiere_classe_id, semestre, type_,
                 valeur, int(absente)),
            )

    def supprimer(
        self, eleve_id: int, matiere_classe_id: int, semestre: int, type_: str
    ) -> None:
        with self.conn:
            self.conn.execute(
                "DELETE FROM note WHERE eleve_id = ? AND matiere_classe_id = ? "
                "AND semestre = ? AND type = ?",
                (eleve_id, matiere_classe_id, semestre, type_),
            )

    @staticmethod
    def _depuis_row(row: sqlite3.Row) -> Note:
        return Note(
            id=row["id"],
            eleve_id=row["eleve_id"],
            matiere_classe_id=row["matiere_classe_id"],
            semestre=row["semestre"],
            type=row["type"],
            valeur=row["valeur"],
            absente=bool(row["absente"]),
        )
