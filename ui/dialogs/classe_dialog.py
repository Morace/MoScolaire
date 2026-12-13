"""Création / modification d'une classe."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from repositories.classe_repository import Classe
from services.classe_service import ClasseErreur, ClasseService
from services.matiere_service import MatiereService
from ui.dialogs.matiere_dialog import MatiereDialog


class ClasseDialog(QDialog):
    def __init__(
        self,
        classe_service: ClasseService,
        matiere_service: MatiereService,
        annee_scolaire_id: int,
        classe: Classe | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.classe_service = classe_service
        self.matiere_service = matiere_service
        self.annee_scolaire_id = annee_scolaire_id
        self.classe = classe

        self.setWindowTitle(
            "Modifier une classe" if classe else "Nouvelle classe"
        )
        self.setModal(True)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.champ_nom = QLineEdit(classe.nom if classe else "")
        self.champ_nom.setPlaceholderText("Ex. : 6e A")
        self.champ_niveau = QLineEdit(classe.niveau if classe else "")
        self.champ_niveau.setPlaceholderText("Ex. : 6e")
        form.addRow("Nom de la classe", self.champ_nom)
        form.addRow("Niveau", self.champ_niveau)
        layout.addLayout(form)

        self.radio_pp = QRadioButton("Professeur principal (toutes les matières)")
        self.radio_mm = QRadioButton("Ma matière seulement")
        self.radio_pp.setChecked(
            (classe is None) or (classe.mode == "PROFESSEUR_PRINCIPAL")
        )
        self.radio_mm.setChecked(classe is not None and classe.mode == "MA_MATIERE")
        self.radio_pp.toggled.connect(self._maj_mode)
        layout.addWidget(self.radio_pp)
        layout.addWidget(self.radio_mm)

        self.zone_matiere = QWidget()
        h = QHBoxLayout(self.zone_matiere)
        h.setContentsMargins(0, 0, 0, 0)
        self.combo_matiere = QComboBox()
        self.btn_nouvelle_matiere = QPushButton("+")
        self.btn_nouvelle_matiere.setFixedWidth(32)
        self.btn_nouvelle_matiere.setToolTip("Créer une matière")
        self.btn_nouvelle_matiere.clicked.connect(self._creer_matiere)
        h.addWidget(self.combo_matiere, 1)
        h.addWidget(self.btn_nouvelle_matiere)
        form.addRow("Matière", self.zone_matiere)
        layout.addWidget(self.zone_matiere)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

        self._charger_matieres()
        self._maj_mode()
        self.champ_nom.setFocus()

    # --- Internes -------------------------------------------------------

    def _charger_matieres(self) -> None:
        self.combo_matiere.clear()
        for mat in self.matiere_service.lister_matieres():
            self.combo_matiere.addItem(f"{mat.nom}  ({mat.groupe})", mat.id)
        if self.classe and self.classe.matiere_unique_id is not None:
            idx = self.combo_matiere.findData(self.classe.matiere_unique_id)
            if idx >= 0:
                self.combo_matiere.setCurrentIndex(idx)

    def _maj_mode(self) -> None:
        actif = self.radio_mm.isChecked()
        self.zone_matiere.setVisible(actif)
        self.combo_matiere.setEnabled(actif)
        self.btn_nouvelle_matiere.setEnabled(actif)

    def _creer_matiere(self) -> None:
        dlg = MatiereDialog(self.matiere_service, self)
        if dlg.exec() == QDialog.Accepted and dlg.matiere_creee is not None:
            self._charger_matieres()
            idx = self.combo_matiere.findData(dlg.matiere_creee.id)
            if idx >= 0:
                self.combo_matiere.setCurrentIndex(idx)

    def _valider(self) -> None:
        mode = "MA_MATIERE" if self.radio_mm.isChecked() else "PROFESSEUR_PRINCIPAL"
        matiere_id = self.combo_matiere.currentData() if mode == "MA_MATIERE" else None
        try:
            if self.classe is None:
                self.classe_service.creer(
                    self.champ_nom.text(),
                    self.champ_niveau.text(),
                    self.annee_scolaire_id,
                    mode,
                    matiere_id,
                )
            else:
                self.classe_service.modifier(
                    self.classe.id,
                    self.champ_nom.text(),
                    self.champ_niveau.text(),
                    mode,
                    matiere_id,
                )
        except ClasseErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        self.accept()
