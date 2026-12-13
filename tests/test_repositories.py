"""Tests de fumée du schéma."""
from __future__ import annotations

import sqlite3

import pytest

from config import SCHEMA_VERSION_CIBLE
from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from database.version import version_actuelle

TABLES_ATTENDUES = {
    "schema_version", "utilisateur", "parametre", "annee_scolaire",
    "matiere", "classe", "eleve", "matiere_classe", "note",
    "moyenne_speciale", "discipline", "semestre_cloture",
}


@pytest.fixture()
def base_temporaire(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    yield conn
    conn.close()


def test_toutes_les_tables_existent(base_temporaire):
    rows = base_temporaire.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    noms = {r["name"] for r in rows}
    assert TABLES_ATTENDUES.issubset(noms)


def test_version_schema_a_jour(base_temporaire):
    assert version_actuelle(base_temporaire) == SCHEMA_VERSION_CIBLE


def test_cles_etrangeres_actives(base_temporaire):
    row = base_temporaire.execute("PRAGMA foreign_keys").fetchone()
    assert row[0] == 1


def test_contrainte_cle_etrangere_respectee(base_temporaire):
    with pytest.raises(sqlite3.IntegrityError):
        base_temporaire.execute(
            "INSERT INTO eleve(classe_id, nom, prenom, sexe) "
            "VALUES (9999, 'X', 'Y', 'M')"
        )


def test_seed_parametres_idempotent(tmp_path):
    chemin = tmp_path / "seed.db"
    conn = initialiser_base(chemin)
    inserer_parametres_par_defaut(conn)
    inserer_parametres_par_defaut(conn)
    n = conn.execute("SELECT COUNT(*) AS n FROM parametre").fetchone()["n"]
    assert n > 0
    a = conn.execute(
        "SELECT COUNT(*) AS n FROM annee_scolaire WHERE active = 1"
    ).fetchone()["n"]
    assert a == 1
    valeur = conn.execute(
        "SELECT valeur FROM parametre WHERE cle = 'code_deblocage_hash'"
    ).fetchone()["valeur"]
    assert valeur.startswith("scrypt$")
    assert "Momo" not in valeur
    conn.close()


def test_matiere_classe_colonnes_supplementaires(base_temporaire):
    cols = base_temporaire.execute(
        "PRAGMA table_info(matiere_classe)"
    ).fetchall()
    noms = {c["name"] for c in cols}
    assert "note_unique" in noms
    assert "mode_interrogations" in noms


def test_type_note_mi_accepte(base_temporaire):
    conn = base_temporaire
    with conn:
        conn.execute(
            "INSERT INTO annee_scolaire(libelle, active) VALUES ('2026-2027', 1)"
        )
        annee_id = conn.execute(
            "SELECT id FROM annee_scolaire WHERE active = 1"
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO classe(nom, niveau, annee_scolaire_id, mode) "
            "VALUES ('6e A', '6e', ?, 'PROFESSEUR_PRINCIPAL')",
            (annee_id,),
        )
        classe_id = conn.execute(
            "SELECT id FROM classe WHERE nom = '6e A'"
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO matiere(nom, groupe) VALUES ('Maths', 'B')"
        )
        matiere_id = conn.execute(
            "SELECT id FROM matiere WHERE nom = 'Maths'"
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO matiere_classe"
            "(classe_id, matiere_id, coefficient, nombre_interrogations, "
            " mode_interrogations) VALUES (?, ?, '4', 2, 'MI')",
            (classe_id, matiere_id),
        )
        mc_id = conn.execute(
            "SELECT id FROM matiere_classe WHERE classe_id = ?",
            (classe_id,),
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO eleve(classe_id, nom, prenom, sexe) "
            "VALUES (?, 'Dossou', 'Anicet', 'M')",
            (classe_id,),
        )
        eleve_id = conn.execute(
            "SELECT id FROM eleve WHERE classe_id = ?", (classe_id,)
        ).fetchone()["id"]
    with conn:
        conn.execute(
            "INSERT INTO note(eleve_id, matiere_classe_id, semestre, type, "
            "valeur, absente) VALUES (?, ?, 1, 'MI', '13', 0)",
            (eleve_id, mc_id),
        )
    assert conn.execute(
        "SELECT valeur FROM note WHERE type = 'MI'"
    ).fetchone()["valeur"] == "13"
