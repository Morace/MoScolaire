"""Accès à la table utilisateur (un seul compte dans cette version)."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Utilisateur:
    id: int
    nom_utilisateur: str
    hash_mot_de_passe: str
    hash_code_recuperation: str
    date_creation: str


class UtilisateurRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def obtenir(self) -> Utilisateur | None:
        row = self.conn.execute(
            "SELECT id, nom_utilisateur, hash_mot_de_passe, "
            "hash_code_recuperation, date_creation "
            "FROM utilisateur ORDER BY id LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        return Utilisateur(
            id=row["id"],
            nom_utilisateur=row["nom_utilisateur"],
            hash_mot_de_passe=row["hash_mot_de_passe"],
            hash_code_recuperation=row["hash_code_recuperation"],
            date_creation=row["date_creation"],
        )

    def existe(self) -> bool:
        row = self.conn.execute("SELECT 1 FROM utilisateur LIMIT 1").fetchone()
        return row is not None

    def creer(
        self,
        nom_utilisateur: str,
        hash_mot_de_passe: str,
        hash_code_recuperation: str,
    ) -> Utilisateur:
        with self.conn:
            self.conn.execute(
                "INSERT INTO utilisateur"
                "(nom_utilisateur, hash_mot_de_passe, hash_code_recuperation, date_creation) "
                "VALUES (?, ?, ?, ?)",
                (
                    nom_utilisateur,
                    hash_mot_de_passe,
                    hash_code_recuperation,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
        user = self.obtenir()
        assert user is not None
        return user

    def mettre_a_jour_mot_de_passe(self, nouveau_hash: str) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE utilisateur SET hash_mot_de_passe = ?", (nouveau_hash,)
            )
