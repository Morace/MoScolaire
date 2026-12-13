"""Insertion des paramètres par défaut au premier lancement."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from config import (
    DEFAUT_ADRESSE_ETABLISSEMENT,
    DEFAUT_BAREME,
    DEFAUT_CODE_DEBLOCAGE,
    DEFAUT_DECIMALES,
    DEFAUT_DEVISE,
    DEFAUT_DIRECTEUR,
    DEFAUT_MINISTERE,
    DEFAUT_MOYENNE_PASSAGE,
    DEFAUT_NOM_ETABLISSEMENT,
    DEFAUT_NUMERO_ETABLISSEMENT,
    DEFAUT_PAYS,
    DEFAUT_SEUILS_APPRECIATION,
    DEFAUT_SEUILS_DISTINCTIONS,
    DEFAUT_TELEPHONE,
    DEFAUT_TITRE_SIGNATAIRE,
)
from services.securite import hacher_secret


def _parametre_existe(conn: sqlite3.Connection, cle: str) -> bool:
    row = conn.execute("SELECT 1 FROM parametre WHERE cle = ?", (cle,)).fetchone()
    return row is not None


def _inserer_si_absent(conn: sqlite3.Connection, cle: str, valeur: str) -> None:
    if not _parametre_existe(conn, cle):
        conn.execute(
            "INSERT INTO parametre(cle, valeur) VALUES (?, ?)", (cle, valeur)
        )


def _annee_scolaire_par_defaut() -> str:
    annee = datetime.now().year
    if datetime.now().month >= 9:
        return f"{annee}-{annee + 1}"
    return f"{annee - 1}-{annee}"


def inserer_parametres_par_defaut(conn: sqlite3.Connection) -> None:
    with conn:
        _inserer_si_absent(conn, "etablissement.ministere", DEFAUT_MINISTERE)
        _inserer_si_absent(conn, "etablissement.pays", DEFAUT_PAYS)
        _inserer_si_absent(conn, "etablissement.devise", DEFAUT_DEVISE)
        _inserer_si_absent(conn, "etablissement.nom", DEFAUT_NOM_ETABLISSEMENT)
        _inserer_si_absent(conn, "etablissement.numero", DEFAUT_NUMERO_ETABLISSEMENT)
        _inserer_si_absent(conn, "etablissement.adresse", DEFAUT_ADRESSE_ETABLISSEMENT)
        _inserer_si_absent(conn, "etablissement.directeur", DEFAUT_DIRECTEUR)
        _inserer_si_absent(conn, "etablissement.telephone", DEFAUT_TELEPHONE)
        _inserer_si_absent(conn, "etablissement.titre_signataire", DEFAUT_TITRE_SIGNATAIRE)
        
        _inserer_si_absent(conn, "bareme", DEFAUT_BAREME)
        _inserer_si_absent(conn, "moyenne_passage", DEFAUT_MOYENNE_PASSAGE)
        _inserer_si_absent(conn, "decimales", DEFAUT_DECIMALES)
        
        _inserer_si_absent(
            conn,
            "seuils_appreciation",
            json.dumps(DEFAUT_SEUILS_APPRECIATION, ensure_ascii=False),
        )
        _inserer_si_absent(
            conn,
            "seuils_distinctions",
            json.dumps(DEFAUT_SEUILS_DISTINCTIONS, ensure_ascii=False),
        )
        _inserer_si_absent(
            conn, "code_deblocage_hash", hacher_secret(DEFAUT_CODE_DEBLOCAGE)
        )

        row = conn.execute("SELECT COUNT(*) AS n FROM annee_scolaire").fetchone()
        if row["n"] == 0:
            conn.execute(
                "INSERT INTO annee_scolaire(libelle, active) VALUES (?, 1)",
                (_annee_scolaire_par_defaut(),),
            )
