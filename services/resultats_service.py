"""Classements, statistiques, distinctions, récapitulatifs de classe."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from decimal import Decimal

from repositories.classe_repository import Classe, ClasseRepository
from repositories.eleve_repository import Eleve, EleveRepository
from repositories.matiere_repository import (
    Matiere,
    MatiereClasse,
    MatiereRepository,
)
from repositories.parametre_repository import ParametreRepository
from services.calcul_service import (
    LigneBulletin,
    ResultatMatiere,
    arrondir_2,
    calculer_moyenne_generale,
    calculer_total_bloc,
    classer,
    distinctions_obtenues,
    evaluer_matiere,
    moyenne_annuelle,
)
from services.note_service import NoteService


@dataclass
class ResultatMatiereEleve:
    mc: MatiereClasse
    matiere: Matiere
    resultat: ResultatMatiere
    rang: int | None
    exclue: bool
    notes: dict[str, Decimal | None] = field(default_factory=dict)


@dataclass
class ResultatEleve:
    eleve: Eleve
    resultats: dict[int, ResultatMatiereEleve]
    moyenne_generale: Decimal | None
    rang: int | None
    total_coef: Decimal
    total_notes: Decimal
    distinctions: list[str] = field(default_factory=list)
    a_blame_conduite: bool = False


@dataclass
class StatsMatiere:
    mc: MatiereClasse
    matiere: Matiere
    effectif: int
    moyenne: Decimal | None
    minimum: Decimal | None
    maximum: Decimal | None
    taux_reussite: Decimal | None
    ecart_type: Decimal | None


@dataclass
class StatsClasse:
    effectif: int
    moyenne_generale: Decimal | None
    taux_reussite: Decimal | None
    taux_reussite_garcons: Decimal | None
    taux_reussite_filles: Decimal | None


@dataclass
class RecapMeilleurDernier:
    premier_garcon: ResultatEleve | None = None
    premiere_fille: ResultatEleve | None = None
    dernier_garcon: ResultatEleve | None = None
    derniere_fille: ResultatEleve | None = None


class ResultatsService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.classe_repo = ClasseRepository(conn)
        self.eleve_repo = EleveRepository(conn)
        self.mc_repo = MatiereRepository(conn)
        self.param_repo = ParametreRepository(conn)
        self.note_service = NoteService(conn)

    def _moyenne_passage(self) -> Decimal:
        texte = self.param_repo.obtenir("moyenne_passage", "10")
        try:
            return Decimal(texte or "10")
        except Exception:
            return Decimal("10")

    def _seuils_appreciation(self) -> list[dict]:
        texte = self.param_repo.obtenir("seuils_appreciation")
        return json.loads(texte) if texte else []

    def _seuils_distinctions(self) -> dict:
        texte = self.param_repo.obtenir("seuils_distinctions")
        return json.loads(texte) if texte else {}

    def _a_blame_conduite(self, eleve_id: int, semestre: int) -> bool:
        row = self.conn.execute(
            "SELECT blame_conduite FROM discipline WHERE eleve_id = ? AND semestre = ?",
            (eleve_id, semestre),
        ).fetchone()
        return bool(row["blame_conduite"]) if row is not None else False

    @staticmethod
    def _est_eps(nom: str) -> bool:
        n = nom.lower()
        return "eps" in n or "sport" in n

    def calculer_classe(self, classe_id: int, semestre: int) -> list[ResultatEleve]:
        classe = self.classe_repo.obtenir(classe_id)
        if classe is None:
            return []
        eleves = self.eleve_repo.lister_par_classe(classe_id)
        matieres = self.mc_repo.lister_pour_classe(classe_id)
        noms = {m.id: m for m in self.mc_repo.lister_matieres()}
        seuils_appr = self._seuils_appreciation()

        resultats_par_eleve: dict[int, dict[int, ResultatMatiereEleve]] = {
            e.id: {} for e in eleves
        }
        for eleve in eleves:
            notes_par_mc = self.note_service.notes_eleve(eleve.id, semestre)
            for mc in matieres:
                mat = noms.get(mc.matiere_id)
                if mat is None:
                    continue
                notes = notes_par_mc.get(mc.id, {})
                r = evaluer_matiere(
                    notes, mc.nombre_interrogations, Decimal(mc.coefficient),
                    seuils_appr, note_unique=mc.note_unique,
                    mode_interrogations=mc.mode_interrogations,
                )
                exclue = eleve.inapte_sport and self._est_eps(mat.nom)
                resultats_par_eleve[eleve.id][mc.id] = ResultatMatiereEleve(
                    mc=mc, matiere=mat, resultat=r, rang=None, exclue=exclue, notes=notes,
                )

        for mc in matieres:
            paires = []
            for eleve in eleves:
                r = resultats_par_eleve[eleve.id].get(mc.id)
                if r is None or r.exclue: continue
                paires.append((eleve.id, r.resultat.ms))
            rangs = classer(paires)
            for eleve in eleves:
                r = resultats_par_eleve[eleve.id].get(mc.id)
                if r is not None:
                    r.rang = rangs.get(eleve.id)

        resultats = []
        for eleve in eleves:
            lignes = []
            for mc in matieres:
                r = resultats_par_eleve[eleve.id].get(mc.id)
                if r is None: continue
                lignes.append(LigneBulletin(
                    matiere_classe_id=mc.id, groupe=r.matiere.groupe,
                    coefficient=Decimal(mc.coefficient), ms=r.resultat.ms, exclue=r.exclue,
                ))
            moyenne = calculer_moyenne_generale(lignes)
            total = calculer_total_bloc(lignes)
            a_blame = self._a_blame_conduite(eleve.id, semestre)
            dist = distinctions_obtenues(moyenne, a_blame, self._seuils_distinctions())
            resultats.append(ResultatEleve(
                eleve=eleve, resultats=resultats_par_eleve[eleve.id],
                moyenne_generale=moyenne, rang=None,
                total_coef=total.total_coefficients, 
                total_notes=total.total_notes_coefficientees, # <-- CORRIGÉ ICI
                distinctions=dist, a_blame_conduite=a_blame,
            ))

        rangs_generaux = classer([(r.eleve.id, r.moyenne_generale) for r in resultats])
        for r in resultats:
            r.rang = rangs_generaux.get(r.eleve.id)
        return resultats

    def calculer_annuel(self, classe_id: int) -> dict[int, tuple[Decimal | None, int | None]]:
        """Calcule la moyenne annuelle et le rang annuel pour chaque élève.
        Retourne {eleve_id: (moyenne_annuelle, rang)}.
        """
        res_s1 = self.calculer_classe(classe_id, 1)
        res_s2 = self.calculer_classe(classe_id, 2)
        
        moyennes = []
        for r1 in res_s1:
            r2 = next((r for r in res_s2 if r.eleve.id == r1.eleve.id), None)
            ma = moyenne_annuelle(r1.moyenne_generale, r2.moyenne_generale) if r2 else None
            moyennes.append((r1.eleve.id, ma))
            
        rangs = classer(moyennes)
        return {eid: (moy, rangs.get(eid)) for eid, moy in moyennes}

    def stats_classe(self, classe_id: int, semestre: int) -> StatsClasse:
        resultats = self.calculer_classe(classe_id, semestre)
        valides = [r for r in resultats if r.moyenne_generale is not None]
        effectif = len(valides)
        if effectif == 0:
            return StatsClasse(0, None, None, None, None)
        
        moyenne = sum((r.moyenne_generale for r in valides), Decimal("0")) / Decimal(effectif)
        seuil = self._moyenne_passage()
        reussites = sum(1 for r in valides if r.moyenne_generale >= seuil)
        taux = (Decimal(reussites * 100) / Decimal(effectif)) if effectif else None

        garcons = [r for r in valides if r.eleve.sexe == "M"]
        if garcons:
            r_g = sum(1 for r in garcons if r.moyenne_generale >= seuil)
            taux_g = Decimal(r_g * 100) / Decimal(len(garcons))
        else:
            taux_g = None

        filles = [r for r in valides if r.eleve.sexe == "F"]
        if filles:
            r_f = sum(1 for r in filles if r.moyenne_generale >= seuil)
            taux_f = Decimal(r_f * 100) / Decimal(len(filles))
        else:
            taux_f = None

        return StatsClasse(effectif, moyenne, taux, taux_g, taux_f)

    def stats_matiere(self, classe_id: int, mc_id: int, semestre: int) -> StatsMatiere | None:
        mc = self.mc_repo.obtenir_matiere_classe(mc_id)
        if mc is None: return None
        mat = self.mc_repo.obtenir_matiere(mc.matiere_id)
        if mat is None: return None
        eleves = self.eleve_repo.lister_par_classe(classe_id)
        seuils = self._seuils_appreciation()
        valeurs = []
        for e in eleves:
            if e.inapte_sport and self._est_eps(mat.nom): continue
            notes = self.note_service.notes_eleve(e.id, semestre).get(mc.id, {})
            r = evaluer_matiere(
                notes, mc.nombre_interrogations, Decimal(mc.coefficient),
                seuils, note_unique=mc.note_unique, mode_interrogations=mc.mode_interrogations
            )
            if r.ms is not None:
                valeurs.append(r.ms)
        return self._calculer_stats(mc, mat, valeurs)

    def _calculer_stats(self, mc: MatiereClasse, mat: Matiere, valeurs: list[Decimal]) -> StatsMatiere:
        if not valeurs:
            return StatsMatiere(mc, mat, 0, None, None, None, None, None)
        n = len(valeurs)
        moyenne = sum(valeurs, Decimal("0")) / Decimal(n)
        minimum = min(valeurs)
        maximum = max(valeurs)
        seuil = self._moyenne_passage()
        reussites = sum(1 for v in valeurs if v >= seuil)
        taux = Decimal(reussites * 100) / Decimal(n)
        if n < 2:
            ecart = None
        else:
            variance = sum(((v - moyenne) ** 2 for v in valeurs), Decimal("0")) / Decimal(n)
            ecart = variance.sqrt() if variance >= 0 else None
        return StatsMatiere(mc, mat, n, moyenne, minimum, maximum, taux, ecart)

    def recap_meilleur_dernier(self, classe_id: int, semestre: int) -> RecapMeilleurDernier:
        resultats = self.calculer_classe(classe_id, semestre)
        avec_moyenne = [r for r in resultats if r.moyenne_generale is not None]
        if not avec_moyenne: return RecapMeilleurDernier()

        def trier(lst):
            return sorted(lst, key=lambda r: arrondir_2(r.moyenne_generale), reverse=True)

        garcons = trier([r for r in avec_moyenne if r.eleve.sexe == "M"])
        filles = trier([r for r in avec_moyenne if r.eleve.sexe == "F"])
        return RecapMeilleurDernier(
            premier_garcon=garcons[0] if garcons else None,
            premiere_fille=filles[0] if filles else None,
            dernier_garcon=garcons[-1] if garcons else None,
            derniere_fille=filles[-1] if filles else None,
        )

    def eleves_en_difficulte(self, classe_id: int, semestre: int) -> list[ResultatEleve]:
        seuil = self._moyenne_passage()
        return [
            r for r in self.calculer_classe(classe_id, semestre)
            if r.moyenne_generale is not None and arrondir_2(r.moyenne_generale) < seuil
        ]

    def tableau_honneur(self, classe_id: int, semestre: int) -> list[ResultatEleve]:
        return [
            r for r in self.calculer_classe(classe_id, semestre)
            if "Tableau d'honneur" in r.distinctions
        ]
