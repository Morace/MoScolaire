"""Service métier : matières globales et matières par classe."""
from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation

from repositories.matiere_repository import (
    Matiere,
    MatiereClasse,
    MatiereRepository,
)

GROUPES = {"A", "B", "C"}
MODES_INTERRO = {"I1_IN", "MI"}


class MatiereErreur(Exception):
    pass


def _normaliser_coefficient(valeur) -> str:
    try:
        d = Decimal(str(valeur))
    except (InvalidOperation, ValueError):
        raise MatiereErreur("Coefficient invalide.")
    if d <= 0:
        raise MatiereErreur("Le coefficient doit être strictement positif.")
    return format(d.normalize(), "f")


def _valider_nombre_interrogations(valeur, note_unique: bool) -> int:
    if note_unique:
        return 2
    try:
        n = int(valeur)
    except (TypeError, ValueError):
        raise MatiereErreur("Nombre d'interrogations invalide.")
    if not 2 <= n <= 4:
        raise MatiereErreur("Le nombre d'interrogations doit être entre 2 et 4.")
    return n


def _valider_mode(mode: str, note_unique: bool) -> str:
    if note_unique:
        return "I1_IN"
    if mode not in MODES_INTERRO:
        raise MatiereErreur(f"Mode d'interrogations invalide : {mode}.")
    return mode


class MatiereService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.repo = MatiereRepository(conn)

    def lister_matieres(self) -> list[Matiere]:
        return self.repo.lister_matieres()

    def creer_matiere(self, nom: str, groupe: str) -> Matiere:
        if not nom or not nom.strip():
            raise MatiereErreur("Le nom de la matière est obligatoire.")
        if groupe not in GROUPES:
            raise MatiereErreur("Groupe invalide : attendu A, B ou C.")
        return self.repo.creer_matiere(nom.strip(), groupe)

    def supprimer_matiere(self, matiere_id: int) -> None:
        self.repo.supprimer_matiere(matiere_id)

    def lister_pour_classe(self, classe_id: int) -> list[MatiereClasse]:
        return self.repo.lister_pour_classe(classe_id)

    def lier_a_classe(
        self,
        classe_id: int,
        matiere_id: int,
        coefficient,
        nombre_interrogations,
        enseignant: str | None = None,
        note_unique: bool = False,
        mode_interrogations: str = "I1_IN",
    ) -> MatiereClasse:
        if self.repo.obtenir_matiere(matiere_id) is None:
            raise MatiereErreur("Matière introuvable.")
        coef = _normaliser_coefficient(coefficient)
        n = _valider_nombre_interrogations(nombre_interrogations, note_unique)
        mode = _valider_mode(mode_interrogations, note_unique)
        ens = enseignant.strip() if enseignant and enseignant.strip() else None
        for mc in self.repo.lister_pour_classe(classe_id):
            if mc.matiere_id == matiere_id:
                raise MatiereErreur("Cette matière est déjà liée à cette classe.")
        return self.repo.lier_a_classe(
            classe_id, matiere_id, coef, n, ens, int(note_unique), mode
        )

    def configurer_matiere_classe(
        self,
        mc_id: int,
        coefficient,
        nombre_interrogations,
        enseignant: str | None = None,
        note_unique: bool = False,
        mode_interrogations: str = "I1_IN",
    ) -> None:
        if self.repo.obtenir_matiere_classe(mc_id) is None:
            raise MatiereErreur("Liaison matière/classe introuvable.")
        coef = _normaliser_coefficient(coefficient)
        n = _valider_nombre_interrogations(nombre_interrogations, note_unique)
        mode = _valider_mode(mode_interrogations, note_unique)
        ens = enseignant.strip() if enseignant and enseignant.strip() else None
        self.repo.configurer_matiere_classe(
            mc_id, coef, n, ens, int(note_unique), mode
        )

    def supprimer_liaison(self, mc_id: int) -> None:
        self.repo.supprimer_liaison(mc_id)
