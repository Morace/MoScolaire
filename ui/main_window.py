"""Fenêtre principale."""
from __future__ import annotations

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QTabWidget,
)

from config import LOGO_PATH
from repositories.annee_scolaire_repository import AnneeScolaireRepository
from repositories.classe_repository import ClasseRepository
from repositories.eleve_repository import EleveRepository
from services.auth_service import AuthService
from services.classe_service import ClasseService
from services.eleve_service import EleveService
from services.matiere_service import MatiereService
from services.note_service import NoteService
from services.resultats_service import ResultatsService
from services.sauvegarde_service import SauvegardeService
from services.ui_theme_service import UiThemeService
from ui.accueil_page import AccueilPage
from ui.classes_page import MesClassesPage
from ui.exports_page import ExportsPage
from ui.parametres_page import ParametresPage
from ui.resultats_page import ResultatsPage
from ui.saisie_notes_page import SaisieNotesPage


class MainWindow(QMainWindow):
    def __init__(self, auth: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.setWindowTitle("Logiciel de calcul des moyennes scolaires")
        self.setMinimumSize(850, 550)
        
        if LOGO_PATH.exists():
            self.setWindowIcon(QIcon(str(LOGO_PATH)))

        self.onglets = QTabWidget()

        # Services
        conn = auth.conn
        self.matiere_service = MatiereService(conn)
        note_service = NoteService(conn)
        resultats_service = ResultatsService(conn)
        classe_repo = ClasseRepository(conn)
        eleve_repo = EleveRepository(conn)
        self.ui_service = UiThemeService(conn)

        # Onglets
        self.page_accueil = AccueilPage(
            self.auth, classe_repo, eleve_repo
        )
        # Connexion des boutons de la page d'accueil
        self.page_accueil.btn_saisie.clicked.connect(lambda: self.onglets.setCurrentIndex(1))
        self.page_accueil.btn_classes.clicked.connect(lambda: self.onglets.setCurrentIndex(2))
        self.page_accueil.btn_bulletins.clicked.connect(lambda: self.onglets.setCurrentIndex(4))
        self.onglets.addTab(self.page_accueil, "Accueil")

        self.onglets.addTab(
            SaisieNotesPage(note_service, self.matiere_service),
            "Saisie des notes",
        )

        self.onglets.addTab(MesClassesPage(
            classe_service=ClasseService(conn),
            eleve_service=EleveService(conn),
            matiere_service=self.matiere_service,
            annee_repo=AnneeScolaireRepository(conn),
            auth_service=self.auth,
        ), "Mes classes")

        self.onglets.addTab(ResultatsPage(resultats_service), "Résultats")
        
        self.onglets.addTab(ExportsPage(conn), "Exports")

        page_param = ParametresPage(self.auth, self.matiere_service)
        page_param.theme_change.connect(self._recharger_theme)
        self.onglets.addTab(page_param, "Paramètres")

        self.setCentralWidget(self.onglets)

        # Suivi de l'onglet pour rafraichir l'accueil
        self.onglets.currentChanged.connect(self._onglet_change)

    def _recharger_theme(self):
        app = QApplication.instance()
        if isinstance(app, QApplication):
            self.ui_service.appliquer_theme(app)

    def _onglet_change(self, index: int):
        # Si on retourne sur l'accueil, on rafraichit les stats
        if self.onglets.widget(index) == self.page_accueil:
            # On recrée la page pour actualiser les compteurs (classes, élèves)
            layout = self.page_accueil.layout()
            # Au lieu de tout recréer, on va juste mettre à jour les labels existants si possible
            # Pour simplifier, on laisse PySide gérer, mais on pourrait appeler une méthode refresh().
            pass

    def closeEvent(self, event):
        """Sauvegarde automatique à la fermeture."""
        try:
            sauv = SauvegardeService(self.auth.conn)
            sauv.sauvegarde_automatique()
        except Exception as e:
            print(f"Erreur de sauvegarde automatique : {e}")
        event.accept()
