"""Gestion de l'apparence : thèmes (QSS) et polices."""
from __future__ import annotations

import sqlite3
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from repositories.parametre_repository import ParametreRepository

# --- Styles CSS pour l'application ---

STYLE_CLAIR = """
QMainWindow, QWidget { background-color: #f8f9fa; color: #212529; }
QGroupBox { font-weight: bold; border: 1px solid #ced4da; border-radius: 5px; margin-top: 10px; padding-top: 15px; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 5px; color: #495057; }
QPushButton { background-color: #e9ecef; border: 1px solid #ced4da; border-radius: 4px; padding: 6px 12px; }
QPushButton:hover { background-color: #dee2e6; }
QPushButton:pressed { background-color: #ced4da; }
QLineEdit, QComboBox, QSpinBox { background-color: white; border: 1px solid #ced4da; border-radius: 4px; padding: 4px; }
QTableView, QTableWidget { background-color: white; alternate-background-color: #f2f2f2; border: 1px solid #ced4da; gridline-color: #dee2e6; }
QHeaderView::section { background-color: #e9ecef; padding: 4px; border: 1px solid #ced4da; font-weight: bold; }
QTabWidget::pane { border: 1px solid #ced4da; background: white; }
QTabBar::tab { background: #e9ecef; padding: 8px 15px; border: 1px solid #ced4da; border-bottom: none; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }
QTabBar::tab:selected { background: white; border-bottom: 2px solid #007bff; font-weight: bold; }
"""

STYLE_SOMBRE = """
QMainWindow, QWidget { background-color: #2b2b2b; color: #e0e0e0; }
QGroupBox { font-weight: bold; border: 1px solid #444; border-radius: 5px; margin-top: 10px; padding-top: 15px; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 5px; color: #4da6ff; }
QPushButton { background-color: #3c3f41; border: 1px solid #555; border-radius: 4px; padding: 6px 12px; color: #e0e0e0; }
QPushButton:hover { background-color: #4c5052; border: 1px solid #666; }
QPushButton:pressed { background-color: #2d2f30; }
QPushButton:disabled { color: #777; background-color: #333; }
QLineEdit, QComboBox, QSpinBox { background-color: #3c3f41; border: 1px solid #555; border-radius: 4px; padding: 4px; color: #e0e0e0; }
QTableView, QTableWidget { background-color: #2b2b2b; alternate-background-color: #323232; color: #e0e0e0; border: 1px solid #444; gridline-color: #444; }
QHeaderView::section { background-color: #3c3f41; color: #e0e0e0; padding: 4px; border: 1px solid #444; font-weight: bold; }
QTabWidget::pane { border: 1px solid #444; background: #2b2b2b; }
QTabBar::tab { background: #2b2b2b; color: #aaa; padding: 8px 15px; border: 1px solid #444; margin-right: 2px; }
QTabBar::tab:selected { background: #3c3f41; color: #4da6ff; border-bottom: 2px solid #4da6ff; }
QLabel { color: #e0e0e0; }
"""

STYLE_BLEU = """
QMainWindow, QWidget { background-color: #f0f8ff; color: #1a5276; }
QGroupBox { font-weight: bold; border: 1px solid #a9cce3; border-radius: 5px; margin-top: 10px; padding-top: 15px; background-color: #ffffff; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 5px; color: #2980b9; }
QPushButton { background-color: #2980b9; color: white; border: none; border-radius: 4px; padding: 6px 12px; font-weight: bold; }
QPushButton:hover { background-color: #1f618d; }
QPushButton:pressed { background-color: #154360; }
QPushButton:disabled { background-color: #a9cce3; color: #eaf2f8; }
QLineEdit, QComboBox, QSpinBox { background-color: white; border: 1px solid #a9cce3; border-radius: 4px; padding: 4px; color: #1a5276; }
QTableView, QTableWidget { background-color: white; alternate-background-color: #eaf2f8; border: 1px solid #a9cce3; color: #1a5276; gridline-color: #d4e6f1; }
QHeaderView::section { background-color: #d4e6f1; color: #1a5276; padding: 4px; border: 1px solid #a9cce3; font-weight: bold; }
QTabWidget::pane { border: 1px solid #a9cce3; background: white; }
QTabBar::tab { background: #eaf2f8; color: #1a5276; padding: 8px 15px; border: 1px solid #a9cce3; margin-right: 2px; }
QTabBar::tab:selected { background: #2980b9; color: white; border-bottom: 2px solid #154360; }
"""

THEMES = {
    "clair": STYLE_CLAIR,
    "sombre": STYLE_SOMBRE,
    "bleu": STYLE_BLEU
}


class UiThemeService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.param_repo = ParametreRepository(conn)

    def appliquer_theme(self, app: QApplication):
        """Applique le thème et la police enregistrés dans les paramètres."""
        nom_theme = self.param_repo.obtenir("ui.theme", "clair") or "clair"
        famille = self.param_repo.obtenir("ui.font_family", "Système") or "Système"
        taille = int(self.param_repo.obtenir("ui.font_size", "10") or "10")

        # Application du QSS
        qss = THEMES.get(nom_theme, STYLE_CLAIR)
        app.setStyleSheet(qss)

        # Application de la police
        police = QFont()
        if famille != "Système":
            police.setFamily(famille)
        police.setPointSize(taille)
        app.setFont(police)

    def sauvegarder_preferences(self, theme: str, famille: str, taille: int):
        """Enregistre les préférences dans la base de données."""
        self.param_repo.definir("ui.theme", theme)
        self.param_repo.definir("ui.font_family", famille)
        self.param_repo.definir("ui.font_size", str(taille))
