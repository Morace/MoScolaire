"""Sauvegarde et restauration de la base de données."""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from config import DB_PATH, SAUVEGARDES_DIR


class SauvegardeService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        SAUVEGARDES_DIR.mkdir(parents=True, exist_ok=True)

    def sauvegarder(self, chemin_dest: str | Path) -> None:
        """Crée une copie propre du fichier SQLite (WAL inclus)."""
        # Force l'écriture des données WAL dans le fichier principal
        self.conn.execute("PRAGMA wal_checkpoint(FULL)")
        shutil.copy2(DB_PATH, chemin_dest)

    def restaurer(self, chemin_src: str | Path) -> None:
        """Remplace la base actuelle par la sauvegarde fournie.
        
        ATTENTION : L'application doit être redémarrée après cette opération.
        """
        self.conn.execute("PRAGMA wal_checkpoint(FULL)")
        self.conn.close()
        shutil.copy2(chemin_src, DB_PATH)

    def sauvegarde_automatique(self) -> Path:
        """Crée une sauvegarde horodatée et ne garde que les 10 dernières."""
        nom = f"auto_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        dest = SAUVEGARDES_DIR / nom
        self.sauvegarder(dest)

        # Nettoyage : garder les 10 plus récentes
        fichiers = sorted(
            SAUVEGARDES_DIR.glob("auto_*.db"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        for f in fichiers[10:]:
            try:
                f.unlink()
            except OSError:
                pass
        return dest
