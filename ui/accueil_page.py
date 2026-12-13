"""Page d'accueil : Tableau de bord chaleureux avec statistiques."""
from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,  # <-- L'import manquant a été ajouté
)

from config import LOGO_PATH, DEVELOPPEUR
from repositories.classe_repository import ClasseRepository
from repositories.eleve_repository import EleveRepository


class _CarteStat(QFrame):
    def __init__(self, titre: str, valeur: str, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            """
            _CarteStat {
                background-color: rgba(255, 255, 255, 0.7);
                border: 1px solid #ced4da;
                border-radius: 10px;
            }
            """
        )
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        lbl_valeur = QLabel(valeur)
        lbl_valeur.setAlignment(Qt.AlignCenter)
        f = lbl_valeur.font()
        f.setPointSize(28)
        f.setBold(True)
        lbl_valeur.setFont(f)
        lbl_valeur.setStyleSheet("color: #2980b9;")
        
        lbl_titre = QLabel(titre)
        lbl_titre.setAlignment(Qt.AlignCenter)
        f2 = lbl_titre.font()
        f2.setPointSize(11)
        lbl_titre.setFont(f2)
        
        layout.addWidget(lbl_valeur)
        layout.addWidget(lbl_titre)


class AccueilPage(QWidget):
    def __init__(self, auth_service, classe_repo, eleve_repo, parent=None):
        super().__init__(parent)
        self.auth = auth_service
        self.classe_repo = classe_repo
        self.eleve_repo = eleve_repo

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(40, 40, 40, 40)
        layout_principal.setSpacing(20)

        # --- En-tête : Logo, Bienvenue, Date ---
        entete = QHBoxLayout()
        
        if LOGO_PATH.exists():
            logo_lbl = QLabel()
            pixmap = QIcon(str(LOGO_PATH)).pixmap(80, 80)
            logo_lbl.setPixmap(pixmap)
            entete.addWidget(logo_lbl)

        textes_entete = QVBoxLayout()
        user = self.auth.obtenir_utilisateur()
        nom = user.nom_utilisateur if user else "Enseignant"
        
        lbl_bienvenue = QLabel(f"Bonjour, <b>{nom}</b> !")
        f = lbl_bienvenue.font()
        f.setPointSize(22)
        lbl_bienvenue.setFont(f)
        
        date_str = datetime.now().strftime("%A %d %B %Y").capitalize()
        lbl_date = QLabel(f"Nous sommes le {date_str}")
        lbl_date.setStyleSheet("color: #6c757d; font-style: italic;")
        
        textes_entete.addWidget(lbl_bienvenue)
        textes_entete.addWidget(lbl_date)
        
        entete.addLayout(textes_entete)
        entete.addStretch(1)
        
        layout_principal.addLayout(entete)
        layout_principal.addSpacing(20)

        # --- Cartes de statistiques ---
        h_stats = QHBoxLayout()
        h_stats.setSpacing(20)
        
        annee_active = self.classe_repo.conn.execute("SELECT id FROM annee_scolaire WHERE active=1").fetchone()
        nb_classes = 0
        nb_eleves = 0
        
        if annee_active:
            classes = self.classe_repo.lister(annee_active["id"])
            nb_classes = len(classes)
            for c in classes:
                nb_eleves += self.eleve_repo.compter_par_classe(c.id)

        carte_classes = _CarteStat("Classes actives", str(nb_classes))
        carte_eleves = _CarteStat("Élèves inscrits", str(nb_eleves))
        
        h_stats.addWidget(carte_classes)
        h_stats.addWidget(carte_eleves)
        layout_principal.addLayout(h_stats)
        
        layout_principal.addSpacing(30)

        # --- Actions rapides ---
        lbl_actions = QLabel("Actions rapides")
        f3 = lbl_actions.font()
        f3.setPointSize(14)
        f3.setBold(True)
        lbl_actions.setFont(f3)
        layout_principal.addWidget(lbl_actions)

        h_actions = QHBoxLayout()
        h_actions.setSpacing(15)
        
        self.btn_saisie = QPushButton("Saisir des notes")
        self.btn_bulletins = QPushButton("Générer les bulletins")
        self.btn_classes = QPushButton("Gérer les classes")
        
        for btn in (self.btn_saisie, self.btn_bulletins, self.btn_classes):
            btn.setMinimumHeight(40)
            h_actions.addWidget(btn)
            
        layout_principal.addLayout(h_actions)
        layout_principal.addStretch(1)

        # --- Crédit Développeur ---
        lbl_dev = QLabel(f"<b>Logiciel 100% gratuit</b> — Développé par : <b>{DEVELOPPEUR}</b> - Version 1.0.0")
        lbl_dev.setAlignment(Qt.AlignRight)
        lbl_dev.setStyleSheet("color: #6c757d; font-size: 10px;")
        layout_principal.addWidget(lbl_dev)
