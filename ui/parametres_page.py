"""Paramètres : compte, matières, établissement, apparence, sauvegarde."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from repositories.parametre_repository import ParametreRepository
from services.auth_service import AuthErreur, AuthService
from services.matiere_service import MatiereErreur, MatiereService
from services.sauvegarde_service import SauvegardeService
from services.ui_theme_service import UiThemeService


class _EtablissementTab(QWidget):
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.repo = ParametreRepository(conn)
        layout = QVBoxLayout(self)

        info = QLabel("Ces informations apparaîtront sur l'en-tête des bulletins PDF.")
        info.setWordWrap(True)
        layout.addWidget(info)

        grp = QGroupBox("Informations de l'établissement")
        form = QFormLayout(grp)

        self.champ_nom = QLineEdit()
        self.champ_adresse = QLineEdit()
        self.champ_directeur = QLineEdit()
        self.champ_telephone = QLineEdit()
        self.champ_titre = QLineEdit()
        
        form.addRow("Nom du collège", self.champ_nom)
        form.addRow("Adresse", self.champ_adresse)
        form.addRow("Nom du Directeur/Proviseur", self.champ_directeur)
        form.addRow("Numéro de téléphone", self.champ_telephone)
        form.addRow("Titre sur le bulletin", self.champ_titre)

        layout.addWidget(grp)
        
        btn_sauver = QPushButton("Enregistrer les modifications")
        btn_sauver.clicked.connect(self._sauvegarder)
        layout.addWidget(btn_sauver)
        layout.addStretch(1)

        self._charger()

    def _charger(self):
        self.champ_nom.setText(self.repo.obtenir("etablissement.nom", "") or "")
        self.champ_adresse.setText(self.repo.obtenir("etablissement.adresse", "") or "")
        self.champ_directeur.setText(self.repo.obtenir("etablissement.directeur", "") or "")
        self.champ_telephone.setText(self.repo.obtenir("etablissement.telephone", "") or "")
        self.champ_titre.setText(self.repo.obtenir("etablissement.titre_signataire", "Le Proviseur") or "")

    def _sauvegarder(self):
        self.repo.definir("etablissement.nom", self.champ_nom.text().strip())
        self.repo.definir("etablissement.adresse", self.champ_adresse.text().strip())
        self.repo.definir("etablissement.directeur", self.champ_directeur.text().strip())
        self.repo.definir("etablissement.telephone", self.champ_telephone.text().strip())
        self.repo.definir("etablissement.titre_signataire", self.champ_titre.text().strip() or "Le Proviseur")
        QMessageBox.information(self, "Succès", "Informations de l'établissement enregistrées.")


class _CompteTab(QWidget):
    # ... (inchangé, voir code précédent) ...
    def __init__(self, auth: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth
        layout = QVBoxLayout(self)
        grp_mdp = QGroupBox("Changer le mot de passe")
        form = QFormLayout(grp_mdp)
        self.ancien_mdp = QLineEdit(); self.ancien_mdp.setEchoMode(QLineEdit.Password)
        self.nouveau_mdp = QLineEdit(); self.nouveau_mdp.setEchoMode(QLineEdit.Password)
        self.confirmation_mdp = QLineEdit(); self.confirmation_mdp.setEchoMode(QLineEdit.Password)
        form.addRow("Mot de passe actuel", self.ancien_mdp)
        form.addRow("Nouveau mot de passe", self.nouveau_mdp)
        form.addRow("Confirmer", self.confirmation_mdp)
        btn_mdp = QPushButton("Enregistrer le nouveau mot de passe")
        btn_mdp.clicked.connect(self._changer_mot_de_passe)
        form.addRow(btn_mdp)
        layout.addWidget(grp_mdp)
        grp_code = QGroupBox("Code de déblocage")
        form2 = QFormLayout(grp_code)
        self.nouveau_code = QLineEdit(); self.nouveau_code.setPlaceholderText("Nouveau code")
        self.confirmation_code = QLineEdit(); self.confirmation_code.setPlaceholderText("Confirmer le code")
        form2.addRow("Nouveau code", self.nouveau_code)
        form2.addRow("Confirmer", self.confirmation_code)
        btn_code = QPushButton("Enregistrer le code de déblocage")
        btn_code.clicked.connect(self._changer_code)
        form2.addRow(btn_code)
        layout.addWidget(grp_code)
        layout.addStretch(1)

    def _changer_mot_de_passe(self):
        if self.nouveau_mdp.text() != self.confirmation_mdp.text():
            QMessageBox.warning(self, "Erreur", "La confirmation ne correspond pas."); return
        try:
            self.auth.changer_mot_de_passe(self.ancien_mdp.text(), self.nouveau_mdp.text())
            QMessageBox.information(self, "OK", "Mot de passe modifié.")
            self.ancien_mdp.clear(); self.nouveau_mdp.clear(); self.confirmation_mdp.clear()
        except AuthErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))

    def _changer_code(self):
        if self.nouveau_code.text() != self.confirmation_code.text():
            QMessageBox.warning(self, "Erreur", "La confirmation ne correspond pas."); return
        try:
            self.auth.changer_code_deblocage(self.nouveau_code.text())
            QMessageBox.information(self, "OK", "Code de déblocage modifié.")
            self.nouveau_code.clear(); self.confirmation_code.clear()
        except AuthErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))


class _MatieresTab(QWidget):
    # ... (inchangé, voir code précédent) ...
    def __init__(self, matiere_service: MatiereService, parent=None):
        super().__init__(parent)
        self.service = matiere_service
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 2, self)
        self.table.setHorizontalHeaderLabels(["Nom", "Bloc"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table, 1)
        grp = QGroupBox("Nouvelle matière")
        form = QFormLayout(grp)
        self.champ_nom = QLineEdit()
        self.combo_groupe = QComboBox()
        self.combo_groupe.addItem("A — littéraires", "A")
        self.combo_groupe.addItem("B — scientifiques", "B")
        self.combo_groupe.addItem("C — conduite", "C")
        form.addRow("Nom", self.champ_nom)
        form.addRow("Bloc", self.combo_groupe)
        layout.addWidget(grp)
        h = QHBoxLayout()
        self.btn_ajouter = QPushButton("Ajouter"); self.btn_supprimer = QPushButton("Supprimer")
        self.btn_ajouter.clicked.connect(self._ajouter); self.btn_supprimer.clicked.connect(self._supprimer)
        h.addWidget(self.btn_ajouter); h.addWidget(self.btn_supprimer); h.addStretch(1)
        layout.addLayout(h)
        self._recharger()
    def _recharger(self):
        self.table.setRowCount(0)
        for m in self.service.lister_matieres():
            row = self.table.rowCount(); self.table.insertRow(row)
            item = QTableWidgetItem(m.nom); item.setData(Qt.UserRole, m.id)
            self.table.setItem(row, 0, item); self.table.setItem(row, 1, QTableWidgetItem(m.groupe))
    def _ajouter(self):
        try:
            self.service.creer_matiere(self.champ_nom.text(), self.combo_groupe.currentData())
            self.champ_nom.clear(); self._recharger()
        except MatiereErreur as exc: QMessageBox.warning(self, "Erreur", str(exc))
    def _supprimer(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes: return
        row = indexes[0].row()
        self.service.supprimer_matiere(self.table.item(row, 0).data(Qt.UserRole))
        self._recharger()


class _ApparenceTab(QWidget):
    theme_modifie = Signal()
    def __init__(self, ui_service: UiThemeService, parent=None):
        super().__init__(parent)
        self.service = ui_service
        layout = QVBoxLayout(self)
        grp = QGroupBox("Apparence")
        form = QFormLayout(grp)
        self.combo_theme = QComboBox()
        self.combo_theme.addItem("Clair (Défaut)", "clair")
        self.combo_theme.addItem("Sombre (Dark Mode)", "sombre")
        self.combo_theme.addItem("Bleu Scolaire", "bleu")
        self.combo_police = QComboBox()
        self.combo_police.addItem("Système", "Système")
        self.combo_police.addItem("Arial", "Arial")
        self.combo_police.addItem("Times New Roman", "Times New Roman")
        self.combo_taille = QComboBox()
        self.combo_taille.addItem("Petite (9)", 9)
        self.combo_taille.addItem("Normale (10)", 10)
        self.combo_taille.addItem("Grande (12)", 12)
        form.addRow("Thème", self.combo_theme)
        form.addRow("Police", self.combo_police)
        form.addRow("Taille", self.combo_taille)
        layout.addWidget(grp); layout.addStretch(1)
        self.combo_theme.currentIndexChanged.connect(self._maj)
        self.combo_police.currentIndexChanged.connect(self._maj)
        self.combo_taille.currentIndexChanged.connect(self._maj)
        theme_actuel = self.service.param_repo.obtenir("ui.theme", "clair")
        idx = self.combo_theme.findData(theme_actuel)
        if idx >= 0: self.combo_theme.setCurrentIndex(idx)
    def _maj(self):
        self.service.sauvegarder_preferences(self.combo_theme.currentData(), self.combo_police.currentData(), self.combo_taille.currentData())
        self.theme_modifie.emit()


class _SauvegardeTab(QWidget):
    # ... (inchangé, voir code précédent) ...
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.service = SauvegardeService(conn)
        layout = QVBoxLayout(self)
        self.btn_sauvegarder = QPushButton("Créer une sauvegarde manuelle (.db)")
        self.btn_sauvegarder.clicked.connect(self._sauvegarder)
        self.btn_restaurer = QPushButton("Choisir un fichier de sauvegarde…")
        self.btn_restaurer.clicked.connect(self._restaurer)
        layout.addWidget(QLabel("Sauvegarde automatique à la fermeture."))
        layout.addWidget(self.btn_sauvegarder)
        layout.addWidget(QLabel("Attention : la restauration écrase les données."))
        layout.addWidget(self.btn_restaurer)
        layout.addStretch(1)
    def _sauvegarder(self):
        chemin, _ = QFileDialog.getSaveFileName(self, "Sauvegarder", "sauvegarde_logiciel.db", "SQLite (*.db)")
        if chemin:
            self.service.sauvegarder(chemin)
            QMessageBox.information(self, "Succès", "Sauvegarde créée.")
    def _restaurer(self):
        chemin, _ = QFileDialog.getOpenFileName(self, "Restaurer", "", "SQLite (*.db)")
        if chemin and QMessageBox.question(self, "Confirmer", "Écraser les données actuelles ?") == QMessageBox.Yes:
            self.service.restaurer(chemin)
            QMessageBox.information(self, "Succès", "Veuillez redémarrer l'application.")


class ParametresPage(QWidget):
    theme_change = Signal()

    def __init__(self, auth: AuthService, matiere_service: MatiereService, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        ui_service = UiThemeService(auth.conn)
        onglets = QTabWidget()
        onglets.addTab(_CompteTab(auth), "Compte")
        onglets.addTab(_MatieresTab(matiere_service), "Matières")
        onglets.addTab(_EtablissementTab(auth.conn), "Établissement") # Nouvel onglet
        tab_app = _ApparenceTab(ui_service)
        tab_app.theme_modifie.connect(self.theme_change.emit)
        onglets.addTab(tab_app, "Apparence")
        onglets.addTab(_SauvegardeTab(auth.conn), "Sauvegarde")
        layout.addWidget(onglets)
