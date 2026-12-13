"""Configuration des matières d'une classe."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from services.matiere_service import MatiereErreur, MatiereService


class MatieresClasseDialog(QDialog):
    def __init__(
        self,
        matiere_service: MatiereService,
        classe_id: int,
        nom_classe: str,
        parent=None,
    ):
        super().__init__(parent)
        self.service = matiere_service
        self.classe_id = classe_id
        self.mc_id_en_edition: int | None = None

        self.setWindowTitle(f"Matières de la classe — {nom_classe}")
        self.setModal(True)
        self.setMinimumSize(750, 500)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Modes disponibles :\n"
            "• I1..In + D1 + D2 : moyenne des interrogations calculée ;\n"
            "• MI + D1 + D2 : MI saisi directement (import depuis Excel) ;\n"
            "• Note unique (conduite) : une seule note, coef 1."
        ))

        self.table = QTableWidget(0, 7, self)
        self.table.setHorizontalHeaderLabels(
            ["Matière", "Bloc", "Coef", "Mode", "Interro.",
             "Note unique", "Enseignant"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for col in range(7):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.Stretch
            )
        self.table.itemSelectionChanged.connect(self._ligne_selectionnee)
        layout.addWidget(self.table, 1)

        grp = QGroupBox("Matière")
        form = QFormLayout(grp)
        self.combo_matiere = QComboBox()
        self.champ_coef = QLineEdit()
        self.champ_coef.setPlaceholderText("Ex. : 2, 4, 0.5")
        self.combo_mode = QComboBox()
        self.combo_mode.addItem("I1..In + D1 + D2", "I1_IN")
        self.combo_mode.addItem("MI + D1 + D2 (MI direct)", "MI")
        self.spin_interro = QSpinBox()
        self.spin_interro.setRange(2, 4)
        self.spin_interro.setValue(2)
        self.case_note_unique = QCheckBox("Note unique (conduite, coef 1)")
        self.case_note_unique.toggled.connect(self._maj_note_unique)
        self.champ_enseignant = QLineEdit()
        form.addRow("Matière globale", self.combo_matiere)
        form.addRow("Coefficient", self.champ_coef)
        form.addRow("Mode", self.combo_mode)
        form.addRow("Nombre d'interrogations", self.spin_interro)
        form.addRow(self.case_note_unique)
        form.addRow("Enseignant", self.champ_enseignant)
        layout.addWidget(grp)

        h = QHBoxLayout()
        self.btn_valider = QPushButton("Ajouter à la classe")
        self.btn_valider.clicked.connect(self._valider)
        self.btn_vider = QPushButton("Vider")
        self.btn_vider.clicked.connect(self._vider)
        self.btn_supprimer = QPushButton("Supprimer")
        self.btn_supprimer.clicked.connect(self._supprimer)
        self.btn_fermer = QPushButton("Fermer")
        self.btn_fermer.clicked.connect(self.accept)
        h.addWidget(self.btn_valider)
        h.addWidget(self.btn_vider)
        h.addWidget(self.btn_supprimer)
        h.addStretch(1)
        h.addWidget(self.btn_fermer)
        layout.addLayout(h)

        self._recharger_matieres_globales()
        self._recharger_tableau()
        self._maj_boutons()

    def _maj_note_unique(self) -> None:
        unique = self.case_note_unique.isChecked()
        self.spin_interro.setEnabled(not unique)
        self.combo_mode.setEnabled(not unique)
        if unique:
            self.champ_coef.setText("1")

    def _recharger_matieres_globales(self) -> None:
        self.combo_matiere.clear()
        for mat in self.service.lister_matieres():
            self.combo_matiere.addItem(f"{mat.nom}  ({mat.groupe})", mat.id)

    def _libelle_mode(self, mc) -> str:
        if mc.note_unique:
            return "Note unique"
        return "MI direct" if mc.mode_interrogations == "MI" else "I1..In"

    def _recharger_tableau(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        noms = {m.id: m for m in self.service.lister_matieres()}
        for mc in self.service.lister_pour_classe(self.classe_id):
            mat = noms.get(mc.matiere_id)
            row = self.table.rowCount()
            self.table.insertRow(row)
            item_nom = QTableWidgetItem(mat.nom if mat else f"#{mc.matiere_id}")
            item_nom.setData(Qt.UserRole, mc.id)
            self.table.setItem(row, 0, item_nom)
            self.table.setItem(row, 1, QTableWidgetItem(mat.groupe if mat else "?"))
            self.table.setItem(row, 2, QTableWidgetItem(mc.coefficient))
            self.table.setItem(row, 3, QTableWidgetItem(self._libelle_mode(mc)))
            self.table.setItem(
                row, 4,
                QTableWidgetItem(
                    "—" if mc.note_unique else str(mc.nombre_interrogations)
                ),
            )
            self.table.setItem(
                row, 5, QTableWidgetItem("Oui" if mc.note_unique else "")
            )
            self.table.setItem(row, 6, QTableWidgetItem(mc.enseignant or ""))
        self.table.blockSignals(False)

    def _ligne_selectionnee(self) -> None:
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            self._quitter_edition()
            return
        row = indexes[0].row()
        mc_id = self.table.item(row, 0).data(Qt.UserRole)
        self.mc_id_en_edition = mc_id
        mc = next(
            (m for m in self.service.lister_pour_classe(self.classe_id)
             if m.id == mc_id), None,
        )
        if mc is None:
            return
        idx = self.combo_matiere.findData(mc.matiere_id)
        if idx >= 0:
            self.combo_matiere.setCurrentIndex(idx)
        self.combo_matiere.setEnabled(False)
        self.champ_coef.setText(mc.coefficient)
        self.case_note_unique.setChecked(mc.note_unique)
        idx_mode = self.combo_mode.findData(mc.mode_interrogations)
        if idx_mode >= 0:
            self.combo_mode.setCurrentIndex(idx_mode)
        self.combo_mode.setEnabled(not mc.note_unique)
        self.spin_interro.setValue(
            mc.nombre_interrogations if not mc.note_unique else 2
        )
        self.spin_interro.setEnabled(not mc.note_unique)
        self.champ_enseignant.setText(mc.enseignant or "")
        self.btn_valider.setText("Enregistrer")
        self._maj_boutons()

    def _quitter_edition(self) -> None:
        self.mc_id_en_edition = None
        self.combo_matiere.setEnabled(True)
        self.btn_valider.setText("Ajouter à la classe")
        self._maj_boutons()

    def _vider(self) -> None:
        self.table.clearSelection()
        self.combo_matiere.setEnabled(True)
        self.champ_coef.clear()
        self.spin_interro.setValue(2)
        self.spin_interro.setEnabled(True)
        self.combo_mode.setCurrentIndex(0)
        self.combo_mode.setEnabled(True)
        self.case_note_unique.setChecked(False)
        self.champ_enseignant.clear()
        self._quitter_edition()

    def _maj_boutons(self) -> None:
        self.btn_supprimer.setEnabled(self.mc_id_en_edition is not None)

    def _valider(self) -> None:
        unique = self.case_note_unique.isChecked()
        mode = self.combo_mode.currentData() or "I1_IN"
        try:
            if self.mc_id_en_edition is None:
                matiere_id = self.combo_matiere.currentData()
                if matiere_id is None:
                    return
                self.service.lier_a_classe(
                    self.classe_id,
                    int(matiere_id),
                    self.champ_coef.text(),
                    self.spin_interro.value(),
                    self.champ_enseignant.text().strip() or None,
                    note_unique=unique,
                    mode_interrogations=mode,
                )
            else:
                self.service.configurer_matiere_classe(
                    self.mc_id_en_edition,
                    self.champ_coef.text(),
                    self.spin_interro.value(),
                    self.champ_enseignant.text().strip() or None,
                    note_unique=unique,
                    mode_interrogations=mode,
                )
        except MatiereErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        self._recharger_tableau()
        self._vider()

    def _supprimer(self) -> None:
        if self.mc_id_en_edition is None:
            return
        if QMessageBox.question(
            self, "Confirmer",
            "Retirer cette matière ? Les notes saisies seront supprimées.",
        ) != QMessageBox.Yes:
            return
        self.service.supprimer_liaison(self.mc_id_en_edition)
        self._recharger_tableau()
        self._vider()
