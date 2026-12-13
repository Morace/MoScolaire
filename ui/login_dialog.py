"""Connexion : un seul compte, avec option de récupération."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QPushButton,
    QInputDialog,
)

from services.auth_service import AuthErreur, AuthService


class ConnexionDialog(QDialog):
    def __init__(self, auth: AuthService, nom_utilisateur: str, parent=None):
        super().__init__(parent)
        self.auth = auth

        self.setWindowTitle("Connexion")
        self.setModal(True)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Utilisateur : <b>{nom_utilisateur}</b>"))

        form = QFormLayout()
        self.champ_mdp = QLineEdit()
        self.champ_mdp.setEchoMode(QLineEdit.Password)
        self.champ_mdp.returnPressed.connect(self._valider)
        form.addRow("Mot de passe", self.champ_mdp)
        layout.addLayout(form)

        # Bouton Mot de passe oublié
        self.btn_oubli = QPushButton("Mot de passe oublié ?")
        self.btn_oubli.setStyleSheet("color: #2980b9; text-decoration: underline; border: none; background: transparent;")
        self.btn_oubli.clicked.connect(self._mot_de_passe_oublie)
        layout.addWidget(self.btn_oubli)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

        self.champ_mdp.setFocus()

    def _valider(self) -> None:
        if self.auth.verifier_mot_de_passe(self.champ_mdp.text()):
            self.accept()
            return
        QMessageBox.warning(self, "Erreur", "Mot de passe incorrect.")
        self.champ_mdp.clear()
        self.champ_mdp.setFocus()

    def _mot_de_passe_oublie(self) -> None:
        # 1. Demander le code de récupération
        code, ok = QInputDialog.getText(
            self, "Récupération", 
            "Saisissez votre code de récupération (ex: 39QC-PJV8-HQU7-WKFE) :"
        )
        if not ok or not code.strip():
            return

        # Vérification rapide
        if not self.auth.verifier_code_recuperation(code):
            QMessageBox.warning(self, "Erreur", "Code de récupération incorrect.")
            return

        # 2. Demander le nouveau mot de passe
        nouveau_mdp, ok = QInputDialog.getText(
            self, "Nouveau mot de passe",
            "Choisissez un nouveau mot de passe (min. 6 caractères) :",
            QLineEdit.Password
        )
        if not ok or not nouveau_mdp:
            return

        confirmation, ok = QInputDialog.getText(
            self, "Confirmation",
            "Confirmez le nouveau mot de passe :",
            QLineEdit.Password
        )
        if not ok or nouveau_mdp != confirmation:
            QMessageBox.warning(self, "Erreur", "Les deux mots de passe ne correspondent pas.")
            return

        # 3. Appliquer la modification
        try:
            self.auth.reinitialiser_mot_de_passe(code, nouveau_mdp)
            QMessageBox.information(
                self, "Succès", 
                "Votre mot de passe a été réinitialisé avec succès. "
                "Vous pouvez maintenant vous connecter."
            )
        except AuthErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
