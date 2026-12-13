"""Liste des élèves avec leur statut de saisie, clic pour aller à un élève."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from services.note_service import NoteService


class ProgressionDialog(QDialog):
    def __init__(
        self,
        note_service: NoteService,
        classe_id: int,
        semestre: int,
        index_actuel: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self.service = note_service
        self.classe_id = classe_id
        self.semestre = semestre
        self.choix_index: int | None = None
        self._indices_table: list[int] = []

        self.setWindowTitle("Progression de la saisie")
        self.setModal(True)
        self.setMinimumSize(650, 450)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Clique sur une ligne pour aller directement à l'élève."
        ))

        self.table = QTableWidget(0, 4, self)
        self.table.setHorizontalHeaderLabels(
            ["N°", "Élève", "Statut", "Détail"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(self.table, 1)

        boutons = QDialogButtonBox(
            QDialogButtonBox.Open | QDialogButtonBox.Cancel
        )
        boutons.button(QDialogButtonBox.Open).setText("Aller à l'élève")
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

        self._charger(index_actuel)

    def _charger(self, index_actuel: int) -> None:
        eleves = self.service.eleve_repo.lister_par_classe(self.classe_id)
        for i, e in enumerate(eleves):
            manquantes = self.service.notes_manquantes_eleve(
                e.id, self.classe_id, self.semestre
            )
            if e.eleve_special:
                statut = "Spécial (manuel)"
                detail = "—"
                couleur = Qt.gray
            elif manquantes:
                statut = "Incomplet"
                detail = ", ".join(manquantes[:4])
                if len(manquantes) > 4:
                    detail += f" (+{len(manquantes) - 4})"
                couleur = Qt.yellow
            else:
                statut = "Complet"
                detail = ""
                couleur = Qt.green

            row = self.table.rowCount()
            self.table.insertRow(row)
            for col, val in enumerate([str(i + 1), f"{e.nom} {e.prenom}",
                                       statut, detail]):
                item = QTableWidgetItem(val)
                if col == 2:
                    item.setBackground(couleur)
                self.table.setItem(row, col, item)
            self._indices_table.append(i)
            if i == index_actuel:
                self.table.selectRow(row)

    def _valider(self) -> None:
        indexes = self.table.selectionModel().selectedRows()
        if indexes:
            self.choix_index = self._indices_table[indexes[0].row()]
        self.accept()
