"""Tests du bloc C1 : repositories + services classes/élèves/matières."""
from __future__ import annotations

import pytest

from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from repositories.annee_scolaire_repository import AnneeScolaireRepository
from services.classe_service import ClasseErreur, ClasseService
from services.eleve_service import EleveErreur, EleveService
from services.matiere_service import MatiereErreur, MatiereService


@pytest.fixture()
def ctx(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    inserer_parametres_par_defaut(conn)
    annee = AnneeScolaireRepository(conn).active()
    assert annee is not None
    yield {
        "conn": conn,
        "annee": annee,
        "classe_service": ClasseService(conn),
        "matiere_service": MatiereService(conn),
        "eleve_service": EleveService(conn),
    }
    conn.close()


# --- Année scolaire ----------------------------------------------------------

def test_annee_active_au_depart(ctx):
    annee = AnneeScolaireRepository(ctx["conn"]).active()
    assert annee is not None
    assert ctx["annee"].libelle


def test_activer_annee_desactive_autre(ctx):
    repo = AnneeScolaireRepository(ctx["conn"])
    nouvelle = repo.creer("2030-2031")
    repo.activer(nouvelle.id)
    active = repo.active()
    assert active is not None and active.id == nouvelle.id
    rows = ctx["conn"].execute(
        "SELECT COUNT(*) FROM annee_scolaire WHERE active = 1"
    ).fetchone()
    assert rows[0] == 1


# --- Classes -----------------------------------------------------------------

def test_creer_classe_professeur_principal(ctx):
    classe = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    assert classe.id > 0
    assert classe.mode == "PROFESSEUR_PRINCIPAL"
    assert classe.matiere_unique_id is None


def test_creer_classe_ma_matiere_sans_matiere_interdit(ctx):
    with pytest.raises(ClasseErreur):
        ctx["classe_service"].creer(
            "6e B", "6e", ctx["annee"].id, "MA_MATIERE"
        )


def test_creer_classe_ma_matiere_avec_matiere(ctx):
    mat = ctx["matiere_service"].creer_matiere("Mathématiques", "B")
    classe = ctx["classe_service"].creer(
        "6e B", "6e", ctx["annee"].id, "MA_MATIERE", mat.id
    )
    assert classe.mode == "MA_MATIERE"
    assert classe.matiere_unique_id == mat.id


def test_creer_classe_nom_vide_interdit(ctx):
    with pytest.raises(ClasseErreur):
        ctx["classe_service"].creer("", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL")


def test_creer_classe_doublon_interdit(ctx):
    ctx["classe_service"].creer("6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL")
    with pytest.raises(ClasseErreur):
        ctx["classe_service"].creer(
            "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
        )


def test_supprimer_classe(ctx):
    c = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    ctx["classe_service"].supprimer(c.id)
    assert ctx["classe_service"].lister(ctx["annee"].id) == []


# --- Matières par classe -----------------------------------------------------

def test_lier_matiere_a_classe(ctx):
    mat = ctx["matiere_service"].creer_matiere("Français", "A")
    classe = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    mc = ctx["matiere_service"].lier_a_classe(
        classe.id, mat.id, 4, 3, "M. Dossou"
    )
    assert mc.coefficient == "4"
    assert mc.nombre_interrogations == 3
    assert mc.enseignant == "M. Dossou"


def test_lier_matiere_doublon_interdit(ctx):
    mat = ctx["matiere_service"].creer_matiere("Français", "A")
    classe = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    ctx["matiere_service"].lier_a_classe(classe.id, mat.id, 4, 3)
    with pytest.raises(MatiereErreur):
        ctx["matiere_service"].lier_a_classe(classe.id, mat.id, 2, 2)


def test_lier_matiere_coefficient_invalide(ctx):
    mat = ctx["matiere_service"].creer_matiere("Français", "A")
    classe = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    with pytest.raises(MatiereErreur):
        ctx["matiere_service"].lier_a_classe(classe.id, mat.id, 0, 3)
    with pytest.raises(MatiereErreur):
        ctx["matiere_service"].lier_a_classe(classe.id, mat.id, "abc", 3)


def test_lier_matiere_nombre_interrogations_invalide(ctx):
    mat = ctx["matiere_service"].creer_matiere("Français", "A")
    classe = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    for n in (1, 5, "x"):
        with pytest.raises(MatiereErreur):
            ctx["matiere_service"].lier_a_classe(classe.id, mat.id, 4, n)


def test_configurer_matiere_classe(ctx):
    mat = ctx["matiere_service"].creer_matiere("Français", "A")
    classe = ctx["classe_service"].creer(
        "6e A", "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )
    mc = ctx["matiere_service"].lier_a_classe(classe.id, mat.id, 4, 3)
    ctx["matiere_service"].configurer_matiere_classe(mc.id, "2", 4, "Mme X")
    mc2 = ctx["matiere_service"].lister_pour_classe(classe.id)[0]
    assert mc2.coefficient == "2"
    assert mc2.nombre_interrogations == 4
    assert mc2.enseignant == "Mme X"


# --- Élèves ------------------------------------------------------------------

def _creer_classe_pp(ctx, nom="6e A"):
    return ctx["classe_service"].creer(
        nom, "6e", ctx["annee"].id, "PROFESSEUR_PRINCIPAL"
    )


def test_creer_eleve_ordre_auto(ctx):
    c = _creer_classe_pp(ctx)
    e1 = ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "M")
    e2 = ctx["eleve_service"].creer(c.id, "Sossou", "Bénédicte", "F")
    assert e1.ordre == 1
    assert e2.ordre == 2


def test_creer_eleve_sexe_invalide(ctx):
    c = _creer_classe_pp(ctx)
    with pytest.raises(EleveErreur):
        ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "X")


def test_creer_eleve_nom_vide(ctx):
    c = _creer_classe_pp(ctx)
    with pytest.raises(EleveErreur):
        ctx["eleve_service"].creer(c.id, "", "Anicet", "M")


def test_creer_eleve_doublon_interdit(ctx):
    c = _creer_classe_pp(ctx)
    ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "M")
    with pytest.raises(EleveErreur):
        ctx["eleve_service"].creer(c.id, "dossou", "anicet", "M")


