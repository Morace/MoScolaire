"""Page « Saisie des notes » : saisie manuelle + import Excel multi-feuilles."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from repositories.classe_repository import ClasseRepository
from repositories.matiere_repository import MatiereRepository
from services.import_notes_service import ImportNotesService
from services.matiere_service import MatiereService
from services.note_service import NoteService
from ui.dialogs.saisie_eleve_dialog import SaisieEleveDialog


class SaisieNotesPage(QWidget):
    def __init__(self, note_service: NoteService, matiere_service: MatiereService, parent=None):
        super().__init__(parent)
        self.service = note_service
        self.matiere_service = matiere_service
        self.classe_repo = ClasseRepository(note_service.conn)
        self.mc_repo = MatiereRepository(note_service.conn)
        self.import_service = ImportNotesService(note_service)

        layout = QVBoxLayout(self)

        # --- Bloc 1 : saisie manuelle ---
        grp_man = QGroupBox("Saisie manuelle — élève par élève")
        form_man = QFormLayout(grp_man)
        self.combo_classe_man = QComboBox()
        self.combo_semestre_man = QComboBox()
        self.combo_semestre_man.addItem("Semestre 1", 1)
        self.combo_semestre_man.addItem("Semestre 2", 2)
        self.btn_commencer = QPushButton("Commencer la saisie…")
        self.btn_commencer.clicked.connect(self._ouvrir_saisie_manuelle)
        form_man.addRow("Classe", self.combo_classe_man)
        form_man.addRow("Semestre", self.combo_semestre_man)
        form_man.addRow(self.btn_commencer)
        layout.addWidget(grp_man)

        # --- Bloc 2 : import Excel ---
        grp_imp = QGroupBox("Import Excel")
        form_imp = QFormLayout(grp_imp)
        self.combo_classe_imp = QComboBox()
        self.combo_matiere_imp = QComboBox()
        self.combo_semestre_imp = QComboBox()
        self.combo_semestre_imp.addItem("Semestre 1", 1)
        self.combo_semestre_imp.addItem("Semestre 2", 2)
        self.btn_choisir = QPushButton("Choisir un fichier Excel…")
        self.btn_choisir.clicked.connect(self._importer_excel)
        form_imp.addRow("Classe", self.combo_classe_imp)
        form_imp.addRow("Matière (feuille)", self.combo_matiere_imp)
        form_imp.addRow("Semestre", self.combo_semestre_imp)
        form_imp.addRow(self.btn_choisir)
        layout.addWidget(grp_imp)

        aide = QLabel(
            "Import Excel : le classeur peut contenir plusieurs feuilles. "
            "Chaque feuille est associée à la matière de même nom "
            "(ALLEMAND, ANGLAIS, MATHS GENE, Conduite…). "
            "En-têtes reconnus : Nom, Prénoms, MI (ou Moy. interro), "
            "Devoir 1, Devoir 2, et Moy. pour la conduite."
        )
        aide.setWordWrap(True)
        layout.addWidget(aide)
        layout.addStretch(1)

        self.combo_classe_imp.currentIndexChanged.connect(self._charger_matieres)
        self._charger_classes()

    def _charger_classes(self) -> None:
        for combo in (self.combo_classe_man, self.combo_classe_imp):
            combo.blockSignals(True)
            combo.clear()
            for c in self.classe_repo.lister():
                combo.addItem(c.nom, c.id)
            combo.blockSignals(False)
        self._charger_matieres()

    def _charger_matieres(self) -> None:
        cid = self.combo_classe_imp.currentData()
        self.combo_matiere_imp.clear()
        if cid is None:
            return
        noms = {m.id: m for m in self.mc_repo.lister_matieres()}
        for mc in self.mc_repo.lister_pour_classe(cid):
            mat = noms.get(mc.matiere_id)
            nom = mat.nom if mat else f"#{mc.matiere_id}"
            self.combo_matiere_imp.addItem(nom, mc.id)

    def _ouvrir_saisie_manuelle(self) -> None:
        cid = self.combo_classe_man.currentData()
        semestre = self.combo_semestre_man.currentData() or 1
        if cid is None:
            QMessageBox.information(self, "Info", "Sélectionne une classe.")
            return
        dlg = SaisieEleveDialog(self.service, cid, semestre, parent=self)
        dlg.exec()

    def _importer_excel(self) -> None:
        cid = self.combo_classe_imp.currentData()
        mc_id = self.combo_matiere_imp.currentData()
        semestre = self.combo_semestre_imp.currentData() or 1
        if cid is None or mc_id is None:
            QMessageBox.information(self, "Info", "Choisis une classe et une matière.")
            return

        # Demander si on importe une seule matière ou tout le classeur
        reponse = QMessageBox.question(
            self, "Import multi-feuilles",
            "Le classeur contient-il plusieurs feuilles (une par matière) ?\n"
            "Oui : importe toutes les feuilles reconnues.\n"
            "Non : importe uniquement la feuille de la matière sélectionnée.",
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
        )
        if reponse == QMessageBox.Cancel:
            return

        chemin, _ = QFileDialog.getOpenFileName(
            self, "Fichier Excel des notes", "",
            "Classeurs Excel (*.xlsx *.xlsm)",
        )
        if not chemin:
            return

        if reponse == QMessageBox.Yes:
            self._importer_tout(chemin, cid, semestre)
        else:
            self._importer_matiere(chemin, cid, mc_id, semestre)

    def _importer_matiere(self, chemin, cid, mc_id, semestre):
        mc = self.mc_repo.obtenir_matiere_classe(mc_id)
        if mc is None:
            return
        try:
            rapport = self.import_service.lire(chemin, mc, cid)
        except ValueError as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        if rapport.en_erreur:
            msgs = "\n".join(
                f"Ligne {l.ligne_excel} : {l.statut}" for l in rapport.en_erreur[:10]
            )
            QMessageBox.warning(self, "Erreurs", "Corrige le fichier avant import.\n\n" + msgs)
            return
        try:
            n = self.import_service.importer(rapport, mc, cid, semestre, self.matiere_service)
        except ValueError as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        QMessageBox.information(self, "OK", f"{n} élève(s) importé(s).")

    def _importer_tout(self, chemin, cid, semestre):
        noms = {m.id: m for m in self.mc_repo.lister_matieres()}
        mc_par_nom = {}
        for mc in self.mc_repo.lister_pour_classe(cid):
            mat = noms.get(mc.matiere_id)
            if mat:
                mc_par_nom[mat.nom] = mc

        try:
            feuilles = self.import_service.lister_feuilles(chemin)
        except ValueError as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return

        # Dictionnaire normalisé pour associer une feuille à une matière
        from services.import_notes_service import _meme_feuille
        bilans = []
        erreurs = []
        for nom_feuille in feuilles:
            mc = next(
                (mc for nom_mat, mc in mc_par_nom.items() if _meme_feuille(nom_feuille, nom_mat)),
                None,
            )
            if mc is None:
                bilans.append(f"• {nom_feuille} : ignorée (pas de matière correspondante)")
                continue
            try:
                rapport = self.import_service.lire(chemin, mc, cid)
                if rapport.en_erreur:
                    erreurs.append(f"{nom_feuille} : {len(rapport.en_erreur)} erreur(s)")
                    continue
                nb = self.import_service.importer(rapport, mc, cid, semestre, self.matiere_service)
                bilans.append(f"• {nom_feuille} : {nb} élève(s) importé(s)")
            except ValueError as exc:
                erreurs.append(f"{nom_feuille} : {exc}")

        texte = "\n".join(bilans)
        if erreurs:
            texte += "\n\nErreurs :\n" + "\n".join(erreurs)
        QMessageBox.information(self, "Import terminé", texte)

    def showEvent(self, event):
        super().showEvent(event)
        self._charger_classes()