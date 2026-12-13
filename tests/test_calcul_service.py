"""Tests du moteur de calcul (bloc A)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from services.calcul_service import (
    LigneBulletin,
    appreciation_pour,
    arrondir_2,
    calculer_mi,
    calculer_ms,
    calculer_moyenne_generale,
    calculer_total_bloc,
    classer,
    distinctions_obtenues,
    evaluer_matiere,
    moyenne_annuelle,
    note_coefficientee,
)

SEUILS_APPREC = [
    {"max": 7, "libelle": "Très faible"},
    {"min": 7, "max": 8, "libelle": "Faible"},
    {"min": 8, "max": 10, "libelle": "Insuffisant"},
    {"min": 10, "max": 12, "libelle": "Passable"},
    {"min": 12, "max": 14, "libelle": "Assez bien"},
    {"min": 14, "max": 16, "libelle": "Bien"},
    {"min": 16, "max": 18, "libelle": "Très bien"},
    {"min": 18, "libelle": "Excellent"},
]

SEUILS_DIST = {
    "tableau_honneur": {"min": 12, "sans_blame_conduite": True},
    "encouragements": {"min": 14},
    "felicitations": {"min": 16},
    "avertissement_travail": {"min": 7, "max_exclu": 9},
    "blame_travail": {"max_exclu": 7},
}


# --- Arrondi ------------------------------------------------------------------

def test_arrondir_2_utilise_round_half_up():
    assert arrondir_2(Decimal("12.345")) == Decimal("12.35")
    assert arrondir_2(Decimal("12.344")) == Decimal("12.34")
    assert arrondir_2(Decimal("12.346")) == Decimal("12.35")


# --- MI -----------------------------------------------------------------------

def test_mi_toutes_notes():
    mi = calculer_mi([Decimal("10"), Decimal("14"), Decimal("16")])
    assert mi == Decimal("40") / Decimal("3")
    assert arrondir_2(mi) == Decimal("13.33")


def test_mi_avec_note_absente():
    assert calculer_mi([Decimal("10"), None, Decimal("14")]) == Decimal("12")


def test_mi_aucune_note():
    assert calculer_mi([None, None]) is None


def test_mi_zero_est_une_note():
    assert calculer_mi([Decimal("0"), Decimal("10")]) == Decimal("5")


# --- MS -----------------------------------------------------------------------

def test_ms_complet():
    assert calculer_ms(Decimal("10"), Decimal("12"), Decimal("14")) == Decimal("12")


def test_ms_manquant():
    assert calculer_ms(None, Decimal("12"), Decimal("14")) is None
    assert calculer_ms(Decimal("10"), None, Decimal("14")) is None
    assert calculer_ms(Decimal("10"), Decimal("12"), None) is None


def test_ms_pas_arrondi_en_interne():
    tiers = Decimal("10") / Decimal("3")
    ms = calculer_ms(tiers, tiers, tiers)
    assert arrondir_2(ms) == Decimal("3.33")


# --- Note coefficientée -------------------------------------------------------

def test_note_coefficientee():
    assert note_coefficientee(Decimal("12"), Decimal("4")) == Decimal("48")
    assert note_coefficientee(Decimal("11.5"), Decimal("2")) == Decimal("23")


# --- Matière ------------------------------------------------------------------

def test_matiere_complete():
    notes = {"I1": Decimal("10"), "I2": Decimal("14"),
             "D1": Decimal("12"), "D2": Decimal("14")}
    r = evaluer_matiere(notes, 2, Decimal("2"), SEUILS_APPREC)
    assert r.complete is True
    assert r.mi == Decimal("12")
    assert arrondir_2(r.ms) == Decimal("12.67")
    assert r.appreciation == "Assez bien"


def test_matiere_incomplete():
    notes = {"I1": Decimal("10"), "I2": None,
             "D1": Decimal("12"), "D2": Decimal("14")}
    r = evaluer_matiere(notes, 2, Decimal("2"), SEUILS_APPREC)
    assert r.complete is False
    assert r.ms is None
    assert r.note_coef is None
    assert r.appreciation == ""


def test_matiere_avec_4_interrogations():
    notes = {"I1": Decimal("10"), "I2": Decimal("12"), "I3": Decimal("14"),
             "I4": Decimal("16"), "D1": Decimal("12"), "D2": Decimal("12")}
    r = evaluer_matiere(notes, 4, Decimal("1"), SEUILS_APPREC)
    assert r.mi == Decimal("13")
    assert r.complete is True


def test_matiere_nombre_interrogations_invalide():
    with pytest.raises(ValueError):
        evaluer_matiere({}, 5, Decimal("1"), SEUILS_APPREC)
    with pytest.raises(ValueError):
        evaluer_matiere({}, 1, Decimal("1"), SEUILS_APPREC)


# --- Totaux de bloc -----------------------------------------------------------

def test_total_bloc_exclut_inapte():
    lignes = [
        LigneBulletin(1, "A", Decimal("2"), Decimal("12")),
        LigneBulletin(2, "A", Decimal("1"), None, exclue=True),   # EPS inapte
        LigneBulletin(3, "A", Decimal("4"), Decimal("10")),
    ]
    t = calculer_total_bloc(lignes)
    assert t.total_coefficients == Decimal("6")
    assert t.total_notes_coefficientees == (
        Decimal("2") * Decimal("12") + Decimal("4") * Decimal("10")
    )
    assert t.moyenne == Decimal("64") / Decimal("6")


def test_total_bloc_exclut_incomplete():
    lignes = [
        LigneBulletin(1, "A", Decimal("2"), Decimal("12")),
        LigneBulletin(2, "A", Decimal("1"), None),
    ]
    t = calculer_total_bloc(lignes)
    assert t.total_coefficients == Decimal("2")
    assert t.moyenne == Decimal("12")


def test_total_bloc_vide():
    t = calculer_total_bloc([])
    assert t.total_coefficients == Decimal("0")
    assert t.moyenne is None


# --- Moyenne générale (conduite incluse) --------------------------------------

def test_moyenne_generale_avec_conduite():
    lignes = [
        LigneBulletin(1, "A", Decimal("4"), Decimal("12")),
        LigneBulletin(2, "B", Decimal("3"), Decimal("10")),
        LigneBulletin(3, "C", Decimal("1"), Decimal("14")),  # conduite
    ]
    mg = calculer_moyenne_generale(lignes)
    assert mg == (Decimal("4") * 12 + Decimal("3") * 10 + Decimal("1") * 14) / Decimal("8")


# --- Moyenne annuelle ---------------------------------------------------------

def test_moyenne_annuelle():
    assert moyenne_annuelle(Decimal("12"), Decimal("14")) == (
        Decimal("12") + Decimal("2") * Decimal("14")
    ) / Decimal("3")


def test_moyenne_annuelle_manquante():
    assert moyenne_annuelle(None, Decimal("12")) is None
    assert moyenne_annuelle(Decimal("12"), None) is None


# --- Classement ---------------------------------------------------------------

def test_classement_ex_aequo():
    rangs = classer([
        (1, Decimal("15")), (2, Decimal("15")),
        (3, Decimal("12")), (4, Decimal("12")),
        (5, Decimal("10")),
    ])
    assert rangs == {1: 1, 2: 1, 3: 3, 4: 3, 5: 5}


def test_classement_ignore_none():
    rangs = classer([(1, Decimal("15")), (2, None), (3, Decimal("10"))])
    assert rangs == {1: 1, 3: 2}


def test_classement_arrondi_avant_comparaison():
    rangs = classer([(1, Decimal("12.344")), (2, Decimal("12.342"))])
    assert rangs == {1: 1, 2: 1}


# --- Appréciation -------------------------------------------------------------

@pytest.mark.parametrize("moyenne, libelle", [
    (Decimal("6.99"), "Très faible"),
    (Decimal("7"), "Faible"),
    (Decimal("7.99"), "Faible"),
    (Decimal("8"), "Insuffisant"),
    (Decimal("9.99"), "Insuffisant"),
    (Decimal("10"), "Passable"),
    (Decimal("11.99"), "Passable"),
    (Decimal("12"), "Assez bien"),
    (Decimal("14"), "Bien"),
    (Decimal("16"), "Très bien"),
    (Decimal("17.99"), "Très bien"),
    (Decimal("18"), "Excellent"),
    (Decimal("20"), "Excellent"),
])
def test_appreciation(moyenne, libelle):
    assert appreciation_pour(moyenne, SEUILS_APPREC) == libelle


def test_appreciation_none():
    assert appreciation_pour(None, SEUILS_APPREC) == ""


# --- Distinctions -------------------------------------------------------------

def test_distinctions_cumul():
    d = distinctions_obtenues(Decimal("17"), a_blame_conduite=False, seuils=SEUILS_DIST)
    assert "Tableau d'honneur" in d
    assert "Encouragements" in d
    assert "Félicitations" in d


def test_distinctions_blame_conduite_bloque_tableau_honneur():
    d = distinctions_obtenues(Decimal("17"), a_blame_conduite=True, seuils=SEUILS_DIST)
    assert "Tableau d'honneur" not in d
    assert "Encouragements" in d
    assert "Félicitations" in d


def test_distinctions_avertissement():
    d = distinctions_obtenues(Decimal("8"), a_blame_conduite=False, seuils=SEUILS_DIST)
    assert "Avertissement travail" in d
    assert "Blâme travail" not in d


def test_distinctions_blame():
    d = distinctions_obtenues(Decimal("6.5"), a_blame_conduite=False, seuils=SEUILS_DIST)
    assert "Blâme travail" in d


def test_distinctions_aucune():
    d = distinctions_obtenues(Decimal("10.5"), a_blame_conduite=False, seuils=SEUILS_DIST)
    assert d == []
