"""Saisie des notes élève par élève : toutes les matières, calculs verrouillés."""
from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.note_service import NoteErreur, NoteService


class SaisieEleveDialog(QDialog):
    def __init__(
        self,
        note_service: NoteService,
        classe_id: int,
        semestre: int,
        parent=None,
    ):
        super().__init__(parent)
        self.service = note_service
        self.classe_id = classe_id
        self.semestre = semestre

        self.classe = self.service.classe_repo.obtenir(classe_id)
        self.eleves = self.service.eleve_repo.lister_par_classe(classe_id)
        self.matieres = self.service.mc_repo.lister_pour_classe(classe_id)
        self.noms_matieres = {
            m.id: m for m in self.service.mc_repo.lister_matieres()
        }
        self.index = 0
        self._champs_courants: list[tuple[QLineEdit, object, str]] = []

        titre = "Saisie des notes — élève par élève"
        if self.classe is not None:
            titre = f"Saisie — {self.classe.nom} — Semestre {self.semestre}"
        self.setWindowTitle(titre)
        self.setModal(True)
        
        self.setMinimumSize(850, 600)

        layout = QVBoxLayout(self)

        self.label_eleve = QLabel("—")
        f = self.label_eleve.font(); f.setPointSize(16); f.setBold(True)
        self.label_eleve.setFont(f)
        layout.addWidget(self.label_eleve)

        self.label_position = QLabel("—")
        layout.addWidget(self.label_position)

        ligne = QFrame()
        ligne.setFrameShape(QFrame.HLine)
        layout.addWidget(ligne)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.conteneur = QWidget()
        self.layout_conteneur = QVBoxLayout(self.conteneur)
        self.layout_conteneur.addStretch(1)
        self.scroll.setWidget(self.conteneur)
        layout.addWidget(self.scroll, 1)

        # Barre de progression
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        layout.addWidget(self.progress)

        # Boutons
        h = QHBoxLayout()
        self.btn_precedent = QPushButton("◀ Précédent")
        self.btn_precedent.clicked.connect(lambda: self._deplacer(-1))
        
        self.btn_suivant = QPushButton("Suivant ▶")
        self.btn_suivant.setDefault(True)
        self.btn_suivant.clicked.connect(lambda: self._deplacer(+1))
        
        self.btn_progression = QPushButton("Voir la progression")
        self.btn_progression.clicked.connect(self._ouvrir_progression)
        
        self.btn_fermer = QPushButton("Fermer")
        self.btn_fermer.clicked.connect(self.accept)
        
        h.addWidget(self.btn_precedent)
        h.addWidget(self.btn_suivant)
        h.addStretch(1)
        h.addWidget(self.btn_progression)
        h.addWidget(self.btn_fermer)
        layout.addLayout(h)

        if not self.eleves or not self.matieres:
            self.label_eleve.setText(
                "Aucun élève ou aucune matière configurée pour cette classe."
            )
            self.btn_precedent.setEnabled(False)
            self.btn_suivant.setEnabled(False)
            self.btn_progression.setEnabled(False)
            return

        self._charger_eleve()

    def _eleve_courant(self):
        if not self.eleves:
            return None
        return self.eleves[self.index]

    def _matieres_pour_eleve(self, eleve):
        """Filtre EPS pour un élève inapte au sport."""
        resultat = []
        for mc in self.matieres:
            mat = self.noms_matieres.get(mc.matiere_id)
            nom = mat.nom if mat else ""
            if eleve.inapte_sport and (
                "eps" in nom.lower() or "sport" in nom.lower()
            ):
                continue
            resultat.append(mc)
        return resultat

    def _charger_eleve(self) -> None:
        # Vider le conteneur
        while self.layout_conteneur.count():
            item = self.layout_conteneur.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._champs_courants = []

        eleve = self._eleve_courant()
        if eleve is None:
            return

        self.label_eleve.setText(f"{eleve.nom} {eleve.prenom}")
        self.label_position.setText(
            f"Élève {self.index + 1} sur {len(self.eleves)}"
        )

        # Bouton Terminer sur le dernier élève
        if self.index == len(self.eleves) - 1:
            self.btn_suivant.setText("Terminer")
        else:
            self.btn_suivant.setText("Suivant ▶")

        notes_par_mc = self.service.notes_eleve(eleve.id, self.semestre)

        if eleve.eleve_special:
            lbl = QLabel(
                "Élève spécial : la saisie manuelle des notes et moyennes "
                "n'est pas encore disponible dans cette version."
            )
            lbl.setWordWrap(True)
            self.layout_conteneur.addWidget(lbl)
            self.layout_conteneur.addStretch(1)
            self._maj_progression()
            return

        matieres = self._matieres_pour_eleve(eleve)
        if not matieres:
            lbl = QLabel(
                "Aucune matière active pour cet élève "
                "(toutes exclues ou aucune configurée)."
            )
            lbl.setWordWrap(True)
            self.layout_conteneur.addWidget(lbl)
            self.layout_conteneur.addStretch(1)
            self._maj_progression()
            return

        for mc in matieres:
            notes = notes_par_mc.get(mc.id, {})
            carte = self._construire_carte(mc, notes)
            self.layout_conteneur.addWidget(carte)
        self.layout_conteneur.addStretch(1)
        self._maj_progression()

        # --- REMONTER LE SCROLL EN HAUT ---
        self.scroll.verticalScrollBar().setValue(0)

    def _construire_carte(self, mc, notes) -> QWidget:
        mat = self.noms_matieres.get(mc.matiere_id)
        nom = mat.nom if mat else f"#{mc.matiere_id}"
        
        titre = nom
        if mc.note_unique:
            titre += " (note unique)"
        elif mc.mode_interrogations == "MI":
            titre += " (MI direct)"

        grp = QGroupBox(titre)
        h = QHBoxLayout(grp)

        types = self.service.types_attendus(mc)
        champs: dict[str, QLineEdit] = {}
        for type_ in types:
            bloc = QVBoxLayout()
            lbl = QLabel(type_)
            lbl.setAlignment(Qt.AlignCenter)
            edit = QLineEdit()
            edit.setMaximumWidth(64)
            edit.setAlignment(Qt.AlignCenter)
            val = notes.get(type_)
            if val is not None:
                edit.setText(format(val, "f"))
            edit.editingFinished.connect(
                lambda e=edit, m=mc, t=type_: self._saisir(e, m, t)
            )
            self._champs_courants.append((edit, mc, type_))
            bloc.addWidget(lbl)
            bloc.addWidget(edit)
            h.addLayout(bloc)
            champs[type_] = edit

        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        h.addWidget(sep)

        # --- Affichage des résultats (MI, MS, Note Coef, Appr.) ---
        lbl_mi_val = QLabel("—")
        lbl_ms_val = QLabel("—")
        lbl_coef_val = QLabel("—")  # NOUVEAU : Note coefficientée
        lbl_appr = QLabel("—")
        
        for titre_auto, val_lbl in (
            ("MI", lbl_mi_val), 
            ("MS", lbl_ms_val), 
            (f"Note coef. ({mc.coefficient})", lbl_coef_val), # NOUVEAU
            ("Appr.", lbl_appr)
        ):
            bloc = QVBoxLayout()
            lbl = QLabel(titre_auto)
            lbl.setAlignment(Qt.AlignCenter)
            val_lbl.setAlignment(Qt.AlignCenter)
            val_lbl.setStyleSheet("font-weight: bold;")
            bloc.addWidget(lbl)
            bloc.addWidget(val_lbl)
            h.addLayout(bloc)

        grp._labels_auto = (lbl_mi_val, lbl_ms_val, lbl_coef_val, lbl_appr)
        grp._mc = mc
        grp._champs = champs

        self._rafraichir_labels_matiere(grp)
        return grp

    def _rafraichir_labels_matiere(self, grp: QGroupBox) -> None:
        mc = grp._mc
        eleve = self._eleve_courant()
        if eleve is None:
            return
        notes = self.service.notes_eleve(eleve.id, self.semestre).get(mc.id, {})
        r = self.service.evaluer_mc_pour_eleve(eleve.id, mc, self.semestre, notes)
        
        lbl_mi, lbl_ms, lbl_coef, lbl_appr = grp._labels_auto
        lbl_mi.setText("—" if r.mi is None else f"{r.mi:.2f}")
        lbl_ms.setText("—" if r.ms is None else f"{r.ms:.2f}")
        lbl_coef.setText("—" if r.note_coef is None else f"{r.note_coef:.2f}")
        lbl_appr.setText(r.appreciation or "—")

    def _saisir(self, edit: QLineEdit, mc, type_: str) -> None:
        eleve = self._eleve_courant()
        if eleve is None:
            return
        texte = edit.text().strip()
        try:
            self.service.enregistrer(
                eleve.id, mc, self.semestre, type_, texte,
                absente=(texte == ""),
            )
        except NoteErreur as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            notes = self.service.notes_eleve(eleve.id, self.semestre).get(mc.id, {})
            val = notes.get(type_)
            edit.setText("" if val is None else format(val, "f"))
            return
        parent = edit.parentWidget()
        while parent is not None and not isinstance(parent, QGroupBox):
            parent = parent.parentWidget()
        if isinstance(parent, QGroupBox) and hasattr(parent, "_mc"):
            self._rafraichir_labels_matiere(parent)
        self._maj_progression()

    def _verifier_avant_suivant(self) -> bool:
        eleve = self._eleve_courant()
        if eleve is None:
            return True
        manquantes = self.service.notes_manquantes_eleve(
            eleve.id, self.classe_id, self.semestre
        )
        if not manquantes:
            return True
        apercu = ", ".join(manquantes[:6])
        if len(manquantes) > 6:
            apercu += f"… (+{len(manquantes) - 6})"
        reponse = QMessageBox.question(
            self, "Notes manquantes",
            f"Il manque : {apercu}.\n\nPasser quand même ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        return reponse == QMessageBox.Yes

    def _deplacer(self, delta: int) -> None:
        if not self.eleves:
            return
        if delta > 0 and not self._verifier_avant_suivant():
            return
        
        nouveau = self.index + delta
        
        if nouveau >= len(self.eleves):
            self.accept()
            return

        if nouveau >= 0:
            self.index = nouveau
            self._charger_eleve()

    def _ouvrir_progression(self) -> None:
        from ui.dialogs.progression_dialog import ProgressionDialog
        dlg = ProgressionDialog(
            self.service, self.classe_id, self.semestre,
            index_actuel=self.index, parent=self,
        )
        if dlg.exec() == QDialog.Accepted and dlg.choix_index is not None:
            self.index = dlg.choix_index
            self._charger_eleve()

    def _maj_progression(self) -> None:
        if not self.eleves:
            self.progress.setValue(0)
            return
        total = len(self.eleves)
        complets = 0
        incomplets = 0
        for e in self.eleves:
            manquantes = self.service.notes_manquantes_eleve(
                e.id, self.classe_id, self.semestre
            )
            if e.eleve_special:
                continue
            if manquantes:
                incomplets += 1
            else:
                complets += 1
        self.progress.setMaximum(total)
        self.progress.setValue(self.index + 1)
        self.progress.setFormat(
            f"Élève {self.index + 1}/{total} — "
            f"{complets} complets, {incomplets} incomplet(s)"
        )
