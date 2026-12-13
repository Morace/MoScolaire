"""Accès à la table eleve."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Eleve:
    id: int
    classe_id: int
    nom: str
    prenom: str
    sexe: str  # 'M' | 'F'
    date_naissance: str | None
    lieu_naissance: str | None
    redoublant: bool
    inapte_sport: bool
    eleve_special: bool
    absences_annuelles_non_justifiees: str | None
    ordre: int | None


class EleveRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def lister_par_classe(self, classe_id: int) -> list[Eleve]:
        rows = self.conn.execute(
            "SELECT * FROM eleve WHERE classe_id = ? "
            "ORDER BY COALESCE(ordre, 999999), nom, prenom",
            (classe_id,),
        ).fetchall()
        return [self._depuis_row(r) for r in rows]

    def obtenir(self, eleve_id: int) -> Eleve | None:
        row = self.conn.execute(
            "SELECT * FROM eleve WHERE id = ?", (eleve_id,)
        ).fetchone()
        return None if row is None else self._depuis_row(row)

    def compter_par_classe(self, classe_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM eleve WHERE classe_id = ?", (classe_id,)
        ).fetchone()
        return int(row["n"])

    def existe_doublon(
        self, nom: str, prenom: str, classe_id: int, exclu_id: int | None = None
    ) -> bool:
        if exclu_id is None:
            row = self.conn.execute(
                "SELECT 1 FROM eleve WHERE classe_id = ? "
                "AND LOWER(nom) = LOWER(?) AND LOWER(prenom) = LOWER(?)",
                (classe_id, nom, prenom),
            ).fetchone()
        else:
            row = self.conn.execute(
                "SELECT 1 FROM eleve WHERE classe_id = ? AND id <> ? "
                "AND LOWER(nom) = LOWER(?) AND LOWER(prenom) = LOWER(?)",
                (classe_id, exclu_id, nom, prenom),
            ).fetchone()
        return row is not None

    def prochain_ordre(self, classe_id: int) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(MAX(ordre), 0) AS m FROM eleve WHERE classe_id = ?",
            (classe_id,),
        ).fetchone()
        return int(row["m"]) + 1

    def creer(
        self,
        classe_id: int,
        nom: str,
        prenom: str,
        sexe: str,
        date_naissance: str | None = None,
        lieu_naissance: str | None = None,
        redoublant: bool = False,
        inapte_sport: bool = False,
        eleve_special: bool = False,
        absences_annuelles_non_justifiees: str | None = None,
        ordre: int | None = None,
    ) -> Eleve:
        if ordre is None:
            ordre = self.prochain_ordre(classe_id)
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO eleve"
                "(classe_id, nom, prenom, sexe, date_naissance, lieu_naissance, "
                " redoublant, inapte_sport, eleve_special, "
                " absences_annuelles_non_justifiees, ordre) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    classe_id, nom, prenom, sexe,
                    date_naissance, lieu_naissance,
                    int(redoublant), int(inapte_sport), int(eleve_special),
                    absences_annuelles_non_justifiees, ordre,
                ),
            )
        eleve = self.obtenir(cur.lastrowid)
        assert eleve is not None
        return eleve

    def modifier(
        self,
        eleve_id: int,
        nom: str,
        prenom: str,
        sexe: str,
        date_naissance: str | None,
        lieu_naissance: str | None,
        redoublant: bool,
        inapte_sport: bool,
        eleve_special: bool,
        absences_annuelles_non_justifiees: str | None,
        ordre: int | None,
    ) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE eleve SET nom = ?, prenom = ?, sexe = ?, "
                "date_naissance = ?, lieu_naissance = ?, redoublant = ?, "
                "inapte_sport = ?, eleve_special = ?, "
                "absences_annuelles_non_justifiees = ?, ordre = ? "
                "WHERE id = ?",
                (
                    nom, prenom, sexe, date_naissance, lieu_naissance,
                    int(redoublant), int(inapte_sport), int(eleve_special),
                    absences_annuelles_non_justifiees, ordre, eleve_id,
                ),
            )

    def supprimer(self, eleve_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM eleve WHERE id = ?", (eleve_id,))

    def reordonner(self, classe_id: int, ids_ordonnes: list[int]) -> None:
        with self.conn:
            for position, eleve_id in enumerate(ids_ordonnes, start=1):
                self.conn.execute(
                    "UPDATE eleve SET ordre = ? WHERE id = ? AND classe_id = ?",
                    (position, eleve_id, classe_id),
                )

    @staticmethod
    def _depuis_row(row: sqlite3.Row) -> Eleve:
        return Eleve(
            id=row["id"],
            classe_id=row["classe_id"],
            nom=row["nom"],
            prenom=row["prenom"],
            sexe=row["sexe"],
            date_naissance=row["date_naissance"],
            lieu_naissance=row["lieu_naissance"],
            redoublant=bool(row["redoublant"]),
            inapte_sport=bool(row["inapte_sport"]),
            eleve_special=bool(row["eleve_special"]),
            absences_annuelles_non_justifiees=row["absences_annuelles_non_justifiees"],
            ordre=row["ordre"],
        )
