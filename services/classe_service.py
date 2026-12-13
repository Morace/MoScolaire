"""Service métier : gestion des classes."""
from __future__ import annotations

import sqlite3
from decimal import Decimal, InvalidOperation

from repositories.classe_repository import Classe, ClasseRepository
from repositories.matiere_repository import MatiereRepository

MODES = {"PROFESSEUR_PRINCIPAL", "MA_MATIERE"}
GROUPES = {"A", "B", "C"}


class ClasseErreur(Exception):
    """Erreur métier remontée à l'UI."""


class ClasseService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.repo = ClasseRepository(conn)
        self.matiere_repo = MatiereRepository(conn)

    def lister(self, annee_scolaire_id: int | None = None) -> list[Classe]:
        return self.repo.lister(annee_scolaire_id)

    def obtenir(self, classe_id: int) -> Classe:
        classe = self.repo.obtenir(classe_id)
        if classe is None:
            raise ClasseErreur("Classe introuvable.")
        return classe

    def creer(
        self,
        nom: str,
        niveau: str,
        annee_scolaire_id: int,
        mode: str,
        matiere_unique_id: int | None = None,
    ) -> Classe:
        self._valider(nom, niveau, mode, matiere_unique_id)
        if self.repo.existe_nom(nom.strip(), annee_scolaire_id):
            raise ClasseErreur(
                f"Une classe « {nom.strip()} » existe déjà pour cette année."
            )
        return self.repo.creer(
            nom.strip(), niveau.strip(), annee_scolaire_id, mode,
            matiere_unique_id if mode == "MA_MATIERE" else None,
        )

    def modifier(
        self,
        classe_id: int,
        nom: str,
        niveau: str,
        mode: str,
        matiere_unique_id: int | None = None,
    ) -> None:
        self._valider(nom, niveau, mode, matiere_unique_id)
        self.repo.modifier(
            classe_id, nom.strip(), niveau.strip(), mode,
            matiere_unique_id if mode == "MA_MATIERE" else None,
        )

    def supprimer(self, classe_id: int) -> None:
        self.repo.supprimer(classe_id)

    def _valider(
        self,
        nom: str,
        niveau: str,
        mode: str,
        matiere_unique_id: int | None,
    ) -> None:
        if not nom or not nom.strip():
            raise ClasseErreur("Le nom de la classe est obligatoire.")
        if not niveau or not niveau.strip():
            raise ClasseErreur("Le niveau de la classe est obligatoire.")
        if mode not in MODES:
            raise ClasseErreur(f"Mode de classe invalide : {mode}.")
        if mode == "MA_MATIERE":
            if matiere_unique_id is None:
                raise ClasseErreur(
                    "En mode « Ma matière seulement », une matière est obligatoire."
                )
            if self.matiere_repo.obtenir_matiere(matiere_unique_id) is None:
                raise ClasseErreur("Matière introuvable.")
