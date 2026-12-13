"""Moteur de calcul des moyennes scolaires.

Modes par matière :
- note_unique=True : une seule note 'C', MS = cette note.
- mode_interrogations='MI' : MI saisi directement (notes.get('MI')),
  puis MS = (MI + D1 + D2) / 3.
- mode_interrogations='I1_IN' : MI = moyenne des I1..In, puis MS classique.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable, Mapping, Sequence

DEUX_DECIMALES = Decimal("0.01")
TROIS = Decimal("3")


def d(valeur) -> Decimal | None:
    if valeur is None:
        return None
    if isinstance(valeur, Decimal):
        return valeur
    if isinstance(valeur, str):
        v = valeur.strip()
        return None if v == "" else Decimal(v)
    return Decimal(str(valeur))


def arrondir_2(valeur: Decimal) -> Decimal:
    return valeur.quantize(DEUX_DECIMALES, rounding=ROUND_HALF_UP)


def calculer_mi(notes_i: Sequence[Decimal | None]) -> Decimal | None:
    valeurs = [n for n in notes_i if n is not None]
    if not valeurs:
        return None
    return sum(valeurs, Decimal("0")) / Decimal(len(valeurs))


def calculer_ms(
    mi: Decimal | None, d1: Decimal | None, d2: Decimal | None
) -> Decimal | None:
    if mi is None or d1 is None or d2 is None:
        return None
    return (mi + d1 + d2) / TROIS


def note_coefficientee(ms: Decimal, coefficient: Decimal) -> Decimal:
    return ms * coefficient


@dataclass(frozen=True)
class ResultatMatiere:
    mi: Decimal | None
    ms: Decimal | None
    note_coef: Decimal | None
    complete: bool
    appreciation: str


def appreciation_pour(moyenne: Decimal | None, seuils: Sequence[Mapping]) -> str:
    if moyenne is None:
        return ""
    m = arrondir_2(moyenne)
    for seuil in seuils:
        bas = d(seuil.get("min")) if "min" in seuil else None
        haut = d(seuil.get("max")) if "max" in seuil else None
        if (bas is None or m >= bas) and (haut is None or m < haut):
            return str(seuil["libelle"])
    return ""


def evaluer_matiere(
    notes: Mapping[str, Decimal | None],
    nombre_interrogations: int,
    coefficient: Decimal,
    seuils_appreciation: Sequence[Mapping],
    note_unique: bool = False,
    mode_interrogations: str = "I1_IN",
) -> ResultatMatiere:
    if note_unique:
        valeur = notes.get("C")
        if valeur is None:
            return ResultatMatiere(None, None, None, False, "")
        return ResultatMatiere(
            mi=valeur,
            ms=valeur,
            note_coef=note_coefficientee(valeur, coefficient),
            complete=True,
            appreciation=appreciation_pour(valeur, seuils_appreciation),
        )

    if mode_interrogations == "MI":
        mi = notes.get("MI")
        d1 = notes.get("D1")
        d2 = notes.get("D2")
        complete = mi is not None and d1 is not None and d2 is not None
        ms = calculer_ms(mi, d1, d2) if complete else None
        coef = note_coefficientee(ms, coefficient) if ms is not None else None
        appr = appreciation_pour(ms, seuils_appreciation) if ms is not None else ""
        return ResultatMatiere(mi=mi, ms=ms, note_coef=coef,
                               complete=complete, appreciation=appr)

    if not 2 <= nombre_interrogations <= 4:
        raise ValueError("nombre_interrogations doit être entre 2 et 4")
    cles_i = [f"I{i}" for i in range(1, nombre_interrogations + 1)]
    notes_i = [notes.get(c) for c in cles_i]
    d1 = notes.get("D1")
    d2 = notes.get("D2")
    mi = calculer_mi(notes_i)
    complete = all(n is not None for n in notes_i) and d1 is not None and d2 is not None
    ms = calculer_ms(mi, d1, d2) if complete else None
    coef = note_coefficientee(ms, coefficient) if ms is not None else None
    appr = appreciation_pour(ms, seuils_appreciation) if ms is not None else ""
    return ResultatMatiere(mi=mi, ms=ms, note_coef=coef,
                           complete=complete, appreciation=appr)


@dataclass(frozen=True)
class LigneBulletin:
    matiere_classe_id: int
    groupe: str
    coefficient: Decimal
    ms: Decimal | None
    exclue: bool = False


@dataclass(frozen=True)
class TotalBloc:
    total_coefficients: Decimal
    total_notes_coefficientees: Decimal
    moyenne: Decimal | None


def calculer_total_bloc(lignes: Iterable[LigneBulletin]) -> TotalBloc:
    total_coef = Decimal("0")
    total_notes = Decimal("0")
    for ligne in lignes:
        if ligne.exclue or ligne.ms is None:
            continue
        total_coef += ligne.coefficient
        total_notes += ligne.ms * ligne.coefficient
    moyenne = (total_notes / total_coef) if total_coef > 0 else None
    return TotalBloc(total_coef, total_notes, moyenne)


def calculer_moyenne_generale(lignes: Iterable[LigneBulletin]) -> Decimal | None:
    return calculer_total_bloc(lignes).moyenne


def moyenne_annuelle(m1: Decimal | None, m2: Decimal | None) -> Decimal | None:
    if m1 is None or m2 is None:
        return None
    return (m1 + Decimal("2") * m2) / TROIS


def classer(resultats: Sequence[tuple]) -> dict:
    valides = [(id_, arrondir_2(m)) for id_, m in resultats if m is not None]
    valides.sort(key=lambda t: t[1], reverse=True)
    rangs: dict = {}
    rang_courant = 1
    for i, (id_, m) in enumerate(valides):
        if i > 0 and m < valides[i - 1][1]:
            rang_courant = i + 1
        rangs[id_] = rang_courant
    return rangs


def distinctions_obtenues(
    moyenne: Decimal | None,
    a_blame_conduite: bool,
    seuils: Mapping,
) -> list[str]:
    if moyenne is None:
        return []
    m = arrondir_2(moyenne)

    def mn(cle: str) -> Decimal | None:
        return d(seuils.get(cle, {}).get("min"))

    def mx(cle: str) -> Decimal | None:
        return d(seuils.get(cle, {}).get("max_exclu"))

    res: list[str] = []
    if "tableau_honneur" in seuils:
        mini = mn("tableau_honneur")
        sans_blame = bool(seuils["tableau_honneur"].get("sans_blame_conduite", False))
        if mini is not None and m >= mini and (not sans_blame or not a_blame_conduite):
            res.append("Tableau d'honneur")
    if "encouragements" in seuils:
        mini = mn("encouragements")
        if mini is not None and m >= mini:
            res.append("Encouragements")
    if "felicitations" in seuils:
        mini = mn("felicitations")
        if mini is not None and m >= mini:
            res.append("Félicitations")
    if "avertissement_travail" in seuils:
        mini = mn("avertissement_travail")
        maxi = mx("avertissement_travail")
        if mini is not None and m >= mini and (maxi is None or m < maxi):
            res.append("Avertissement travail")
    if "blame_travail" in seuils:
        maxi = mx("blame_travail")
        if maxi is not None and m < maxi:
            res.append("Blâme travail")
    return res
