"""Gestion du verrouillage des semestres par classe."""
from __future__ import annotations

import sqlite3


class ClotureService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def est_cloture(self, classe_id: int, semestre: int) -> bool:
        row = self.conn.execute(
            "SELECT cloture FROM semestre_cloture "
            "WHERE classe_id = ? AND semestre = ?",
            (classe_id, semestre),
        ).fetchone()
        return bool(row["cloture"]) if row is not None else False

    def cloturer(self, classe_id: int, semestre: int) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO semestre_cloture"
                "(classe_id, semestre, cloture, date_cloture) "
                "VALUES (?, ?, 1, datetime('now')) "
                "ON CONFLICT(classe_id, semestre) DO UPDATE SET "
                "cloture = 1, date_cloture = datetime('now')",
                (classe_id, semestre),
            )

    def deverrouiller(self, classe_id: int, semestre: int) -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE semestre_cloture SET cloture = 0 "
                "WHERE classe_id = ? AND semestre = ?",
                (classe_id, semestre),
            )
