"""Page « Mes classes » : classes + élèves de la classe sélectionnée."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
    QInputDialog,
    QLineEdit,
)

from repositories.annee_scolaire_repository import AnneeScolaireRepository
from services.auth_service import AuthService
from services.classe_service import ClasseService
from services.cloture_service import ClotureService
from services.eleve_service import EleveService
from services.import_excel_service import ImportElevesService
from services.matiere_service import MatiereService
from ui.dialogs.classe_dialog import ClasseDialog
from ui.dialogs.eleve_dialog import EleveDialog
from ui.dialogs.import_eleves_dialog import ImportElevesDialog
from ui.dialogs.matieres_classe_dialog import MatieresClasseDialog


class MesClassesPage(QWidget):
    def __init__(
        self,
        classe_service: ClasseService,
        eleve_service: EleveService,
        matiere_service: MatiereService,
        annee_repo: AnneeScolaireRepository,
        auth_service: AuthService,
        parent=None,
    ):
        super().__init__(parent)
        self.classe_service = classe_service
        self.eleve_service = eleve_service
        self.matiere_service = matiere_service
        self.annee_repo = annee_repo
        self.auth_service = auth_service
        self.cloture_service = ClotureService(classe_service.conn)
        self.import_service = ImportElevesService(eleve_service)

        self.annee_active = self.annee_repo.active()
        if self.annee_active is None:
            raise RuntimeError("Aucune année scolaire active.")

        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel(
                f"<h3>Année scolaire active : {self.annee_active.libelle}</h3>"
            )
        )

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._construire_panneau_classes())
        splitter.addWidget(self._construire_panneau_eleves())
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        layout.addWidget(splitter, 1)

        self._recharger_classes()

    # --- Construction ---------------------------------------------------

    def _construire_panneau_classes(self) -> QWidget:
        panneau = QWidget()
        v = QVBoxLayout(panneau)
        v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(QLabel("<b>Classes</b>"))

        self.modele_classes = QStandardItemModel(0, 3, self)
        self.modele_classes.setHorizontalHeaderLabels(["Nom", "Niveau", "Mode"])
        self.table_classes = QTableView()
        self.table_classes.setModel(self.modele_classes)
        self.table_classes.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_classes.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_classes.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_classes.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_classes.selectionModel().selectionChanged.connect(
            self._classe_selectionnee_change
        )
        v.addWidget(self.table_classes, 1)

        h = QHBoxLayout()
        self.btn_ajout_classe = QPushButton("Ajouter")
        self.btn_mod_classe = QPushButton("Modifier")
        self.btn_sup_classe = QPushButton("Supprimer")
        self.btn_matieres_classe = QPushButton("Matières…")
        self.btn_ajout_classe.clicked.connect(self._ajouter_classe)
        self.btn_mod_classe.clicked.connect(self._modifier_classe)
        self.btn_sup_classe.clicked.connect(self._supprimer_classe)
        self.btn_matieres_classe.clicked.connect(self._configurer_matieres)
        h.addWidget(self.btn_ajout_classe)
        h.addWidget(self.btn_mod_classe)
        h.addWidget(self.btn_sup_classe)
        h.addWidget(self.btn_matieres_classe)
        v.addLayout(h)

        # --- Groupe Clôture ---
        grp_cloture = QWidget()
        h_clot = QHBoxLayout(grp_cloture)
        h_clot.setContentsMargins(0, 10, 0, 0)
        h_clot.addWidget(QLabel("<b>Verrouillage :</b>"))
        self.combo_semestre_cloture = QComboBox()
        self.combo_semestre_cloture.addItem("Semestre 1", 1)
        self.combo_semestre_cloture.addItem("Semestre 2", 2)
        self.btn_toggle_cloture = QPushButton("Clôturer")
        self.btn_toggle_cloture.clicked.connect(self._toggle_cloture)
        h_clot.addWidget(self.combo_semestre_cloture, 1)
        h_clot.addWidget(self.btn_toggle_cloture)
        v.addWidget(grp_cloture)
        # ---------------------

        return panneau

    def _construire_panneau_eleves(self) -> QWidget:
        panneau = QWidget()
        v = QVBoxLayout(panneau)
        v.setContentsMargins(0, 0, 0, 0)

        self.label_eleves = QLabel("<b>Élèves</b> — sélectionne une classe")
        v.addWidget(self.label_eleves)

        self.modele_eleves = QStandardItemModel(0, 6, self)
        self.modele_eleves.setHorizontalHeaderLabels(
            ["N°", "Nom", "Prénom", "Sexe", "Redoublant", "Spécial"]
        )
        self.table_eleves = QTableView()
        self.table_eleves.setModel(self.modele_eleves)
        self.table_eleves.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_eleves.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_eleves.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_eleves.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        v.addWidget(self.table_eleves, 1)

        h = QHBoxLayout()
        self.btn_ajout_eleve = QPushButton("Ajouter")
        self.btn_mod_eleve = QPushButton("Modifier")
        self.btn_sup_eleve = QPushButton("Supprimer")
        self.btn_import_excel = QPushButton("Importer Excel…")
        self.btn_haut = QPushButton("Monter")
        self.btn_bas = QPushButton("Descendre")
        self.btn_ajout_eleve.clicked.connect(self._ajouter_eleve)
        self.btn_mod_eleve.clicked.connect(self._modifier_eleve)
        self.btn_sup_eleve.clicked.connect(self._supprimer_eleve)
        self.btn_import_excel.clicked.connect(self._importer_excel)
        self.btn_haut.clicked.connect(lambda: self._deplacer(-1))
        self.btn_bas.clicked.connect(lambda: self._deplacer(+1))
        h.addWidget(self.btn_ajout_eleve)
        h.addWidget(self.btn_mod_eleve)
        h.addWidget(self.btn_sup_eleve)
        h.addWidget(self.btn_import_excel)
        h.addStretch(1)
        h.addWidget(self.btn_haut)
        h.addWidget(self.btn_bas)
        v.addLayout(h)

        self._maj_boutons_eleves(actif=False)
        return panneau

    # --- Chargement -----------------------------------------------------

    def _recharger_classes(self) -> None:
        self.modele_classes.removeRows(0, self.modele_classes.rowCount())
        for classe in self.classe_service.lister(self.annee_active.id):
            mode = (
                "Professeur principal"
                if classe.mode == "PROFESSEUR_PRINCIPAL"
                else "Ma matière seulement"
            )
            ligne = [
                QStandardItem(classe.nom),
                QStandardItem(classe.niveau),
                QStandardItem(mode),
            ]
            for item in ligne:
                item.setData(classe.id, Qt.UserRole)
            self.modele_classes.appendRow(ligne)

    def _recharger_eleves(self, classe_id: int) -> None:
        self.modele_eleves.removeRows(0, self.modele_eleves.rowCount())
        eleves = self.eleve_service.lister(classe_id)
        for idx, eleve in enumerate(eleves, start=1):
            ligne = [
                QStandardItem(str(idx)),
                QStandardItem(eleve.nom),
                QStandardItem(eleve.prenom),
                QStandardItem(eleve.sexe),
                QStandardItem("Oui" if eleve.redoublant else ""),
                QStandardItem("Oui" if eleve.eleve_special else ""),
            ]
            for item in ligne:
                item.setData(eleve.id, Qt.UserRole)
            self.modele_eleves.appendRow(ligne)
        nom = self._classe_courante_nom()
        self.label_eleves.setText(
            f"<b>Élèves</b> — {nom} — effectif : {len(eleves)}"
        )
        self._maj_boutons_eleves(actif=True)

    def _maj_boutons_eleves(self, actif: bool) -> None:
        for btn in (
            self.btn_ajout_eleve,
            self.btn_mod_eleve,
            self.btn_sup_eleve,
            self.btn_import_excel,
            self.btn_haut,
            self.btn_bas,
            self.btn_toggle_cloture,
        ):
            btn.setEnabled(actif)

    def _maj_etat_cloture(self):
        cid = self._classe_id_courante()
        if not cid:
            return
        semestre = self.combo_semestre_cloture.currentData() or 1
        est_clos = self.cloture_service.est_cloture(cid, semestre)
        if est_clos:
            self.btn_toggle_cloture.setText("Déverrouiller")
            self.btn_toggle_cloture.setStyleSheet("background-color: #e67e22; color: white;")
        else:
            self.btn_toggle_cloture.setText("Clôturer")
            self.btn_toggle_cloture.setStyleSheet("")

    # --- Helpers --------------------------------------------------------

    def _classe_id_courante(self) -> int | None:
        indexes = self.table_classes.selectionModel().selectedRows()
        if not indexes:
            return None
        item = self.modele_classes.item(indexes[0].row(), 0)
        return item.data(Qt.UserRole) if item else None

    def _eleve_id_courant(self) -> int | None:
        indexes = self.table_eleves.selectionModel().selectedRows()
        if not indexes:
            return None
        item = self.modele_eleves.item(indexes[0].row(), 0)
        return item.data(Qt.UserRole) if item else None

    def _classe_courante_nom(self) -> str:
        idx = self.table_classes.selectionModel().selectedRows()
        if not idx:
            return "—"
        return self.modele_classes.item(idx[0].row(), 0).text()

    # --- Slots ----------------------------------------------------------

    def _classe_selectionnee_change(self, *_):
        cid = self._classe_id_courante()
        if cid is None:
            self.modele_eleves.removeRows(0, self.modele_eleves.rowCount())
            self.label_eleves.setText("<b>Élèves</b> — sélectionne une classe")
            self._maj_boutons_eleves(actif=False)
            return
        self._recharger_eleves(cid)
        self._maj_etat_cloture()

    def _toggle_cloture(self):
        cid = self._classe_id_courante()
        if not cid:
            return
        semestre = self.combo_semestre_cloture.currentData() or 1
        est_clos = self.cloture_service.est_cloture(cid, semestre)
        
        if est_clos:
            # Déverrouillage : demande le code
            code, ok = QInputDialog.getText(
                self, "Code de déblocage",
                "Saisissez le code de déblocage :", QLineEdit.Password
            )
            if not ok:
                return
            if not self.auth_service.verifier_code_deblocage(code):
                QMessageBox.warning(self, "Erreur", "Code de déblocage incorrect.")
                return
            self.cloture_service.deverrouiller(cid, semestre)
            QMessageBox.information(self, "Succès", "Semestre déverrouillé.")
        else:
            if QMessageBox.question(
                self, "Confirmer",
                f"Clôturer le semestre {semestre} pour cette classe ? "
                "Les notes ne pourront plus être modifiées.",
            ) != QMessageBox.Yes:
                return
            self.cloture_service.cloturer(cid, semestre)
            QMessageBox.information(self, "Succès", "Semestre clôturé.")
            
        self._maj_etat_cloture()

    def _ajouter_classe(self) -> None:
        dlg = ClasseDialog(
            self.classe_service, self.matiere_service,
            self.annee_active.id, parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            self._recharger_classes()

    def _modifier_classe(self) -> None:
        cid = self._classe_id_courante()
        if cid is None:
            QMessageBox.information(self, "Info", "Sélectionne une classe.")
            return
        classe = self.classe_service.obtenir(cid)
        dlg = ClasseDialog(
            self.classe_service, self.matiere_service,
            self.annee_active.id, classe=classe, parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            self._recharger_classes()

    def _supprimer_classe(self) -> None:
        cid = self._classe_id_courante()
        if cid is None:
            return
        nom = self._classe_courante_nom()
        if QMessageBox.question(
            self, "Confirmer",
            f"Supprimer la classe « {nom} » et tous ses élèves ?",
        ) != QMessageBox.Yes:
            return
        self.classe_service.supprimer(cid)
        self._recharger_classes()
        self._classe_selectionnee_change()

    def _configurer_matieres(self) -> None:
        cid = self._classe_id_courante()
        if cid is None:
            QMessageBox.information(self, "Info", "Sélectionne une classe.")
            return
        dlg = MatieresClasseDialog(
            self.matiere_service, cid, self._classe_courante_nom(), parent=self,
        )
        dlg.exec()

    def _ajouter_eleve(self) -> None:
        cid = self._classe_id_courante()
        if cid is None:
            return
        dlg = EleveDialog(self.eleve_service, cid, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._recharger_eleves(cid)

    def _modifier_eleve(self) -> None:
        cid = self._classe_id_courante()
        eid = self._eleve_id_courant()
        if cid is None or eid is None:
            return
        eleve = self.eleve_service.obtenir(eid)
        dlg = EleveDialog(self.eleve_service, cid, eleve=eleve, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._recharger_eleves(cid)

    def _supprimer_eleve(self) -> None:
        cid = self._classe_id_courante()
        eid = self._eleve_id_courant()
        if cid is None or eid is None:
            return
        eleve = self.eleve_service.obtenir(eid)
        if QMessageBox.question(
            self, "Confirmer",
            f"Supprimer {eleve.nom} {eleve.prenom} ?",
        ) != QMessageBox.Yes:
            return
        self.eleve_service.supprimer(eid)
        self._recharger_eleves(cid)

    def _deplacer(self, direction: int) -> None:
        cid = self._classe_id_courante()
        eid = self._eleve_id_courant()
        if cid is None or eid is None:
            return
        eleves = self.eleve_service.lister(cid)
        ids = [e.id for e in eleves]
        i = ids.index(eid)
        j = i + direction
        if j < 0 or j >= len(ids):
            return
        ids[i], ids[j] = ids[j], ids[i]
        self.eleve_service.reordonner(cid, ids)
        self._recharger_eleves(cid)
        for row in range(self.modele_eleves.rowCount()):
            if self.modele_eleves.item(row, 0).data(Qt.UserRole) == eid:
                self.table_eleves.selectRow(row)
                break

    def _importer_excel(self) -> None:
        cid = self._classe_id_courante()
        if cid is None:
            return
        nom = self._classe_courante_nom()
        dlg = ImportElevesDialog(self.import_service, cid, nom, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._recharger_eleves(cid)
