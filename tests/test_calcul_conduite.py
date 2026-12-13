"""Tests conduite : matière à note unique."""
from __future__ import annotations

from decimal import Decimal

from services.calcul_service import (
    LigneBulletin,
    calculer_moyenne_generale,
    evaluer_matiere,
)

SEUILS = [{"min": 18, "libelle": "Excellent"}, {"min": 10, "max": 18, "libelle": "Passable"}]


def test_conduite_note_unique():
    r = evaluer_matiere(
        {"C": Decimal("15")}, nombre_interrogations=0,
        coefficient=Decimal("1"), seuils_appreciation=SEUILS,
        note_unique=True,
    )
    assert r.complete
    assert r.ms == Decimal("15")
    assert r.note_coef == Decimal("15")


def test_conduite_absente():
    r = evaluer_matiere(
        {}, nombre_interrogations=0, coefficient=Decimal("1"),
        seuils_appreciation=SEUILS, note_unique=True,
    )
    assert not r.complete
    assert r.ms is None


def test_conduite_zero_est_une_note():
    r = evaluer_matiere(
        {"C": Decimal("0")}, nombre_interrogations=0,
        coefficient=Decimal("1"), seuils_appreciation=SEUILS,
        note_unique=True,
    )
    assert r.complete
    assert r.ms == Decimal("0")


def test_conduite_dans_moyenne_generale():
    lignes = [
        LigneBulletin(1, "A", Decimal("4"), Decimal("12")),
        LigneBulletin(2, "C", Decimal("1"), Decimal("15")),
    ]
    mg = calculer_moyenne_generale(lignes)
    # (4*12 + 1*15) / 5 = 63 / 5 = 12.6
    assert mg == Decimal("63") / Decimal("5")
