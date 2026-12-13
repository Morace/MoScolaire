"""Accès aux tables matiere et matiere_classe."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Matiere:
    id: int
    nom: str
    groupe: str


@dataclass(frozen=True)
class MatiereClasse:
    id: int
    classe_id: int
    matiere_id: int
    coefficient: str
    nombre_interrogations: int
    enseignant: str | None
    note_unique: bool = False
    mode_interrogations: str = "I1_IN"


class MatiereRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def lister_matieres(self) -> list[Matiere]:
        rows = self.conn.execute(
            "SELECT id, nom, groupe FROM matiere ORDER BY nom"
        ).fetchall()
        return [Matiere(r["id"], r["nom"], r["groupe"]) for r in rows]

    def obtenir_matiere(self, matiere_id: int) -> Matiere | None:
        row = self.conn.execute(
            "SELECT id, nom, groupe FROM matiere WHERE id = ?", (matiere_id,)
        ).fetchone()
        return None if row is None else Matiere(row["id"], row["nom"], row["groupe"])

    def creer_matiere(self, nom: str, groupe: str) -> Matiere:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO matiere(nom, groupe) VALUES (?, ?)",
                (nom.strip(), groupe),
            )
        mat = self.obtenir_matiere(cur.lastrowid)
        assert mat is not None
        return mat

    def supprimer_matiere(self, matiere_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM matiere WHERE id = ?", (matiere_id,))

    def lister_pour_classe(self, classe_id: int) -> list[MatiereClasse]:
        rows = self.conn.execute(
            "SELECT id, classe_id, matiere_id, coefficient, "
            "nombre_interrogations, enseignant, note_unique, mode_interrogations "
            "FROM matiere_classe WHERE classe_id = ? ORDER BY matiere_id",
            (classe_id,),
        ).fetchall()
        return [self._depuis_row(r) for r in rows]

    def obtenir_matiere_classe(self, mc_id: int) -> MatiereClasse | None:
        row = self.conn.execute(
            "SELECT id, classe_id, matiere_id, coefficient, "
            "nombre_interrogations, enseignant, note_unique, mode_interrogations "
            "FROM matiere_classe WHERE id = ?",
            (mc_id,),
        ).fetchone()
        return None if row is None else self._depuis_row(row)

    def lier_a_classe(
        self,
        classe_id: int,
        matiere_id: int,
        coefficient: str,
        nombre_interrogations: int,
        enseignant: str | None,
        note_unique: int = 0,
        mode_interrogations: str = "I1_IN",
    ) -> MatiereClasse:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO matiere_classe"
                "(classe_id, matiere_id, coefficient, nombre_interrogations, "
                " enseignant, note_unique, mode_interrogations) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (classe_id, matiere_id, coefficient, nombre_interrogations,
                 enseignant, note_unique, mode_interrogations),
            )
        mc = self.obtenir_matiere_classe(cur.lastrowid)
        assert mc is not None
        return mc

    def configurer_matiere_classe(
        self,
        mc_id: int,
        coefficient: str,
        nombre_interrogations: int,
        enseignant: str | None,
        note_unique: int = 0,
        mode_interrogations: str = "I1_IN",
    ) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE matiere_classe SET coefficient = ?, "
                "nombre_interrogations = ?, enseignant = ?, "
                "note_unique = ?, mode_interrogations = ? "
                "WHERE id = ?",
                (coefficient, nombre_interrogations, enseignant,
                 note_unique, mode_interrogations, mc_id),
            )

    def supprimer_liaison(self, mc_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM matiere_classe WHERE id = ?", (mc_id,))

    @staticmethod
    def _depuis_row(row: sqlite3.Row) -> MatiereClasse:
        return MatiereClasse(
            id=row["id"],
            classe_id=row["classe_id"],
            matiere_id=row["matiere_id"],
            coefficient=row["coefficient"],
            nombre_interrogations=row["nombre_interrogations"],
            enseignant=row["enseignant"],
            note_unique=bool(row["note_unique"]) if "note_unique" in row.keys() else False,
            mode_interrogations=(
                row["mode_interrogations"]
                if "mode_interrogations" in row.keys() else "I1_IN"
            ),
        )