def test_doublon_autorise_dans_deux_classes(ctx):
    c1 = _creer_classe_pp(ctx, "6e A")
    c2 = _creer_classe_pp(ctx, "6e B")
    ctx["eleve_service"].creer(c1.id, "Dossou", "Anicet", "M")
    e2 = ctx["eleve_service"].creer(c2.id, "Dossou", "Anicet", "M")
    assert e2.id > 0


def test_modifier_eleve_change_ordre(ctx):
    c = _creer_classe_pp(ctx)
    e = ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "M")
    ctx["eleve_service"].modifier(
        e.id, "Dossou", "Anicet", "M", None, None,
        False, False, False, None, ordre=42,
    )
    assert ctx["eleve_service"].obtenir(e.id).ordre == 42


def test_supprimer_eleve(ctx):
    c = _creer_classe_pp(ctx)
    e = ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "M")
    ctx["eleve_service"].supprimer(e.id)
    assert ctx["eleve_service"].lister(c.id) == []


def test_effectif(ctx):
    c = _creer_classe_pp(ctx)
    assert ctx["eleve_service"].effectif(c.id) == 0
    ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "M")
    ctx["eleve_service"].creer(c.id, "Sossou", "Bénédicte", "F")
    assert ctx["eleve_service"].effectif(c.id) == 2


def test_reordonner_eleves(ctx):
    c = _creer_classe_pp(ctx)
    e1 = ctx["eleve_service"].creer(c.id, "Dossou", "Anicet", "M")
    e2 = ctx["eleve_service"].creer(c.id, "Sossou", "Bénédicte", "F")
    ctx["eleve_service"].reordonner(c.id, [e2.id, e1.id])
    liste = ctx["eleve_service"].lister(c.id)
    assert liste[0].id == e2.id
    assert liste[1].id == e1.id


def test_lister_eleves_tries_par_ordre(ctx):
    c = _creer_classe_pp(ctx)
    for nom, prenom, sexe in [
        ("Zinsou", "Chantal", "F"),
        ("Ahouandjinou", "Bertrand", "M"),
        ("Dossou", "Anicet", "M"),
    ]:
        ctx["eleve_service"].creer(c.id, nom, prenom, sexe)
    liste = ctx["eleve_service"].lister(c.id)
    assert [e.nom for e in liste] == [
        "Zinsou", "Ahouandjinou", "Dossou"
    ]
