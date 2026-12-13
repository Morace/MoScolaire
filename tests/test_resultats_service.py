"""Tests du service de résultats."""
from __future__ import annotations

from decimal import Decimal

import pytest

from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from repositories.annee_scolaire_repository import AnneeScolaireRepository
from services.classe_service import ClasseService
from services.eleve_service import EleveService
from services.matiere_service import MatiereService
from services.note_service import NoteService
from services.resultats_service import ResultatsService


@pytest.fixture()
def ctx(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    inserer_parametres_par_defaut(conn)
    annee = AnneeScolaireRepository(conn).active()
    classe = ClasseService(conn).creer(
        "6e A", "6e", annee.id, "PROFESSEUR_PRINCIPAL"
    )
    ms = MatiereService(conn)
    fr = ms.creer_matiere("Français", "A")
    maths = ms.creer_matiere("Maths", "B")
    conduite = ms.creer_matiere("Conduite", "C")
    eps = ms.creer_matiere("EPS", "A")
    mc_fr = ms.lier_a_classe(classe.id, fr.id, 4, 2, "M. Dossou")
    mc_maths = ms.lier_a_classe(classe.id, maths.id, 4, 2, "Mme X")
    mc_conduite = ms.lier_a_classe(
        classe.id, conduite.id, 1, 2, None, note_unique=True
    )
    mc_eps = ms.lier_a_classe(classe.id, eps.id, 1, 2)

    es = EleveService(conn)
    e1 = es.creer(classe.id, "Dossou", "Anicet", "M")
    e2 = es.creer(classe.id, "Sossou", "Bénédicte", "F")
    e3 = es.creer(classe.id, "Ahou", "Bertrand", "M")

    note_service = NoteService(conn)

    def remplir(eleve_id, mc, type_, valeur):
        note_service.enregistrer(eleve_id, mc, 1, type_, valeur)

    # e1 (garçon) : 14/16/15/15 français, 12/14/15/14 maths, conduite 14
    remplir(e1.id, mc_fr, "I1", "14"); remplir(e1.id, mc_fr, "I2", "16")
    remplir(e1.id, mc_fr, "D1", "15"); remplir(e1.id, mc_fr, "D2", "15")
    remplir(e1.id, mc_maths, "I1", "12"); remplir(e1.id, mc_maths, "I2", "14")
    remplir(e1.id, mc_maths, "D1", "15"); remplir(e1.id, mc_maths, "D2", "14")
    remplir(e1.id, mc_conduite, "C", "14")
    remplir(e1.id, mc_eps, "I1", "15"); remplir(e1.id, mc_eps, "I2", "15")
    remplir(e1.id, mc_eps, "D1", "15"); remplir(e1.id, mc_eps, "D2", "15")

    # e2 (fille) : moyennes plus basses
    remplir(e2.id, mc_fr, "I1", "8"); remplir(e2.id, mc_fr, "I2", "9")
    remplir(e2.id, mc_fr, "D1", "8"); remplir(e2.id, mc_fr, "D2", "9")
    remplir(e2.id, mc_maths, "I1", "7"); remplir(e2.id, mc_maths, "I2", "8")
    remplir(e2.id, mc_maths, "D1", "8"); remplir(e2.id, mc_maths, "D2", "8")
    remplir(e2.id, mc_conduite, "C", "12")
    remplir(e2.id, mc_eps, "I1", "10"); remplir(e2.id, mc_eps, "I2", "10")
    remplir(e2.id, mc_eps, "D1", "10"); remplir(e2.id, mc_eps, "D2", "10")

    # e3 (garçon) : très faible
    remplir(e3.id, mc_fr, "I1", "5"); remplir(e3.id, mc_fr, "I2", "6")
    remplir(e3.id, mc_fr, "D1", "5"); remplir(e3.id, mc_fr, "D2", "6")
    remplir(e3.id, mc_maths, "I1", "6"); remplir(e3.id, mc_maths, "I2", "6")
    remplir(e3.id, mc_maths, "D1", "5"); remplir(e3.id, mc_maths, "D2", "6")
    remplir(e3.id, mc_conduite, "C", "8")
    remplir(e3.id, mc_eps, "I1", "8"); remplir(e3.id, mc_eps, "I2", "8")
    remplir(e3.id, mc_eps, "D1", "8"); remplir(e3.id, mc_eps, "D2", "8")

    yield {
        "conn": conn, "classe": classe, "eleves": [e1, e2, e3],
        "mc_fr": mc_fr, "mc_maths": mc_maths, "mc_conduite": mc_conduite,
        "mc_eps": mc_eps,
        "service": ResultatsService(conn),
    }
    conn.close()


def test_classement_general(ctx):
    resultats = ctx["service"].calculer_classe(ctx["classe"].id, 1)
    par_id = {r.eleve.id: r for r in resultats}
    e1, e2, e3 = ctx["eleves"]
    # Moyenne e1 > e2 > e3
    assert par_id[e1.id].rang == 1
    assert par_id[e2.id].rang == 2
    assert par_id[e3.id].rang == 3


def test_classement_par_matiere(ctx):
    resultats = ctx["service"].calculer_classe(ctx["classe"].id, 1)
    par_id = {r.eleve.id: r for r in resultats}
    e1, e2, e3 = ctx["eleves"]
    rm1 = par_id[e1.id].resultats[ctx["mc_fr"].id]
    rm3 = par_id[e3.id].resultats[ctx["mc_fr"].id]
    assert rm1.rang == 1
    assert rm3.rang == 3


def test_ex_aequo(ctx):
    """Modifier e2 pour qu'elle ait la même moyenne que e1."""
    note = NoteService(ctx["conn"])
    # e2 devient égale à e1 en français, maths, conduite et EPS
    for mc, notes in [
        (ctx["mc_fr"], [("I1","14"),("I2","16"),("D1","15"),("D2","15")]),
        (ctx["mc_maths"], [("I1","12"),("I2","14"),("D1","15"),("D2","14")]),
        (ctx["mc_conduite"], [("C","14")]),
        (ctx["mc_eps"], [("I1","15"),("I2","15"),("D1","15"),("D2","15")]),
    ]:
        for t, v in notes:
            note.enregistrer(ctx["eleves"][1].id, mc, 1, t, v)
    resultats = ctx["service"].calculer_classe(ctx["classe"].id, 1)
    par_id = {r.eleve.id: r for r in resultats}
    e1, e2, e3 = ctx["eleves"]
    assert par_id[e1.id].rang == 1
    assert par_id[e2.id].rang == 1
    assert par_id[e3.id].rang == 3


def test_stats_matiere(ctx):
    stats = ctx["service"].stats_matiere(
        ctx["classe"].id, ctx["mc_fr"].id, 1
    )
    assert stats is not None
    assert stats.effectif == 3
    # MS fr : e1 = (14+16)/2=15 ; (15+15+15)/3=15 -> MS=15
    #          e2 = (8+9)/2=8.5 ; (8.5+8+9)/3 = 8.5 -> MS=8.5
    #          e3 = (5+6)/2=5.5 ; (5.5+5+6)/3 = 5.5
    assert stats.minimum == Decimal("5.5")
    assert stats.maximum == Decimal("15")
    # Moyenne = (15 + 8.5 + 5.5) / 3 = 29/3 = 9.666...
    assert abs(stats.moyenne - Decimal("29") / Decimal("3")) < Decimal("0.0001")
    # Taux : 1 sur 3 a MS >= 10 -> 33.333...%
    assert abs(stats.taux_reussite - Decimal("100") / Decimal("3")) < Decimal("0.01")
    assert stats.ecart_type is not None and stats.ecart_type > 0


def test_eps_exclue_si_inapte(ctx):
    """Rendre e1 inapte : sa moyenne générale ne compte plus l'EPS."""
    e1 = ctx["eleves"][0]
    with ctx["conn"]:
        ctx["conn"].execute(
            "UPDATE eleve SET inapte_sport = 1 WHERE id = ?", (e1.id,)
        )
    resultats = ctx["service"].calculer_classe(ctx["classe"].id, 1)
    par_id = {r.eleve.id: r for r in resultats}
    r_e1 = par_id[e1.id]
    rm_eps = r_e1.resultats[ctx["mc_eps"].id]
    assert rm_eps.exclue is True
    # Le coefficient EPS ne doit pas figurer dans le total
    assert r_e1.total_coef == Decimal("4") + Decimal("4") + Decimal("1")


def test_recap_meilleur_dernier(ctx):
    recap = ctx["service"].recap_meilleur_dernier(ctx["classe"].id, 1)
    e1, e2, e3 = ctx["eleves"]
    assert recap.premier_garcon is not None
    assert recap.premier_garcon.eleve.id == e1.id
    assert recap.premiere_fille is not None
    assert recap.premiere_fille.eleve.id == e2.id
    assert recap.dernier_garcon is not None
    assert recap.dernier_garcon.eleve.id == e3.id
    assert recap.derniere_fille is not None
    assert recap.derniere_fille.eleve.id == e2.id


def test_eleves_en_difficulte(ctx):
    lignes = ctx["service"].eleves_en_difficulte(ctx["classe"].id, 1)
    ids = [r.eleve.id for r in lignes]
    e1, e2, e3 = ctx["eleves"]
    assert e3.id in ids
    assert e1.id not in ids


def test_tableau_honneur(ctx):
    # e1 a moyenne > 12 avec conduite 14, sans blâme
    lignes = ctx["service"].tableau_honneur(ctx["classe"].id, 1)
    ids = [r.eleve.id for r in lignes]
    e1 = ctx["eleves"][0]
    assert e1.id in ids


def test_mode_ma_matiere_sans_moyenne_generale(ctx):
    """Mode MA_MATIERE : pas de classement général dans l'UI, mais le service
    continue de calculer ; on vérifie juste que le service répond."""
    annee = AnneeScolaireRepository(ctx["conn"]).active()
    ms = MatiereService(ctx["conn"])
    fr = next(
        m for m in ms.lister_matieres() if m.nom == "Français"
    )
    c2 = ClasseService(ctx["conn"]).creer(
        "6e B", "6e", annee.id, "MA_MATIERE", fr.id
    )
    resultats = ctx["service"].calculer_classe(c2.id, 1)
    assert resultats == []  # aucun élève
