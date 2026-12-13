"""Service métier : gestion des élèves d'une classe."""
from __future__ import annotations

import sqlite3

from repositories.classe_repository import ClasseRepository
from repositories.eleve_repository import Eleve, EleveRepository

SEXES = {"M", "F"}


class EleveErreur(Exception):
    """Erreur métier remontée à l'UI."""


class EleveService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.repo = EleveRepository(conn)
        self.classe_repo = ClasseRepository(conn)

    def lister(self, classe_id: int) -> list[Eleve]:
        return self.repo.lister_par_classe(classe_id)

    def effectif(self, classe_id: int) -> int:
        return self.repo.compter_par_classe(classe_id)

    def obtenir(self, eleve_id: int) -> Eleve:
        eleve = self.repo.obtenir(eleve_id)
        if eleve is None:
            raise EleveErreur("Élève introuvable.")
        return eleve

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
    ) -> Eleve:
        self._valider(classe_id, nom, prenom, sexe)
        if self.repo.existe_doublon(nom.strip(), prenom.strip(), classe_id):
            raise EleveErreur(
                f"Un élève « {nom.strip()} {prenom.strip()} » existe déjà "
                f"dans cette classe."
            )
        return self.repo.creer(
            classe_id, nom.strip(), prenom.strip(), sexe,
            date_naissance, lieu_naissance,
            redoublant, inapte_sport, eleve_special,
            absences_annuelles_non_justifiees,
        )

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
        eleve = self.obtenir(eleve_id)
        self._valider(eleve.classe_id, nom, prenom, sexe)
        if self.repo.existe_doublon(
            nom.strip(), prenom.strip(), eleve.classe_id, exclu_id=eleve_id
        ):
            raise EleveErreur(
                f"Un autre élève « {nom.strip()} {prenom.strip()} » existe déjà "
                f"dans cette classe."
            )
        self.repo.modifier(
            eleve_id, nom.strip(), prenom.strip(), sexe,
            date_naissance, lieu_naissance,
            redoublant, inapte_sport, eleve_special,
            absences_annuelles_non_justifiees, ordre,
        )

    def supprimer(self, eleve_id: int) -> None:
        self.repo.supprimer(eleve_id)

    def reordonner(self, classe_id: int, ids_ordonnes: list[int]) -> None:
        self.repo.reordonner(classe_id, ids_ordonnes)

    def _valider(
        self, classe_id: int, nom: str, prenom: str, sexe: str
    ) -> None:
        if self.classe_repo.obtenir(classe_id) is None:
            raise EleveErreur("Classe introuvable.")
        if not nom or not nom.strip():
            raise EleveErreur("Le nom est obligatoire.")
        if not prenom or not prenom.strip():
            raise EleveErreur("Le prénom est obligatoire.")
        if sexe not in SEXES:
            raise EleveErreur("Le sexe doit être 'M' ou 'F'.")
