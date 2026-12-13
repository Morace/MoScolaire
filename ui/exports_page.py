"""Page Export : génération des PDF et Excel."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from exports.excel_export import generer_tableau_classe_excel
from exports.pdf_bulletin import generer_bulletins_pdf
from exports.pdf_tableau_classe import generer_tableau_classe_pdf
from repositories.classe_repository import ClasseRepository


class ExportsPage(QWidget):
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.classe_repo = ClasseRepository(conn)

        layout = QVBoxLayout(self)

        grp = QGroupBox("Génération des documents")
        form = QFormLayout(grp)

        self.combo_classe = QComboBox()
        self.combo_semestre = QComboBox()
        self.combo_semestre.addItem("Semestre 1", 1)
        self.combo_semestre.addItem("Semestre 2", 2)
        
        form.addRow("Classe", self.combo_classe)
        form.addRow("Semestre", self.combo_semestre)

        self.btn_pdf_tab = QPushButton("Exporter le tableau de classe (PDF)")
        self.btn_pdf_tab.clicked.connect(self._export_pdf_tab)
        
        self.btn_xls_tab = QPushButton("Exporter le tableau de classe (Excel)")
        self.btn_xls_tab.clicked.connect(self._export_excel_tab)
        
        self.btn_pdf_bulletins = QPushButton("Générer les bulletins individuels (PDF)")
        self.btn_pdf_bulletins.clicked.connect(self._export_pdf_bulletins)
        self.btn_pdf_bulletins.setStyleSheet("font-weight: bold; background-color: #2980B9; color: white; padding: 8px;")

        form.addRow(self.btn_pdf_tab)
        form.addRow(self.btn_xls_tab)
        form.addRow(self.btn_pdf_bulletins)
        
        layout.addWidget(grp)
        
        aide = QLabel(
            "Les bulletins sont générés en un seul fichier PDF (une page par élève). "
            "L'en-tête et les signatures utilisent les informations saisies dans les paramètres."
        )
        aide.setWordWrap(True)
        layout.addWidget(aide)
        layout.addStretch(1)

        self._charger_classes()

    def _charger_classes(self):
        self.combo_classe.clear()
        for c in self.classe_repo.lister():
            self.combo_classe.addItem(c.nom, c.id)

    def _export_pdf_tab(self):
        cid = self.combo_classe.currentData()
        semestre = self.combo_semestre.currentData() or 1
        if not cid:
            return
        nom = self.combo_classe.currentText()
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le tableau PDF",
            f"Tableau_{nom}_S{semestre}.pdf", "PDF (*.pdf)"
        )
        if not chemin:
            return
        try:
            generer_tableau_classe_pdf(self.conn, cid, semestre, chemin)
            QMessageBox.information(self, "Succès", "PDF généré avec succès.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la génération :\n{e}")

    def _export_excel_tab(self):
        cid = self.combo_classe.currentData()
        semestre = self.combo_semestre.currentData() or 1
        if not cid:
            return
        nom = self.combo_classe.currentText()
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le tableau Excel",
            f"Tableau_{nom}_S{semestre}.xlsx", "Excel (*.xlsx)"
        )
        if not chemin:
            return
        try:
            generer_tableau_classe_excel(self.conn, cid, semestre, chemin)
            QMessageBox.information(self, "Succès", "Fichier Excel généré avec succès.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la génération :\n{e}")

    def _export_pdf_bulletins(self):
        cid = self.combo_classe.currentData()
        semestre = self.combo_semestre.currentData() or 1
        if not cid:
            return
        nom = self.combo_classe.currentText()
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer les bulletins",
            f"Bulletins_{nom}_S{semestre}.pdf", "PDF (*.pdf)"
        )
        if not chemin:
            return
        try:
            generer_bulletins_pdf(self.conn, cid, semestre, chemin)
            QMessageBox.information(self, "Succès", "Les bulletins ont été générés avec succès.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la génération :\n{e}")

    def showEvent(self, event):
        super().showEvent(event)
        courant = self.combo_classe.currentData()
        self._charger_classes()
        if courant:
            idx = self.combo_classe.findData(courant)
            if idx >= 0:
                self.combo_classe.setCurrentIndex(idx)
