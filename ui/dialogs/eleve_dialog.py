"""Création / modification d'un élève."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from repositories.eleve_repository import Eleve
from services.eleve_service import EleveErreur, EleveService


class EleveDialog(QDialog):
    def __init__(
        self,
        service: EleveService,
        classe_id: int,
        eleve: Eleve | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.service = service
        self.classe_id = classe_id
        self.eleve = eleve

        self.setWindowTitle(
            "Modifier un élève" if eleve else "Nouvel élève"
        )
        self.setModal(True)
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.champ_nom = QLineEdit(eleve.nom if eleve else "")
        self.champ_prenom = QLineEdit(eleve.prenom if eleve else "")
        self.combo_sexe = QComboBox()
        self.combo_sexe.addItem("Masculin (M)", "M")
        self.combo_sexe.addItem("Féminin (F)", "F")
        if eleve:
            self.combo_sexe.setCurrentIndex(
                0 if eleve.sexe == "M" else 1
            )

        self.champ_date = QLineEdit(eleve.date_naissance if eleve else "")
        self.champ_date.setPlaceholderText("JJ/MM/AAAA (facultatif)")
        self.champ_lieu = QLineEdit(eleve.lieu_naissance if eleve else "")
        self.champ_lieu.setPlaceholderText("Facultatif")

        self.case_redoublant = QCheckBox("Redoublant(e)")
        self.case_redoublant.setChecked(bool(eleve and eleve.redoublant))
        self.case_inapte = QCheckBox("Inapte au sport (exclu du calcul EPS)")
        self.case_inapte.setChecked(bool(eleve and eleve.inapte_sport))
        self.case_special = QCheckBox("Élève spécial (notes saisies à la main)")
        self.case_special.setChecked(bool(eleve and eleve.eleve_special))

        self.champ_abs_annuelles = QLineEdit(
            eleve.absences_annuelles_non_justifiees if eleve else ""
        )
        self.champ_abs_annuelles.setPlaceholderText(
            "Heures — facultatif, pour le bulletin"
        )

        form.addRow("Nom", self.champ_nom)
        form.addRow("Prénom", self.champ_prenom)
        form.addRow("Sexe", self.combo_sexe)
        form.addRow("Date de naissance", self.champ_date)
        form.addRow("Lieu de naissance", self.champ_lieu)
        form.addRow(self.case_redoublant)
        form.addRow(self.case_inapte)
        form.addRow(self.case_special)
        form.addRow("Absences annuelles NJ", self.champ_abs_annuelles)

        layout.addLayout(form)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

        self.champ_nom.setFocus()

    def _valider(self) -> None:
        try:
            if self.eleve is None:
                self.service.creer(
                    self.classe_id,
                    self.champ_nom.text(),
                    self.champ_prenom.text(),
                    self.combo_sexe.currentData(),
                    self.champ_date.text().strip() or None,
                    self.champ_lieu.text().strip() or None,
                    self.case_redoublant.isChecked(),
                    self.case_inapte.isChecked(),
                    self.case_special.isChecked(),
                    self.champ_abs_annuelles.text().strip() or None,
                )
            else:
                self.service.modifier(
                    self.eleve.id,
                    self.champ_nom.text(),
                    self.champ_prenom.text(),
                    self.combo_sexe.currentData(),
                    self.champ_date.text().strip() or None,
                    self.champ_lieu.text().strip() or None,
                    self.case_redoublant.isChecked(),
                    self.case_inapte.isChecked(),
                    self.case_special.isChecked(),
                    self.champ_abs_annuelles.text().strip() or None,
                    self.eleve.ordre,
                )
        except EleveErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        self.accept()
