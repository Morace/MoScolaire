"""Dialogue d'import Excel avec aperçu éditable et rapport d'erreurs."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from services.import_excel_service import (
    ImportElevesService,
    RapportImport,
)

COL_LIGNE = 0
COL_NOM = 1
COL_PRENOM = 2
COL_SEXE = 3
COL_DATE = 4
COL_LIEU = 5
COL_STATUT = 6


class ImportElevesDialog(QDialog):
    def __init__(
        self,
        service: ImportElevesService,
        classe_id: int,
        nom_classe: str,
        parent=None,
    ):
        super().__init__(parent)
        self.service = service
        self.classe_id = classe_id
        self.rapport: RapportImport | None = None
        self.nb_importes = 0

        self.setWindowTitle(f"Importer des élèves — {nom_classe}")
        self.setModal(True)
        self.setMinimumSize(850, 500)

        layout = QVBoxLayout(self)

        ligne_fichier = QHBoxLayout()
        self.champ_fichier = QLineEdit()
        self.champ_fichier.setReadOnly(True)
        self.champ_fichier.setPlaceholderText("Choisir un fichier .xlsx…")
        self.btn_parcourir = QPushButton("Parcourir…")
        self.btn_parcourir.clicked.connect(self._choisir_fichier)
        ligne_fichier.addWidget(self.champ_fichier, 1)
        ligne_fichier.addWidget(self.btn_parcourir)
        layout.addLayout(ligne_fichier)

        info = QLabel(
            "Colonnes reconnues par en-tête : Nom, Prénom(s), Sexe, "
            "Date de naissance (facultatif), Lieu de naissance (facultatif). "
            "L'en-tête est cherché dans les 20 premières lignes. "
            "Sans en-tête : colonnes B/C/D. "
            "Les erreurs peuvent être corrigées directement dans le tableau."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self.table = QTableWidget(0, 7, self)
        self.table.setHorizontalHeaderLabels(
            ["Ligne", "Nom", "Prénom", "Sexe",
             "Date naissance", "Lieu naissance", "Statut"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(
            COL_STATUT, QHeaderView.Stretch
        )
        for col in (COL_LIGNE, COL_SEXE, COL_DATE):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeToContents
            )
        for col in (COL_NOM, COL_PRENOM, COL_LIEU):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.Interactive
            )
            self.table.setColumnWidth(col, 180)
        self.table.itemChanged.connect(self._cellule_modifiee)
        layout.addWidget(self.table, 1)

        self.label_bilan = QLabel("Aucun fichier chargé.")
        layout.addWidget(self.label_bilan)

        ligne_boutons = QHBoxLayout()
        self.btn_retirer = QPushButton("Retirer la ligne sélectionnée")
        self.btn_retirer.setEnabled(False)
        self.btn_retirer.clicked.connect(self._retirer_ligne)
        ligne_boutons.addWidget(self.btn_retirer)
        ligne_boutons.addStretch(1)

        self.btn_importer = QPushButton("Importer")
        self.btn_importer.setEnabled(False)
        self.btn_importer.clicked.connect(self._importer)
        self.btn_annuler = QPushButton("Annuler")
        self.btn_annuler.clicked.connect(self.reject)
        ligne_boutons.addWidget(self.btn_importer)
        ligne_boutons.addWidget(self.btn_annuler)
        layout.addLayout(ligne_boutons)

        self.table.itemSelectionChanged.connect(self._maj_bouton_retirer)

    # --- Sélection de fichier ------------------------------------------

    def _choisir_fichier(self) -> None:
        chemin, _ = QFileDialog.getOpenFileName(
            self,
            "Choisir un fichier Excel",
            "",
            "Classeurs Excel (*.xlsx *.xlsm)",
        )
        if not chemin:
            return
        try:
            sources = self.service.lire_fichier(chemin)
        except ValueError as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        if not sources:
            QMessageBox.information(
                self, "Fichier vide", "Aucune ligne exploitable dans ce fichier."
            )
            self.rapport = None
            self._rafraichir_affichage()
            return

        self.champ_fichier.setText(chemin)
        self.rapport = self.service.evaluer(sources, self.classe_id)
        self._rafraichir_affichage()

    # --- Affichage -----------------------------------------------------

    def _rafraichir_affichage(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        if self.rapport is not None:
            for ev in self.rapport.lignes:
                self._ajouter_ligne_tableau(ev)
        self.table.blockSignals(False)
        self._maj_bilan()

    def _ajouter_ligne_tableau(self, ev) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)

        item_ligne = QTableWidgetItem(str(ev.source.ligne_excel))
        item_ligne.setFlags(item_ligne.flags() & ~Qt.ItemIsEditable)
        item_ligne.setData(Qt.UserRole, ev.source.ligne_excel)
        self.table.setItem(row, COL_LIGNE, item_ligne)

        self.table.setItem(row, COL_NOM, QTableWidgetItem(ev.source.nom))
        self.table.setItem(row, COL_PRENOM, QTableWidgetItem(ev.source.prenom))
        self.table.setItem(row, COL_SEXE, QTableWidgetItem(ev.source.sexe))
        self.table.setItem(
            row, COL_DATE,
            QTableWidgetItem(ev.source.date_naissance or "")
        )
        self.table.setItem(
            row, COL_LIEU,
            QTableWidgetItem(ev.source.lieu_naissance or "")
        )

        self._maj_item_statut(row, ev)

    def _maj_item_statut(self, row: int, ev) -> None:
        item = QTableWidgetItem(ev.statut)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        if not ev.est_valide:
            item.setBackground(Qt.red)
            item.setForeground(Qt.white)
        else:
            item.setBackground(Qt.green)
            item.setForeground(Qt.black)
        self.table.setItem(row, COL_STATUT, item)

    def _maj_bilan(self) -> None:
        if self.rapport is None:
            self.label_bilan.setText("Aucun fichier chargé.")
            self.btn_importer.setEnabled(False)
            return
        n_valides = len(self.rapport.valides)
        n_erreurs = len(self.rapport.en_erreur)
        n_total = len(self.rapport.lignes)
        self.label_bilan.setText(
            f"{n_total} ligne(s) — {n_valides} valide(s) — "
            f"{n_erreurs} en erreur"
        )
        self.btn_importer.setEnabled(self.rapport.peut_importer)

    # --- Édition -------------------------------------------------------

    def _cellule_modifiee(self, item: QTableWidgetItem) -> None:
        if self.rapport is None:
            return
        col = item.column()
        if col not in (COL_NOM, COL_PRENOM, COL_SEXE, COL_DATE, COL_LIEU):
            return
        row = item.row()
        ligne_excel_item = self.table.item(row, COL_LIGNE)
        if ligne_excel_item is None:
            return
        ligne_excel = ligne_excel_item.data(Qt.UserRole)
        source = next(
            (ev.source for ev in self.rapport.lignes
             if ev.source.ligne_excel == ligne_excel),
            None,
        )
        if source is None:
            return
        if col == COL_NOM:
            source.nom = item.text()
        elif col == COL_PRENOM:
            source.prenom = item.text()
        elif col == COL_SEXE:
            source.sexe = item.text()
        elif col == COL_DATE:
            source.date_naissance = item.text().strip() or None
        elif col == COL_LIEU:
            source.lieu_naissance = item.text().strip() or None

        sources = [ev.source for ev in self.rapport.lignes]
        self.rapport = self.service.evaluer(sources, self.classe_id)
        self._rafraichir_affichage()

    def _maj_bouton_retirer(self) -> None:
        self.btn_retirer.setEnabled(
            self.rapport is not None
            and bool(self.table.selectionModel().selectedRows())
        )

    def _retirer_ligne(self) -> None:
        if self.rapport is None:
            return
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        ligne_excel_item = self.table.item(row, COL_LIGNE)
        if ligne_excel_item is None:
            return
        ligne_excel = ligne_excel_item.data(Qt.UserRole)
        sources = [
            ev.source for ev in self.rapport.lignes
            if ev.source.ligne_excel != ligne_excel
        ]
        self.rapport = self.service.evaluer(sources, self.classe_id)
        self._rafraichir_affichage()

    # --- Import ---------------------------------------------------------

    def _importer(self) -> None:
        if self.rapport is None or not self.rapport.peut_importer:
            return
        try:
            self.nb_importes = self.service.importer(self.rapport, self.classe_id)
        except ValueError as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        QMessageBox.information(
            self, "Import terminé",
            f"{self.nb_importes} élève(s) importé(s) dans la classe."
        )
        self.accept()
