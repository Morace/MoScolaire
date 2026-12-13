"""Service de gestion des notes et de l'évaluation par matière."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from decimal import Decimal

from repositories.classe_repository import ClasseRepository
from repositories.eleve_repository import EleveRepository
from repositories.matiere_repository import MatiereClasse, MatiereRepository
from repositories.note_repository import NoteRepository
from repositories.parametre_repository import ParametreRepository
from services.calcul_service import (
    ResultatMatiere,
    arrondir_2,
    d,
    evaluer_matiere,
)
from services.cloture_service import ClotureService

class NoteErreur(Exception):
    pass


TYPES_INTERRO = ("I1", "I2", "I3", "I4")
TYPES_DEVOIRS = ("D1", "D2")
TYPE_CONDUITE = "C"
TYPE_MI_DIRECT = "MI"


@dataclass
class LigneEleve:
    eleve_id: int
    nom: str
    prenom: str
    resultat: ResultatMatiere
    notes: dict[str, Decimal | None]


class NoteService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.note_repo = NoteRepository(conn)
        self.eleve_repo = EleveRepository(conn)
        self.mc_repo = MatiereRepository(conn)
        self.classe_repo = ClasseRepository(conn)
        self.param_repo = ParametreRepository(conn)
        self.cloture_service = ClotureService(conn)

    def _seuils(self) -> list[dict]:
        texte = self.param_repo.obtenir("seuils_appreciation")
        if not texte:
            return []
        return json.loads(texte)

    def types_attendus(self, mc: MatiereClasse) -> tuple[str, ...]:
        if mc.note_unique:
            return (TYPE_CONDUITE,)
        if mc.mode_interrogations == "MI":
            return (TYPE_MI_DIRECT, "D1", "D2")
        return (
            tuple(f"I{i}" for i in range(1, mc.nombre_interrogations + 1))
            + TYPES_DEVOIRS
        )

    def enregistrer(
        self,
        eleve_id: int,
        mc: MatiereClasse,
        semestre: int,
        type_: str,
        texte_valeur: str | None,
        absente: bool = False,
    ) -> None:
        # Vérification du verrouillage
        if self.cloture_service.est_cloture(mc.classe_id, semestre):
            raise NoteErreur("Le semestre est clôturé. Impossible de modifier les notes.")

        if type_ not in self.types_attendus(mc):
            raise NoteErreur(f"Type de note invalide : {type_}.")
        if absente or texte_valeur is None or texte_valeur.strip() == "":
            self.note_repo.upsert(eleve_id, mc.id, semestre, type_, None, True)
            return
        try:
            val = Decimal(texte_valeur.replace(",", ".").strip())
        except Exception:
            raise NoteErreur(f"Valeur de note invalide : {texte_valeur!r}.")
        if val < 0 or val > 20:
            raise NoteErreur("La note doit être entre 0 et 20.")
        self.note_repo.upsert(
            eleve_id, mc.id, semestre, type_, format(val, "f"), False
        )

    def notes_matiere(
        self, mc: MatiereClasse, semestre: int
    ) -> dict[int, dict[str, Decimal | None]]:
        notes = self.note_repo.lister_par_matiere(mc.id, semestre)
        par_eleve: dict[int, dict[str, Decimal | None]] = {}
        for n in notes:
            par_eleve.setdefault(n.eleve_id, {})[n.type] = d(n.valeur)
        return par_eleve

    def notes_eleve(
        self, eleve_id: int, semestre: int
    ) -> dict[int, dict[str, Decimal | None]]:
        notes = self.note_repo.lister_par_eleve(eleve_id, semestre)
        par_mc: dict[int, dict[str, Decimal | None]] = {}
        for n in notes:
            par_mc.setdefault(n.matiere_classe_id, {})[n.type] = d(n.valeur)
        return par_mc

    def evaluer_mc_pour_eleve(
        self, eleve_id: int, mc: MatiereClasse, semestre: int,
        notes: dict[str, Decimal | None] | None = None,
    ) -> ResultatMatiere:
        if notes is None:
            notes = self.notes_eleve(eleve_id, semestre).get(mc.id, {})
        return evaluer_matiere(
            notes,
            mc.nombre_interrogations,
            Decimal(mc.coefficient),
            self._seuils(),
            note_unique=mc.note_unique,
            mode_interrogations=mc.mode_interrogations,
        )

    def evaluer_classe(
        self, classe_id: int, mc: MatiereClasse, semestre: int
    ) -> list[LigneEleve]:
        notes_par_eleve = self.notes_matiere(mc, semestre)
        resultat: list[LigneEleve] = []
        for eleve in self.eleve_repo.lister_par_classe(classe_id):
            notes = notes_par_eleve.get(eleve.id, {})
            r = self.evaluer_mc_pour_eleve(eleve.id, mc, semestre, notes)
            resultat.append(
                LigneEleve(
                    eleve_id=eleve.id,
                    nom=eleve.nom,
                    prenom=eleve.prenom,
                    resultat=r,
                    notes=notes,
                )
            )
        return resultat

    def rangs_matiere(
        self, classe_id: int, mc: MatiereClasse, semestre: int
    ) -> dict[int, int]:
        from services.calcul_service import classer
        lignes = self.evaluer_classe(classe_id, mc, semestre)
        paires = [(l.eleve_id, l.resultat.ms) for l in lignes]
        return classer(paires)

    def notes_manquantes_eleve(
        self, eleve_id: int, classe_id: int, semestre: int
    ) -> list[str]:
        eleve = self.eleve_repo.obtenir(eleve_id)
        if eleve is None or eleve.eleve_special:
            return []
        notes_par_mc = self.notes_eleve(eleve_id, semestre)
        manquantes: list[str] = []
        for mc in self.mc_repo.lister_pour_classe(classe_id):
            mat = self.mc_repo.obtenir_matiere(mc.matiere_id)
            nom = mat.nom if mat else f"#{mc.matiere_id}"
            if eleve.inapte_sport and (
                "eps" in nom.lower() or "sport" in nom.lower()
            ):
                continue
            deja = {
                t: v for t, v in notes_par_mc.get(mc.id, {}).items()
                if v is not None
            }
            for t in self.types_attendus(mc):
                if t not in deja:
                    manquantes.append(f"{nom} ({t})")
        return manquantes
