"""Import Excel des notes, avec prise en charge d'un classeur à plusieurs feuilles.

Chaque feuille correspond à une matière. Le nom de la feuille est comparé
aux matières configurées pour la classe. Colonnes reconnues :
- Nom / Prénoms / Matricule (facultatif, ignoré)
- Soit I1..In, D1, D2
- Soit MI (ou « Moy. interro », « Moyenne interro »), D1, D2
- Une seule colonne (ex. « Moy. ») pour les matières en note unique (conduite)
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook

from repositories.eleve_repository import EleveRepository
from repositories.matiere_repository import MatiereClasse, MatiereRepository
from services.note_service import NoteService

NB_LIGNES_SCAN_EN_TETE = 20

# Alias d'en-têtes -> type de note interne
ALIAS_MI = {"mi", "moy. interro", "moy interro", "moyenne interro", "moyenne des interros"}
ALIAS_D1 = {"devoir 1", "d1", "dev 1"}
ALIAS_D2 = {"devoir 2", "d2", "dev 2"}
ALIAS_CONDUITE = {"moy.", "moy", "note", "note conduite", "c"}

# Variantes pour le nom de l'élève
ALIAS_NOM = {"nom", "noms"}
ALIAS_PRENOM = {"prenom", "prenoms", "prenom(s)", "prénoms"}
ALIAS_MATRICULE = {"matricule", "mat."}


def _norm(texte) -> str:
    if texte is None:
        return ""
    s = unicodedata.normalize("NFKD", str(texte).strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.split())


def _meme_feuille(nom_feuille: str, nom_matiere: str) -> bool:
    """Compare un nom de feuille à un nom de matière (tolère accents/casse)."""
    a = _norm(nom_feuille)
    b = _norm(nom_matiere)
    if a == b:
        return True
    # tolère « FRANCAIS COM. ECRITE » vs « Français COM. Écrite »
    return a.replace(" ", "") == b.replace(" ", "")


@dataclass
class LigneNote:
    ligne_excel: int
    nom: str
    prenom: str
    valeurs: dict[str, str | None]
    erreurs: list[str] = field(default_factory=list)

    @property
    def est_valide(self) -> bool:
        return not self.erreurs

    @property
    def statut(self) -> str:
        return "OK" if self.est_valide else "Erreur : " + " ; ".join(self.erreurs)


@dataclass
class RapportImportNotes:
    lignes: list[LigneNote]
    mode_detecte: str
    matiere_classe_id: int
    nom_feuille: str

    @property
    def en_erreur(self) -> list[LigneNote]:
        return [l for l in self.lignes if not l.est_valide]

    @property
    def peut_importer(self) -> bool:
        return not self.en_erreur and bool(self.lignes)


class ImportNotesService:
    def __init__(self, note_service: NoteService):
        self.note_service = note_service
        self.eleve_repo = EleveRepository(note_service.conn)
        self.mc_repo = MatiereRepository(note_service.conn)

    # --- Lecture --------------------------------------------------------

    def lister_feuilles(self, chemin: Path | str) -> list[str]:
        """Retourne les noms des feuilles du classeur (utile pour l'UI)."""
        try:
            wb = load_workbook(filename=str(chemin), read_only=True)
        except Exception as exc:
            raise ValueError(f"Impossible de lire le fichier : {exc}") from exc
        try:
            return list(wb.sheetnames)
        finally:
            wb.close()

    def lire(self, chemin: Path | str, mc: MatiereClasse, classe_id: int) -> RapportImportNotes:
        """Lit la feuille correspondant à la matière `mc`."""
        try:
            wb = load_workbook(filename=str(chemin), read_only=True, data_only=True)
        except Exception as exc:
            raise ValueError(f"Impossible de lire le fichier : {exc}") from exc

        try:
            # Trouver la feuille correspondant à la matière
            nom_matiere = None
            mat = self.mc_repo.obtenir_matiere(mc.matiere_id)
            if mat is not None:
                nom_matiere = mat.nom
            feuille_nom = None
            for nom in wb.sheetnames:
                if nom_matiere and _meme_feuille(nom, nom_matiere):
                    feuille_nom = nom
                    break
            if feuille_nom is None:
                # fallback : si une seule feuille, on l'utilise
                if len(wb.sheetnames) == 1:
                    feuille_nom = wb.sheetnames[0]
                else:
                    raise ValueError(
                        f"Aucune feuille ne correspond à la matière "
                        f"« {nom_matiere} » dans le classeur."
                    )

            feuille = wb[feuille_nom]
            lignes = [tuple(r) for r in feuille.iter_rows(values_only=True)]
            if not lignes:
                return RapportImportNotes([], mode_detecte="", matiere_classe_id=mc.id, nom_feuille=feuille_nom)

            idx = self._detecter_colonnes(lignes, mc)
            mode = idx["mode"]

            # Vérification des conflits avec l'existant
            self._verifier_conflits(mc, mode)

            eleves = {
                (_norm(e.nom), _norm(e.prenom)): e
                for e in self.eleve_repo.lister_par_classe(classe_id)
            }
            resultat: list[LigneNote] = []
            for numero, row in enumerate(lignes[idx["debut"]:], start=idx["debut"] + 1):
                if all(i >= len(row) or self._vide(row[i]) for i in (idx["nom"], idx["prenom"])):
                    continue
                nom = self._texte(row[idx["nom"]]) if idx["nom"] < len(row) else ""
                prenom = self._texte(row[idx["prenom"]]) if idx["prenom"] < len(row) else ""
                valeurs: dict[str, str | None] = {}
                for type_, j in idx["notes"].items():
                    cell = row[j] if j < len(row) else None
                    valeurs[type_] = None if self._vide(cell) else self._texte(cell)
                ligne = LigneNote(ligne_excel=numero, nom=nom, prenom=prenom, valeurs=valeurs)
                for type_, texte in valeurs.items():
                    if texte is None:
                        continue
                    try:
                        val = Decimal(texte.replace(",", "."))
                    except InvalidOperation:
                        ligne.erreurs.append(f"{type_} : valeur invalide")
                        continue
                    if val < 0 or val > 20:
                        ligne.erreurs.append(f"{type_} : hors [0,20]")
                if (_norm(nom), _norm(prenom)) not in eleves:
                    ligne.erreurs.append("élève non trouvé dans la classe")
                resultat.append(ligne)
            return RapportImportNotes(
                resultat, mode_detecte=mode,
                matiere_classe_id=mc.id, nom_feuille=feuille_nom,
            )
        finally:
            wb.close()

    def _detecter_colonnes(self, lignes: list[tuple], mc: MatiereClasse) -> dict:
        for i, row in enumerate(lignes[:NB_LIGNES_SCAN_EN_TETE]):
            normes = [_norm(c) for c in row]
            if not any(n in ALIAS_NOM for n in normes):
                continue
            col_nom = next(j for j, n in enumerate(normes) if n in ALIAS_NOM)
            col_prenom = next(
                (j for j, n in enumerate(normes) if n in ALIAS_PRENOM), None
            )
            if col_prenom is None:
                raise ValueError("Colonne Prénom introuvable dans l'en-tête.")

            col_notes: dict[str, int] = {}
            a_mi = False
            a_i1 = False
            a_conduite = False
            for j, n in enumerate(normes):
                if n in ALIAS_MI:
                    col_notes["MI"] = j
                    a_mi = True
                elif n in {"i1", "i2", "i3", "i4"}:
                    col_notes[n.upper()] = j
                    if n == "i1":
                        a_i1 = True
                elif n in ALIAS_D1:
                    col_notes["D1"] = j
                elif n in ALIAS_D2:
                    col_notes["D2"] = j
                elif n in ALIAS_CONDUITE:
                    col_notes["C"] = j
                    a_conduite = True

            if not col_notes:
                raise ValueError("Aucune colonne de note reconnue dans l'en-tête.")

            # Décider du mode
            if mc.note_unique:
                if not a_conduite:
                    raise ValueError(
                        f"La matière « {mc.id} » attend une colonne "
                        f"« Moy. » ou « Note » (note unique)."
                    )
                mode = "C"
                col_notes = {"C": col_notes["C"]}
            elif a_mi:
                mode = "MI"
                # ne garder que MI, D1, D2
                col_notes = {k: v for k, v in col_notes.items() if k in ("MI", "D1", "D2")}
            elif a_i1:
                mode = "I1_IN"
                col_notes = {k: v for k, v in col_notes.items() if k.startswith("I") or k in ("D1", "D2")}
            else:
                raise ValueError("L'en-tête ne contient ni MI ni I1.")

            return {
                "debut": i + 1,
                "nom": col_nom,
                "prenom": col_prenom,
                "notes": col_notes,
                "mode": mode,
            }
        raise ValueError("Ligne d'en-tête introuvable (Nom / Prénom / notes).")

    def _verifier_conflits(self, mc: MatiereClasse, mode: str) -> None:
        if mc.note_unique:
            if mode != "C":
                raise ValueError("Matière à note unique : seule la colonne « Moy. » est acceptée.")
            return
        if mode == mc.mode_interrogations:
            return
        notes = self.note_service.note_repo.lister_par_matiere(mc.id, 1)
        notes += self.note_service.note_repo.lister_par_matiere(mc.id, 2)
        if mode == "MI":
            incompatibles = [n for n in notes if n.type.startswith("I")]
        else:
            incompatibles = [n for n in notes if n.type == "MI"]
        if incompatibles:
            raise ValueError(
                "Impossible de basculer le mode : des notes d'un autre "
                "mode existent déjà pour cette matière. Supprime-les d'abord."
            )

    # --- Import ---------------------------------------------------------

    def importer(
        self, rapport: RapportImportNotes, mc: MatiereClasse,
        classe_id: int, semestre: int, matiere_service,
    ) -> int:
        if rapport.en_erreur:
            raise ValueError("Import refusé : le rapport contient des erreurs.")
        eleves = {
            (_norm(e.nom), _norm(e.prenom)): e
            for e in self.eleve_repo.lister_par_classe(classe_id)
        }

        # Bascule de mode si nécessaire
        if not mc.note_unique and mc.mode_interrogations != rapport.mode_detecte:
            matiere_service.configurer_matiere_classe(
                mc.id, mc.coefficient, mc.nombre_interrogations,
                mc.enseignant, note_unique=mc.note_unique,
                mode_interrogations=rapport.mode_detecte,
            )
            mc = self.note_service.mc_repo.obtenir_matiere_classe(mc.id)

        nb = 0
        for ligne in rapport.lignes:
            eleve = eleves.get((_norm(ligne.nom), _norm(ligne.prenom)))
            if eleve is None:
                raise ValueError(f"Ligne {ligne.ligne_excel} : élève introuvable.")
            for type_, texte in ligne.valeurs.items():
                self.note_service.enregistrer(
                    eleve.id, mc, semestre, type_, texte,
                    absente=texte is None,
                )
            nb += 1
        return nb

    @staticmethod
    def _vide(v) -> bool:
        return v is None or (isinstance(v, str) and not v.strip())

    @staticmethod
    def _texte(v) -> str:
        return "" if v is None else str(v).strip()