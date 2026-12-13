"""Création rapide d'une matière globale."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from services.matiere_service import MatiereErreur, MatiereService


class MatiereDialog(QDialog):
    def __init__(self, service: MatiereService, parent=None):
        super().__init__(parent)
        self.service = service
        self.matiere_creee = None

        self.setWindowTitle("Nouvelle matière")
        self.setModal(True)
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.champ_nom = QLineEdit()
        self.champ_nom.setPlaceholderText("Ex. : Mathématiques")
        self.combo_groupe = QComboBox()
        self.combo_groupe.addItem("A — littéraires", "A")
        self.combo_groupe.addItem("B — scientifiques", "B")
        self.combo_groupe.addItem("C — conduite", "C")
        form.addRow("Nom", self.champ_nom)
        form.addRow("Bloc du bulletin", self.combo_groupe)
        layout.addLayout(form)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

        self.champ_nom.setFocus()

    def _valider(self) -> None:
        try:
            matiere = self.service.creer_matiere(
                self.champ_nom.text(),
                self.combo_groupe.currentData(),
            )
        except MatiereErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        self.matiere_creee = matiere
        self.accept()
