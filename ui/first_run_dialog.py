"""Première ouverture : création du compte + affichage unique du code de récupération."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from services.auth_service import AuthErreur, AuthService


class PremiereOuvertureDialog(QDialog):
    def __init__(self, auth: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.code_recuperation: str | None = None

        self.setWindowTitle("Première ouverture — Création du compte")
        self.setModal(True)
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        intro = QLabel(
            "Bienvenue. Crée le compte unique de ce logiciel.\n"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        form = QFormLayout()
        self.champ_nom = QLineEdit()
        self.champ_nom.setPlaceholderText("Ex. : M. Dossou")
        self.champ_mdp = QLineEdit()
        self.champ_mdp.setEchoMode(QLineEdit.Password)
        self.champ_mdp_confirm = QLineEdit()
        self.champ_mdp_confirm.setEchoMode(QLineEdit.Password)
        form.addRow("Nom d'utilisateur", self.champ_nom)
        form.addRow("Mot de passe", self.champ_mdp)
        form.addRow("Confirmer le mot de passe", self.champ_mdp_confirm)
        layout.addLayout(form)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._creer)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

    def _creer(self) -> None:
        if self.champ_mdp.text() != self.champ_mdp_confirm.text():
            QMessageBox.warning(
                self, "Erreur", "Les deux mots de passe ne correspondent pas."
            )
            return
        try:
            _user, code = self.auth.creer_compte(
                self.champ_nom.text(), self.champ_mdp.text()
            )
        except AuthErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        self.code_recuperation = code
        self.accept()


class AffichageCodeRecuperationDialog(QDialog):
    """Affiche le code de récupération une seule fois."""

    def __init__(self, code: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Code de récupération — à noter maintenant")
        self.setModal(True)
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        avert = QLabel(
            "Voici ton code de récupération. Il ne sera plus affiché ensuite.\n"
            "Note-le dans un endroit sûr : il permet de récupérer l'accès en cas "
            "d'oubli du mot de passe."
        )
        avert.setWordWrap(True)
        layout.addWidget(avert)

        self.champ_code = QLineEdit(code)
        self.champ_code.setReadOnly(True)
        self.champ_code.setAlignment(Qt.AlignCenter)
        police = self.champ_code.font()
        police.setPointSize(16)
        police.setBold(True)
        self.champ_code.setFont(police)
        layout.addWidget(self.champ_code)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok)
        boutons.accepted.connect(self.accept)
        layout.addWidget(boutons)
