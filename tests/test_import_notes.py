"""Tests de l'import Excel des notes."""
from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook

from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from repositories.annee_scolaire_repository import AnneeScolaireRepository
from services.classe_service import ClasseService
from services.eleve_service import EleveService
from services.import_notes_service import ImportNotesService
from services.matiere_service import MatiereService
from services.note_service import NoteService


def _xlsx(path: Path, lignes: list[tuple]) -> Path:
    wb = Workbook()
    ws = wb.active
    for row in lignes:
        ws.append(list(row))
    wb.save(str(path))
    wb.close()
    return path


@pytest.fixture()
def ctx(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    inserer_parametres_par_defaut(conn)
    annee = AnneeScolaireRepository(conn).active()
    cs = ClasseService(conn)
    classe = cs.creer("6e A", "6e", annee.id, "PROFESSEUR_PRINCIPAL")
    ms = MatiereService(conn)
    mat = ms.creer_matiere("Français", "A")
    mc = ms.lier_a_classe(classe.id, mat.id, 4, 3)
    es = EleveService(conn)
    e1 = es.creer(classe.id, "Dossou", "Anicet", "M")
    e2 = es.creer(classe.id, "Sossou", "Bénédicte", "F")
    yield {
        "tmp": tmp_path, "conn": conn, "classe": classe,
        "mc": mc, "matiere_service": ms,
        "note_service": NoteService(conn),
        "import_service": ImportNotesService(NoteService(conn)),
    }
    conn.close()


def test_import_mode_i1_in(ctx):
    chemin = _xlsx(ctx["tmp"] / "n.xlsx", [
        ("Nom", "Prénom", "I1", "I2", "I3", "D1", "D2"),
        ("Dossou", "Anicet", 10, 14, 12, 12, 12),
        ("Sossou", "Bénédicte", 8, 10, 10, 9, 9),
    ])
    rapport = ctx["import_service"].lire(chemin, ctx["mc"], ctx["classe"].id)
    assert rapport.mode_detecte == "I1_IN"
    n = ctx["import_service"].importer(
        rapport, ctx["mc"], ctx["classe"].id, 1, ctx["matiere_service"]
    )
    assert n == 2


def test_import_mode_mi_bascule_automatique(ctx):
    # La matière est en mode I1_IN, l'import fournit MI -> bascule
    chemin = _xlsx(ctx["tmp"] / "n.xlsx", [
        ("Nom", "Prénom", "MI", "D1", "D2"),
        ("Dossou", "Anicet", 14, 12, 13),
        ("Sossou", "Bénédicte", 10, 10, 10),
    ])
    rapport = ctx["import_service"].lire(chemin, ctx["mc"], ctx["classe"].id)
    assert rapport.mode_detecte == "MI"
    ctx["import_service"].importer(
        rapport, ctx["mc"], ctx["classe"].id, 1, ctx["matiere_service"]
    )
    mc_maj = ctx["note_service"].mc_repo.obtenir_matiere_classe(ctx["mc"].id)
    assert mc_maj.mode_interrogations == "MI"


def test_import_mi_refuse_si_i1_existent(ctx):
    # Une I1 existe déjà -> refus de la bascule
    e = ctx["conn"].execute("SELECT id FROM eleve LIMIT 1").fetchone()["id"]
    ctx["note_service"].enregistrer(e, ctx["mc"], 1, "I1", "12")
    chemin = _xlsx(ctx["tmp"] / "n.xlsx", [
        ("Nom", "Prénom", "MI", "D1", "D2"),
        ("Dossou", "Anicet", 14, 12, 13),
    ])
    with pytest.raises(ValueError):
        ctx["import_service"].lire(chemin, ctx["mc"], ctx["classe"].id)


def test_import_entete_ambigue(ctx):
    chemin = _xlsx(ctx["tmp"] / "n.xlsx", [
        ("Nom", "Prénom", "MI", "I1", "D1", "D2"),
        ("Dossou", "Anicet", 14, 12, 12, 13),
    ])
    with pytest.raises(ValueError):
        ctx["import_service"].lire(chemin, ctx["mc"], ctx["classe"].id)


def test_import_eleve_introuvable(ctx):
    chemin = _xlsx(ctx["tmp"] / "n.xlsx", [
        ("Nom", "Prénom", "I1", "I2", "I3", "D1", "D2"),
        ("Inconnu", "X", 10, 10, 10, 10, 10),
    ])
    rapport = ctx["import_service"].lire(chemin, ctx["mc"], ctx["classe"].id)
    assert len(rapport.en_erreur) == 1
    assert "élève non trouvé" in rapport.en_erreur[0].statut


def test_import_note_absente(ctx):
    """Cellule vide = note absente, pas zéro."""
    chemin = _xlsx(ctx["tmp"] / "n.xlsx", [
        ("Nom", "Prénom", "I1", "I2", "I3", "D1", "D2"),
        ("Dossou", "Anicet", 10, None, 12, 12, 12),
    ])
    rapport = ctx["import_service"].lire(chemin, ctx["mc"], ctx["classe"].id)
    ctx["import_service"].importer(
        rapport, ctx["mc"], ctx["classe"].id, 1, ctx["matiere_service"]
    )
    # I2 absente -> matière incomplète
    lignes = ctx["note_service"].evaluer_classe(
        ctx["classe"].id, ctx["mc"], 1
    )
    e = ctx["conn"].execute("SELECT id FROM eleve WHERE nom = 'Dossou'").fetchone()["id"]
    l = next(l for l in lignes if l.eleve_id == e)
    assert l.resultat.ms is None
