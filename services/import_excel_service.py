"""Service d'import Excel des élèves."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

from repositories.eleve_repository import EleveRepository
from services.eleve_service import EleveErreur, EleveService

COL_NOM_DEFAUT = 2
COL_PRENOM_DEFAUT = 3
COL_SEXE_DEFAUT = 4

SEXES_VALIDES = {"M", "F"}
NB_LIGNES_SCAN_EN_TETE = 20

ENTETES_NOM = {"nom", "noms", "nom et prenoms"}
ENTETES_PRENOM = {"prenom", "prenoms", "prenom(s)"}
# Ajout de variantes pour le sexe
ENTETES_SEXE = {"sexe", "sexe m/f", "sexe (m/f)", "sexe m f", "genre", "sexe/genre"}
ENTETES_DATE = {"date de naissance", "date naissance", "naissance"}
ENTETES_LIEU = {"lieu de naissance", "lieu naissance"}


def _normaliser_entete(texte: object) -> str:
    if texte is None:
        return ""
    s = unicodedata.normalize("NFKD", str(texte).strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.split())


def _detecter_colonnes_en_tete(
    ligne: tuple,
) -> tuple[int, int, int, int | None, int | None] | None:
    """Retourne (idx_nom, idx_prenom, idx_sexe, idx_date, idx_lieu) en 0-based.

    - None si la ligne ne contient aucun en-tête reconnu.
    - ValueError si Nom/Prénom sont trouvés mais pas Sexe.
    - idx_date / idx_lieu peuvent être None.
    """
    trouves: dict[str, int] = {}
    for idx, cellule in enumerate(ligne):
        entete = _normaliser_entete(cellule)
        if not entete:
            continue
        if entete in ENTETES_NOM and "nom" not in trouves:
            trouves["nom"] = idx
        elif entete in ENTETES_PRENOM and "prenom" not in trouves:
            trouves["prenom"] = idx
        elif entete in ENTETES_SEXE and "sexe" not in trouves:
            trouves["sexe"] = idx
        elif entete in ENTETES_DATE and "date" not in trouves:
            trouves["date"] = idx
        elif entete in ENTETES_LIEU and "lieu" not in trouves:
            trouves["lieu"] = idx

    if not trouves:
        return None
    
    # On exige Nom et Prénom. Le Sexe est facultatif.
    if "nom" not in trouves or "prenom" not in trouves:
        return None

    return (
        trouves["nom"],
        trouves["prenom"],
        trouves.get("sexe"), # <-- Facultatif
        trouves.get("date"),
        trouves.get("lieu"),
    )


def _formater_date(v: object) -> str | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d")
    s = str(v).strip()
    return s or None


@dataclass
class LigneSource:
    ligne_excel: int
    nom: str
    prenom: str
    sexe: str
    date_naissance: str | None = None
    lieu_naissance: str | None = None


@dataclass
class LigneEvaluee:
    source: LigneSource
    erreurs: list[str] = field(default_factory=list)
    doublon_fichier: bool = False
    doublon_classe: bool = False

    @property
    def est_valide(self) -> bool:
        return not self.erreurs

    @property
    def statut(self) -> str:
        if self.erreurs:
            return "Erreur : " + " ; ".join(self.erreurs)
        return "OK"


@dataclass
class RapportImport:
    lignes: list[LigneEvaluee]

    @property
    def valides(self) -> list[LigneEvaluee]:
        return [l for l in self.lignes if l.est_valide]

    @property
    def en_erreur(self) -> list[LigneEvaluee]:
        return [l for l in self.lignes if not l.est_valide]

    @property
    def peut_importer(self) -> bool:
        return bool(self.valides) and not self.en_erreur


class ImportElevesService:
    def __init__(self, eleve_service: EleveService):
        self.eleve_service = eleve_service
        self.repo = EleveRepository(eleve_service.conn)

    def lire_fichier(self, chemin: Path | str) -> list[LigneSource]:
        try:
            wb = load_workbook(filename=str(chemin), read_only=True, data_only=True)
        except Exception as exc:
            raise ValueError(f"Impossible de lire le fichier : {exc}") from exc

        try:
            feuille = wb.active
            if feuille is None:
                raise ValueError("Le classeur ne contient aucune feuille.")

            lignes = [tuple(row) for row in feuille.iter_rows(values_only=True)]
            if not lignes:
                return []

            idx_nom = COL_NOM_DEFAUT - 1
            idx_prenom = COL_PRENOM_DEFAUT - 1
            idx_sexe = COL_SEXE_DEFAUT - 1
            idx_date: int | None = None
            idx_lieu: int | None = None
            debut = 0

            for i, row in enumerate(lignes[:NB_LIGNES_SCAN_EN_TETE]):
                detection = _detecter_colonnes_en_tete(row)
                if detection is not None:
                    idx_nom, idx_prenom, idx_sexe, idx_date, idx_lieu = detection
                    debut = i + 1
                    break

            def cellule(row: tuple, idx: int | None):
                if idx is None or not (0 <= idx < len(row)):
                    return None
                return row[idx]

            sources: list[LigneSource] = []
            for numero_ligne, row in enumerate(lignes[debut:], start=debut + 1):
                b = cellule(row, idx_nom)
                c = cellule(row, idx_prenom)
                d = cellule(row, idx_sexe)
                if self._vide(b) and self._vide(c) and self._vide(d):
                    continue
                sources.append(
                    LigneSource(
                        ligne_excel=numero_ligne,
                        nom=self._texte(b),
                        prenom=self._texte(c),
                        sexe=self._texte(d).upper() if self._texte(d) else "M", # Valeur par défaut si absent
                        date_naissance=_formater_date(cellule(row, idx_date)),
                        lieu_naissance=(
                            self._texte(cellule(row, idx_lieu)) or None
                        ),
                    )
                )
            return sources
        finally:
            wb.close()

    def evaluer(self, sources: list[LigneSource], classe_id: int) -> RapportImport:
        resultats: list[LigneEvaluee] = []
        vus: dict[tuple[str, str], int] = {}

        for src in sources:
            ev = LigneEvaluee(source=src)
            nom = src.nom.strip()
            prenom = src.prenom.strip()
            sexe = src.sexe.strip().upper()

            if not nom:
                ev.erreurs.append("nom manquant")
            if not prenom:
                ev.erreurs.append("prénom manquant")
            
            if not sexe:
                ev.erreurs.append("sexe manquant")
            elif sexe not in SEXES_VALIDES:
                ev.erreurs.append("sexe invalide (attendu M ou F)")

            if not ev.erreurs:
                cle = (nom.lower(), prenom.lower())
                if cle in vus:
                    ev.erreurs.append(f"doublon dans le fichier (ligne {vus[cle]})")
                    ev.doublon_fichier = True
                else:
                    vus[cle] = src.ligne_excel

            if not ev.erreurs:
                if self.repo.existe_doublon(nom, prenom, classe_id):
                    ev.erreurs.append("déjà présent dans cette classe")
                    ev.doublon_classe = True

            resultats.append(ev)

        return RapportImport(lignes=resultats)

    def importer(self, rapport: RapportImport, classe_id: int) -> int:
        if rapport.en_erreur:
            raise ValueError("Import refusé : le rapport contient encore des erreurs.")
        if not rapport.valides:
            raise ValueError("Aucune ligne valide à importer.")

        compteur = 0
        for ev in rapport.valides:
            try:
                self.eleve_service.creer(
                    classe_id=classe_id,
                    nom=ev.source.nom.strip(),
                    prenom=ev.source.prenom.strip(),
                    sexe=ev.source.sexe.strip().upper(),
                    date_naissance=ev.source.date_naissance,
                    lieu_naissance=ev.source.lieu_naissance,
                )
            except EleveErreur as exc:
                raise ValueError(f"Ligne {ev.source.ligne_excel} : {exc}") from exc
            compteur += 1
        return compteur

    @staticmethod
    def _vide(v: object) -> bool:
        return v is None or (isinstance(v, str) and not v.strip())

    @staticmethod
    def _texte(v: object) -> str:
        return "" if v is None else str(v).strip()