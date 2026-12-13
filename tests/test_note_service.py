"""Tests du service de notes."""
from __future__ import annotations

from decimal import Decimal

import pytest

from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from repositories.annee_scolaire_repository import AnneeScolaireRepository
from services.classe_service import ClasseService
from services.eleve_service import EleveService
from services.matiere_service import MatiereService
from services.note_service import NoteErreur, NoteService


@pytest.fixture()
def ctx(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    inserer_parametres_par_defaut(conn)
    annee = AnneeScolaireRepository(conn).active()
    classe = ClasseService(conn).creer(
        "6e A", "6e", annee.id, "PROFESSEUR_PRINCIPAL"
    )
    ms = MatiereService(conn)
    francais = ms.creer_matiere("Français", "A")
    conduite = ms.creer_matiere("Conduite", "C")
    maths = ms.creer_matiere("Maths", "B")
    mc_fr = ms.lier_a_classe(classe.id, francais.id, 4, 3, "M. Dossou")
    mc_cd = ms.lier_a_classe(
        classe.id, conduite.id, 1, 2, None, note_unique=True
    )
    mc_maths = ms.lier_a_classe(
        classe.id, maths.id, 3, 2, "Mme X", mode_interrogations="MI"
    )
    es = EleveService(conn)
    e1 = es.creer(classe.id, "Dossou", "Anicet", "M")
    e2 = es.creer(classe.id, "Sossou", "Bénédicte", "F")
    yield {
        "conn": conn, "classe": classe, "eleves": [e1, e2],
        "mc_fr": mc_fr, "mc_cd": mc_cd, "mc_maths": mc_maths,
        "service": NoteService(conn),
    }
    conn.close()


def test_types_attendus_francais(ctx):
    assert ctx["service"].types_attendus(ctx["mc_fr"]) == (
        "I1", "I2", "I3", "D1", "D2"
    )


def test_types_attendus_conduite(ctx):
    assert ctx["service"].types_attendus(ctx["mc_cd"]) == ("C",)


def test_types_attendus_mi_direct(ctx):
    assert ctx["service"].types_attendus(ctx["mc_maths"]) == ("MI", "D1", "D2")


def test_enregistrer_note(ctx):
    e = ctx["eleves"][0]
    ctx["service"].enregistrer(e.id, ctx["mc_fr"], 1, "I1", "12")
    notes = ctx["service"].notes_matiere(ctx["mc_fr"], 1)
    assert notes[e.id]["I1"] == Decimal("12")


def test_enregistrer_type_invalide(ctx):
    e = ctx["eleves"][0]
    with pytest.raises(NoteErreur):
        ctx["service"].enregistrer(e.id, ctx["mc_fr"], 1, "X", "12")


def test_enregistrer_hors_bareme(ctx):
    e = ctx["eleves"][0]
    with pytest.raises(NoteErreur):
        ctx["service"].enregistrer(e.id, ctx["mc_fr"], 1, "I1", "25")


def test_enregistrer_conduite(ctx):
    e = ctx["eleves"][0]
    ctx["service"].enregistrer(e.id, ctx["mc_cd"], 1, "C", "15")
    lignes = ctx["service"].evaluer_classe(ctx["classe"].id, ctx["mc_cd"], 1)
    l = next(l for l in lignes if l.eleve_id == e.id)
    assert l.resultat.ms == Decimal("15")


def test_mode_mi_direct(ctx):
    e = ctx["eleves"][0]
    ctx["service"].enregistrer(e.id, ctx["mc_maths"], 1, "MI", "14")
    ctx["service"].enregistrer(e.id, ctx["mc_maths"], 1, "D1", "12")
    ctx["service"].enregistrer(e.id, ctx["mc_maths"], 1, "D2", "13")
    lignes = ctx["service"].evaluer_classe(ctx["classe"].id, ctx["mc_maths"], 1)
    l = next(l for l in lignes if l.eleve_id == e.id)
    assert l.resultat.mi == Decimal("14")
    assert l.resultat.ms == (
        Decimal("14") + Decimal("12") + Decimal("13")
    ) / Decimal("3")


def test_mode_mi_incomplet(ctx):
    e = ctx["eleves"][0]
    ctx["service"].enregistrer(e.id, ctx["mc_maths"], 1, "MI", "14")
    lignes = ctx["service"].evaluer_classe(ctx["classe"].id, ctx["mc_maths"], 1)
    l = next(l for l in lignes if l.eleve_id == e.id)
    assert l.resultat.ms is None
    assert not l.resultat.complete


def test_matiere_incomplete_exclue(ctx):
    e = ctx["eleves"][0]
    ctx["service"].enregistrer(e.id, ctx["mc_fr"], 1, "I1", "12")
    lignes = ctx["service"].evaluer_classe(ctx["classe"].id, ctx["mc_fr"], 1)
    for l in lignes:
        assert l.resultat.ms is None


def test_calcul_complet(ctx):
    e = ctx["eleves"][0]
    for t, v in [("I1", "10"), ("I2", "14"), ("I3", "12"),
                 ("D1", "12"), ("D2", "12")]:
        ctx["service"].enregistrer(e.id, ctx["mc_fr"], 1, t, v)
    lignes = ctx["service"].evaluer_classe(ctx["classe"].id, ctx["mc_fr"], 1)
    l = next(l for l in lignes if l.eleve_id == e.id)
    assert l.resultat.ms == Decimal("12")


def test_rang_matiere_ex_aequo(ctx):
    e1, e2 = ctx["eleves"]
    for t, v in [("I1", "12"), ("I2", "12"), ("I3", "12"),
                 ("D1", "12"), ("D2", "12")]:
        ctx["service"].enregistrer(e1.id, ctx["mc_fr"], 1, t, v)
        ctx["service"].enregistrer(e2.id, ctx["mc_fr"], 1, t, v)
    rangs = ctx["service"].rangs_matiere(ctx["classe"].id, ctx["mc_fr"], 1)
    assert rangs[e1.id] == 1
    assert rangs[e2.id] == 1


def test_notes_manquantes(ctx):
    e = ctx["eleves"][0]
    manquantes = ctx["service"].notes_manquantes_eleve(
        e.id, ctx["classe"].id, 1
    )
    assert any("I1" in m for m in manquantes)
    assert any("C" in m for m in manquantes)
    assert any("MI" in m for m in manquantes)


def test_notes_manquantes_ei_inapte(ctx):
    """Élève inapte : EPS exclu, mais pas les autres."""
    cid = ctx["classe"].id
    ms = MatiereService(ctx["conn"])
    eps = ms.creer_matiere("EPS", "A")
    ms.lier_a_classe(cid, eps.id, 1, 2)
    # Eleve est un dataclass gelé : on marque l'inaptitude en base.
    with ctx["conn"]:
        ctx["conn"].execute(
            "UPDATE eleve SET inapte_sport = 1 WHERE id = ?",
            (ctx["eleves"][0].id,),
        )
    manquantes = ctx["service"].notes_manquantes_eleve(
        ctx["eleves"][0].id, cid, 1
    )
    assert not any("EPS" in m for m in manquantes)
