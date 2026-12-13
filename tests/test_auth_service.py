"""Tests du bloc B : authentification, récupération, code de déblocage."""
from __future__ import annotations

import pytest

from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from services.auth_service import AuthErreur, AuthService


@pytest.fixture()
def auth(tmp_path):
    conn = initialiser_base(tmp_path / "test.db")
    inserer_parametres_par_defaut(conn)
    service = AuthService(conn)
    yield service
    conn.close()


# --- Première ouverture -------------------------------------------------------

def test_necessite_premiere_ouverture_au_depart(auth):
    assert auth.necessite_premiere_ouverture() is True


def test_creer_compte(auth):
    user, code = auth.creer_compte("Enseignant", "motdepasse123")
    assert user.nom_utilisateur == "Enseignant"
    assert code.count("-") == 3  # 4 groupes de 4
    assert auth.necessite_premiere_ouverture() is False


def test_creer_compte_une_seule_fois(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    with pytest.raises(AuthErreur):
        auth.creer_compte("Autre", "motdepasse456")


def test_mot_de_passe_trop_court(auth):
    with pytest.raises(AuthErreur):
        auth.creer_compte("Enseignant", "abc")


def test_nom_utilisateur_obligatoire(auth):
    with pytest.raises(AuthErreur):
        auth.creer_compte("   ", "motdepasse123")


# --- Stockage ----------------------------------------------------------------

def test_mot_de_passe_stocke_hache(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    user = auth.obtenir_utilisateur()
    assert user is not None
    assert "motdepasse123" not in user.hash_mot_de_passe
    assert user.hash_mot_de_passe.startswith("scrypt$")


def test_code_recuperation_stocke_hache(auth):
    _u, code = auth.creer_compte("Enseignant", "motdepasse123")
    user = auth.obtenir_utilisateur()
    assert user is not None
    assert code not in user.hash_code_recuperation
    assert user.hash_code_recuperation.startswith("scrypt$")


def test_code_deblocage_stocke_hache(auth):
    valeur = auth.param_repo.obtenir("code_deblocage_hash")
    assert valeur is not None
    assert "Momo" not in valeur
    assert valeur.startswith("scrypt$")


# --- Connexion ---------------------------------------------------------------

def test_verifier_connexion(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    assert auth.verifier_connexion("Enseignant", "motdepasse123") is True
    assert auth.verifier_connexion("Enseignant", "mauvais") is False
    assert auth.verifier_connexion("Autre", "motdepasse123") is False


def test_verifier_mot_de_passe(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    assert auth.verifier_mot_de_passe("motdepasse123") is True
    assert auth.verifier_mot_de_passe("mauvais") is False


# --- Changement de mot de passe ----------------------------------------------

def test_changer_mot_de_passe(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    auth.changer_mot_de_passe("motdepasse123", "nouveaupass")
    assert auth.verifier_mot_de_passe("nouveaupass") is True
    assert auth.verifier_mot_de_passe("motdepasse123") is False


def test_changer_mot_de_passe_ancien_incorrect(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    with pytest.raises(AuthErreur):
        auth.changer_mot_de_passe("mauvais", "nouveaupass")


def test_changer_mot_de_passe_nouveau_trop_court(auth):
    auth.creer_compte("Enseignant", "motdepasse123")
    with pytest.raises(AuthErreur):
        auth.changer_mot_de_passe("motdepasse123", "abc")


# --- Code de récupération ----------------------------------------------------

def test_code_recuperation_valide(auth):
    _u, code = auth.creer_compte("Enseignant", "motdepasse123")
    assert auth.verifier_code_recuperation(code) is True
    assert auth.verifier_code_recuperation("AAAA-BBBB-CCCC-DDDD") is False


def test_code_recuperation_normalisation(auth):
    _u, code = auth.creer_compte("Enseignant", "motdepasse123")
    # Tirets retirés, espaces ajoutés, majuscules
    variante = code.replace("-", " ").lower()
    assert auth.verifier_code_recuperation(variante) is True


# --- Code de déblocage -------------------------------------------------------

def test_code_deblocage_defaut(auth):
    assert auth.verifier_code_deblocage("Momo") is True
    assert auth.verifier_code_deblocage("Autre") is False


def test_changer_code_deblocage(auth):
    auth.changer_code_deblocage("NouveauCode")
    assert auth.verifier_code_deblocage("NouveauCode") is True
    assert auth.verifier_code_deblocage("Momo") is False


def test_code_deblocage_vide_interdit(auth):
    with pytest.raises(AuthErreur):
        auth.changer_code_deblocage("   ")
