"""Tests du bloc C3 : import Excel élèves."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from repositories.annee_scolaire_repository import AnneeScolaireRepository
from services.classe_service import ClasseService
from services.eleve_service import EleveService
from services.import_excel_service import ImportElevesService, LigneSource


def _creer_xlsx(chemin: Path, lignes: list[tuple]) -> Path:
    wb = Workbook()
    ws = wb.active
    for row in lignes:
        ws.append(list(row))
    wb.save(str(chemin))
    wb.close()
    return chemin


@pytest.fixture()
def ctx(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    inserer_parametres_par_defaut(conn)
    annee = AnneeScolaireRepository(conn).active()
    assert annee is not None
    eleve_service = EleveService(conn)
    classe = ClasseService(conn).creer(
        "6e A", "6e", annee.id, "PROFESSEUR_PRINCIPAL"
    )
    yield {
        "tmp": tmp_path,
        "conn": conn,
        "classe": classe,
        "eleve_service": eleve_service,
        "service": ImportElevesService(eleve_service),
    }
    conn.close()


# --- Fallback B/C/D sans en-tête ----------------------------------------------

def test_lire_fichier_sans_en_tete(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [(1, "Dossou", "Anicet", "M"), (2, "Sossou", "Bénédicte", "F")],
    )
    sources = ctx["service"].lire_fichier(chemin)
    assert len(sources) == 2
    assert sources[0].nom == "Dossou"
    assert sources[0].sexe == "M"
    assert sources[1].prenom == "Bénédicte"


def test_lire_fichier_ignore_lignes_vides(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            (1, "Dossou", "Anicet", "M"),
            (None, None, None, None),
            (3, "Sossou", "Bénédicte", "F"),
        ],
    )
    assert len(ctx["service"].lire_fichier(chemin)) == 2


def test_lire_fichier_inexistant(ctx):
    with pytest.raises(ValueError):
        ctx["service"].lire_fichier(ctx["tmp"] / "absent.xlsx")


def test_lire_fichier_sexe_en_minuscule_normalise(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [(1, "Dossou", "Anicet", "m")],
    )
    assert ctx["service"].lire_fichier(chemin)[0].sexe == "M"


# --- Détection par en-tête ---------------------------------------------------

def test_en_tete_bcd(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("", "Nom", "Prénom", "Sexe"),
            (1, "Dossou", "Anicet", "M"),
            (2, "Sossou", "Bénédicte", "F"),
        ],
    )
    sources = ctx["service"].lire_fichier(chemin)
    assert len(sources) == 2
    assert sources[0].ligne_excel == 2
    assert sources[0].nom == "Dossou"


def test_en_tete_abc(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("Nom", "Prénom", "Sexe"),
            ("Dossou", "Anicet", "M"),
        ],
    )
    sources = ctx["service"].lire_fichier(chemin)
    assert len(sources) == 1
    assert sources[0].ligne_excel == 2


def test_en_tete_colonnes_supplementaires_ignorees(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("N°", "Matricule", "Nom", "Prénom", "Sexe", "Observations"),
            (1, "2130", "Dossou", "Anicet", "M", "RAS"),
        ],
    )
    sources = ctx["service"].lire_fichier(chemin)
    assert len(sources) == 1
    assert sources[0].nom == "Dossou"
    assert sources[0].sexe == "M"


def test_en_tete_sans_accent(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("N°", "Nom", "Prenom", "Sexe"),
            (1, "Dossou", "Anicet", "M"),
        ],
    )
    assert ctx["service"].lire_fichier(chemin)[0].prenom == "Anicet"


def test_en_tete_variantes(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("", "Nom et prénoms", "Prénoms", "Sexe (M/F)"),
            (1, "Dossou", "Anicet", "M"),
        ],
    )
    assert ctx["service"].lire_fichier(chemin)[0].nom == "Dossou"


def test_en_tete_casse_et_espaces(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("", "  NOM  ", " PRENOM ", " sexe "),
            (1, "Dossou", "Anicet", "m"),
        ],
    )
    s = ctx["service"].lire_fichier(chemin)[0]
    assert s.nom == "Dossou"
    assert s.sexe == "M"


def test_en_tete_partiel_leve(ctx):
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [("Nom", "Prénom"), ("Dossou", "Anicet")],
    )
    with pytest.raises(ValueError):
        ctx["service"].lire_fichier(chemin)


def test_en_tete_ligne_tardive(ctx):
    """Titre en ligne 1, ligne 2 vide, en-tête ligne 3."""
    chemin = _creer_xlsx(
        ctx["tmp"] / "eleves.xlsx",
        [
            ("Liste des élèves – 6e M2 – CEG3 OUIDAH – 2026-2027",),
            (None,),
            ("N°", "Matricule", "Nom", "Prénom(s)", "Sexe"),
            (1, "2130325061310", "ABOUTA-AGONDO", "Nazaria Edwige", "F"),
        ],
    )
    sources = ctx["service"].lire_fichier(chemin)
    assert len(sources) == 1
    assert sources[0].ligne_excel == 4
    assert sources[0].nom == "ABOUTA-AGONDO"
    assert sources[0].prenom == "Nazaria Edwige"


# --- Format CEG3 Ouidah (fichier complet) ------------------------------------

def test_fichier_ceg3_ouidah(ctx):
    """Reproduit le format réel : titre, vide, en-tête, dates."""
    chemin = _creer_xlsx(
        ctx["tmp"] / "Liste_6e_M2.xlsx",
        [
            ("Liste des élèves – 6e M2 – CEG3 OUIDAH – Année 2026-2027 "
             "(Effectif : 3)",),
            (None,),
            ("N°", "Matricule", "Nom", "Prénom(s)", "Sexe",
             "Date de naissance", "Lieu de naissance"),
            (1, "2130325061310", "ABOUTA-AGONDO", "Nazaria Edwige",
             "F", datetime(2013, 12, 27), "Comè"),
            (2, "2161024007281", "ADJOVI", "Miradine Fresh Elisabeth",
             "F", datetime(2016, 5, 23), "Adjohoun"),
            (3, "1120324077335", "AGBENONSI", "Martial",
             "M", datetime(2012, 5, 31), "GBENA-NORD"),
        ],
    )
    sources = ctx["service"].lire_fichier(chemin)
    assert len(sources) == 3
    assert sources[0].ligne_excel == 4
    assert sources[0].nom == "ABOUTA-AGONDO"
    assert sources[0].prenom == "Nazaria Edwige"
    assert sources[0].sexe == "F"
    assert sources[0].date_naissance == "2013-12-27"
    assert sources[0].lieu_naissance == "Comè"

    rapport = ctx["service"].evaluer(sources, ctx["classe"].id)
    assert len(rapport.valides) == 3
    assert not rapport.en_erreur
    assert rapport.peut_importer is True

    n = ctx["service"].importer(rapport, ctx["classe"].id)
    assert n == 3

    eleves = ctx["eleve_service"].lister(ctx["classe"].id)
    assert [e.nom for e in eleves] == ["ABOUTA-AGONDO", "ADJOVI", "AGBENONSI"]
    premier = eleves[0]
    assert premier.date_naissance == "2013-12-27"
    assert premier.lieu_naissance == "Comè"


# --- Évaluation ---------------------------------------------------------------

def _sources(*lignes):
    return [
        LigneSource(ligne_excel=i + 1, nom=n, prenom=p, sexe=s)
        for i, (n, p, s) in enumerate(lignes)
    ]


def test_evaluer_lignes_valides(ctx):
    rapport = ctx["service"].evaluer(
        _sources(("Dossou", "Anicet", "M"), ("Sossou", "Bénédicte", "F")),
        ctx["classe"].id,
    )
    assert len(rapport.valides) == 2
    assert not rapport.en_erreur
    assert rapport.peut_importer is True


def test_evaluer_erreurs_champs(ctx):
    rapport = ctx["service"].evaluer(
        _sources(
            ("", "Anicet", "M"),
            ("Dossou", "", "M"),
            ("Sossou", "Bénédicte", ""),
            ("Ahou", "Bertrand", "X"),
        ),
        ctx["classe"].id,
    )
    assert len(rapport.en_erreur) == 4


def test_evaluer_doublon_fichier(ctx):
    rapport = ctx["service"].evaluer(
        _sources(
            ("Dossou", "Anicet", "M"),
            ("dossou", "anicet", "M"),
        ),
        ctx["classe"].id,
    )
    assert len(rapport.valides) == 1
    assert len(rapport.en_erreur) == 1
    assert "doublon dans le fichier" in rapport.en_erreur[0].statut


def test_evaluer_doublon_classe_existante(ctx):
    ctx["eleve_service"].creer(
        ctx["classe"].id, "Dossou", "Anicet", "M"
    )
    rapport = ctx["service"].evaluer(
        _sources(
            ("Dossou", "Anicet", "M"),
            ("Sossou", "Bénédicte", "F"),
        ),
        ctx["classe"].id,
    )
    assert len(rapport.en_erreur) == 1
    assert "déjà présent" in rapport.en_erreur[0].statut


def test_evaluer_doublon_autorise_autre_classe(ctx):
    annee_id = ctx["conn"].execute(
        "SELECT annee_scolaire_id FROM classe WHERE id = ?",
        (ctx["classe"].id,),
    ).fetchone()[0]
    ctx["conn"].execute(
        "INSERT INTO classe(nom, niveau, annee_scolaire_id, mode) "
        "VALUES ('6e B', '6e', ?, 'PROFESSEUR_PRINCIPAL')",
        (annee_id,),
    )
    ctx["conn"].commit()
    rapport = ctx["service"].evaluer(
        _sources(("Dossou", "Anicet", "M")),
        ctx["classe"].id,
    )
    assert len(rapport.valides) == 1


# --- Import -------------------------------------------------------------------

def test_importer(ctx):
    rapport = ctx["service"].evaluer(
        _sources(("Dossou", "Anicet", "M"), ("Sossou", "Bénédicte", "F")),
        ctx["classe"].id,
    )
    assert ctx["service"].importer(rapport, ctx["classe"].id) == 2
    eleves = ctx["eleve_service"].lister(ctx["classe"].id)
    assert [e.nom for e in eleves] == ["Dossou", "Sossou"]


def test_importer_refuse_si_erreur(ctx):
    rapport = ctx["service"].evaluer(
        _sources(("Dossou", "Anicet", "M"), ("Sossou", "", "F")),
        ctx["classe"].id,
    )
    with pytest.raises(ValueError):
        ctx["service"].importer(rapport, ctx["classe"].id)


def test_importer_refuse_si_vide(ctx):
    rapport = ctx["service"].evaluer([], ctx["classe"].id)
    with pytest.raises(ValueError):
        ctx["service"].importer(rapport, ctx["classe"].id)


def test_reevaluation_apres_correction(ctx):
    sources = _sources(("", "Anicet", "M"))
    assert not ctx["service"].evaluer(sources, ctx["classe"].id).peut_importer
    sources[0].nom = "Dossou"
    assert ctx["service"].evaluer(sources, ctx["classe"].id).peut_importer
