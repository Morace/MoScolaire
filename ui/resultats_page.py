"""Page Résultats : classement, stats par matière, honneur, difficulté."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView,
    QLabel, QPushButton, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from repositories.classe_repository import ClasseRepository
from repositories.matiere_repository import MatiereRepository
from services.calcul_service import arrondir_2
from services.resultats_service import ResultatsService


def _cellule(texte: str, editable: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(texte)
    if not editable: item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    return item

def _fmt(v) -> str:
    return "" if v is None else f"{arrondir_2(v):.2f}"


class ResultatsPage(QWidget):
    def __init__(self, resultats_service: ResultatsService, parent=None):
        super().__init__(parent)
        self.service = resultats_service
        self.classe_repo = ClasseRepository(resultats_service.conn)
        self.mc_repo = MatiereRepository(resultats_service.conn)

        layout = QVBoxLayout(self)
        h = QHBoxLayout()
        self.combo_classe = QComboBox()
        self.combo_semestre = QComboBox()
        self.combo_semestre.addItem("Semestre 1", 1)
        self.combo_semestre.addItem("Semestre 2", 2)
        self.combo_semestre.addItem("Année (Moy. Annuelle)", 0) # <-- Ajout
        self.btn_actualiser = QPushButton("Actualiser")
        self.btn_actualiser.clicked.connect(self._actualiser)
        h.addWidget(QLabel("Classe")); h.addWidget(self.combo_classe, 1)
        h.addWidget(QLabel("Période")); h.addWidget(self.combo_semestre)
        h.addWidget(self.btn_actualiser)
        layout.addLayout(h)

        self.label_message = QLabel("")
        self.label_message.setWordWrap(True)
        layout.addWidget(self.label_message)

        self.onglets = QTabWidget()
        self.onglets.addTab(self._onglet_classement(), "Classement")
        self.onglets.addTab(self._onglet_par_matiere(), "Par matière")
        self.onglets.addTab(self._onglet_recap(), "Récapitulatif")
        self.onglets.addTab(self._onglet_honneur(), "Tableau d'honneur")
        self.onglets.addTab(self._onglet_difficulte(), "En difficulté")
        layout.addWidget(self.onglets, 1)

        self._charger_classes()
        self.combo_classe.currentIndexChanged.connect(self._actualiser)
        self.combo_semestre.currentIndexChanged.connect(self._actualiser)

    def _onglet_classement(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w)
        bar_stats = QHBoxLayout()
        self.label_stats_classe = QLabel("—")
        self.label_stats_classe.setStyleSheet("font-weight: bold; color: #2c3e50;")
        bar_stats.addWidget(self.label_stats_classe, 1)
        bar_stats.addWidget(QLabel("Trier par :"))
        self.combo_tri_classement = QComboBox()
        self.combo_tri_classement.addItem("Rang", "RANG")
        self.combo_tri_classement.addItem("Nom (A-Z)", "NOM")
        self.combo_tri_classement.currentIndexChanged.connect(self._maj_tableau_classement)
        bar_stats.addWidget(self.combo_tri_classement)
        v.addLayout(bar_stats)

        self.table_classement = QTableWidget(0, 5, w)
        self.table_classement.setHorizontalHeaderLabels(["Rang", "Élève", "Moyenne", "Distinctions", "Statut"])
        self.table_classement.verticalHeader().setVisible(False)
        self.table_classement.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_classement.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        v.addWidget(self.table_classement)
        return w

    # ... (les autres onglets restent identiques) ...
    def _onglet_par_matiere(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w)
        h = QHBoxLayout()
        self.combo_matiere = QComboBox()
        self.combo_matiere.currentIndexChanged.connect(self._maj_stats)
        h.addWidget(QLabel("Matière")); h.addWidget(self.combo_matiere, 1)
        h.addWidget(QLabel("Trier par :"))
        self.combo_tri_matiere = QComboBox()
        self.combo_tri_matiere.addItem("Rang", "RANG"); self.combo_tri_matiere.addItem("Nom (A-Z)", "NOM")
        self.combo_tri_matiere.currentIndexChanged.connect(self._maj_stats)
        h.addWidget(self.combo_tri_matiere)
        v.addLayout(h)
        self.label_stats = QLabel("—"); self.label_stats.setWordWrap(True); self.label_stats.setStyleSheet("font-weight: bold;")
        v.addWidget(self.label_stats)
        self.table_par_matiere = QTableWidget(0, 5, w)
        self.table_par_matiere.setHorizontalHeaderLabels(["Rang", "Élève", "MI", "MS", "Appréciation"])
        self.table_par_matiere.verticalHeader().setVisible(False)
        self.table_par_matiere.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_par_matiere.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        v.addWidget(self.table_par_matiere)
        return w

    def _onglet_recap(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w)
        self.table_recap = QTableWidget(0, 3, w)
        self.table_recap.setHorizontalHeaderLabels(["Catégorie", "Élève", "Moyenne"])
        self.table_recap.verticalHeader().setVisible(False)
        self.table_recap.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_recap.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        v.addWidget(self.table_recap)
        return w

    def _onglet_honneur(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w)
        self.table_honneur = QTableWidget(0, 3, w)
        self.table_honneur.setHorizontalHeaderLabels(["Élève", "Moyenne", "Distinctions"])
        self.table_honneur.verticalHeader().setVisible(False)
        self.table_honneur.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_honneur.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        v.addWidget(self.table_honneur)
        return w

    def _onglet_difficulte(self) -> QWidget:
        w = QWidget(); v = QVBoxLayout(w)
        self.table_difficulte = QTableWidget(0, 3, w)
        self.table_difficulte.setHorizontalHeaderLabels(["Rang", "Élève", "Moyenne"])
        self.table_difficulte.verticalHeader().setVisible(False)
        self.table_difficulte.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_difficulte.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        v.addWidget(self.table_difficulte)
        return w

    def _charger_classes(self) -> None:
        self.combo_classe.blockSignals(True)
        self.combo_classe.clear()
        for c in self.classe_repo.lister():
            self.combo_classe.addItem(c.nom, c.id)
        self.combo_classe.blockSignals(False)
        self._actualiser()

    def _actualiser(self) -> None:
        cid = self.combo_classe.currentData()
        semestre = self.combo_semestre.currentData()
        if cid is None: return
        classe = self.classe_repo.obtenir(cid)
        if classe is None: return

        if classe.mode == "MA_MATIERE" and semestre != 0:
            self.label_message.setText("Mode « Ma matière seulement » : le classement général n'est pas disponible. Utilise l'onglet « Par matière ».")
            self.onglets.setTabEnabled(0, False)
            self.onglets.setTabEnabled(2, False)
            self.onglets.setTabEnabled(3, False)
            self.onglets.setTabEnabled(4, False)
            self.onglets.setCurrentIndex(1)
        else:
            self.label_message.setText("")
            for i in range(5): self.onglets.setTabEnabled(i, True)

        self._maj_tableau_classement()
        self._charger_matieres(cid)
        self._maj_stats()
        self._charger_recap(cid, semestre)
        self._charger_honneur(cid, semestre)
        self._charger_difficulte(cid, semestre)

    def _maj_tableau_classement(self) -> None:
        cid = self.combo_classe.currentData()
        semestre = self.combo_semestre.currentData()
        if cid is None: return

        if semestre == 0:
            # --- Affichage Annuel ---
            self.label_stats_classe.setText("Résultats de l'année scolaire (Moyenne = (S1 + 2×S2) / 3)")
            annuels = self.service.calculer_annuel(cid)
            eleves = self.service.eleve_repo.lister_par_classe(cid)
            resultats = []
            for e in eleves:
                moy, rang = annuels.get(e.id, (None, None))
                resultats.append({"eleve": e, "moyenne": moy, "rang": rang, "dist": ""})
        else:
            # --- Affichage Semestriel ---
            stats = self.service.stats_classe(cid, semestre)
            if stats.effectif > 0:
                self.label_stats_classe.setText(
                    f"Effectif : {stats.effectif} — Moyenne : {_fmt(stats.moyenne_generale)} — "
                    f"Réussite : {_fmt(stats.taux_reussite)}% (G: {_fmt(stats.taux_reussite_garcons)}% / F: {_fmt(stats.taux_reussite_filles)}%)"
                )
            else:
                self.label_stats_classe.setText("Aucune note saisie.")
            
            res = self.service.calculer_classe(cid, semestre)
            resultats = [
                {"eleve": r.eleve, "moyenne": r.moyenne_generale, "rang": r.rang, "dist": ", ".join(r.distinctions)}
                for r in res
            ]

        tri = self.combo_tri_classement.currentData()
        if tri == "NOM":
            resultats.sort(key=lambda r: (r["eleve"].nom, r["eleve"].prenom))
        else:
            resultats.sort(key=lambda r: (r["rang"] is None, r["rang"] or 9999))

        self.table_classement.setRowCount(0)
        for r in resultats:
            row = self.table_classement.rowCount()
            self.table_classement.insertRow(row)
            self.table_classement.setItem(row, 0, _cellule("" if r["rang"] is None else str(r["rang"])))
            self.table_classement.setItem(row, 1, _cellule(f"{r['eleve'].nom} {r['eleve'].prenom}"))
            self.table_classement.setItem(row, 2, _cellule(_fmt(r["moyenne"])))
            self.table_classement.setItem(row, 3, _cellule(r["dist"]))
            statut = "Complet" if r["moyenne"] is not None else "Incomplet"
            self.table_classement.setItem(row, 4, _cellule(statut))

    def _charger_matieres(self, cid: int) -> None:
        courant = self.combo_matiere.currentData()
        self.combo_matiere.blockSignals(True)
        self.combo_matiere.clear()
        noms = {m.id: m for m in self.mc_repo.lister_matieres()}
        for mc in self.mc_repo.lister_pour_classe(cid):
            mat = noms.get(mc.matiere_id)
            self.combo_matiere.addItem(mat.nom if mat else "?", mc.id)
        if courant is not None:
            idx = self.combo_matiere.findData(courant)
            if idx >= 0: self.combo_matiere.setCurrentIndex(idx)
        self.combo_matiere.blockSignals(False)

    def _maj_stats(self) -> None:
        cid = self.combo_classe.currentData()
        mc_id = self.combo_matiere.currentData()
        semestre = self.combo_semestre.currentData()
        self.table_par_matiere.setRowCount(0)
        
        # Le détail par matière n'est disponible que pour S1 et S2
        if cid is None or mc_id is None or semestre == 0:
            self.label_stats.setText("Sélectionne un semestre pour voir le détail par matière.")
            return
            
        stats = self.service.stats_matiere(cid, mc_id, semestre)
        if stats is None:
            self.label_stats.setText("—"); return
        self.label_stats.setText(
            f"Effectif : {stats.effectif} — Moy : {_fmt(stats.moyenne)} — Min : {_fmt(stats.minimum)} — "
            f"Max : {_fmt(stats.maximum)} — Réussite : {_fmt(stats.taux_reussite)} % — Écart-type : {_fmt(stats.ecart_type)}"
        )
        
        resultats = self.service.calculer_classe(cid, semestre)
        lignes = []
        for r in resultats:
            rm = r.resultats.get(mc_id)
            if rm is None or rm.exclue: continue
            lignes.append((rm.rang, r, rm))
            
        tri = self.combo_tri_matiere.currentData()
        if tri == "NOM": lignes.sort(key=lambda t: (t[1].eleve.nom, t[1].eleve.prenom))
        else: lignes.sort(key=lambda t: (t[0] is None, t[0] or 9999))

        for rang, r, rm in lignes:
            row = self.table_par_matiere.rowCount()
            self.table_par_matiere.insertRow(row)
            self.table_par_matiere.setItem(row, 0, _cellule("" if rang is None else str(rang)))
            self.table_par_matiere.setItem(row, 1, _cellule(f"{r.eleve.nom} {r.eleve.prenom}"))
            self.table_par_matiere.setItem(row, 2, _cellule(_fmt(rm.resultat.mi)))
            self.table_par_matiere.setItem(row, 3, _cellule(_fmt(rm.resultat.ms)))
            self.table_par_matiere.setItem(row, 4, _cellule(rm.resultat.appreciation))

    def _charger_recap(self, cid: int, semestre: int) -> None:
        if semestre == 0:
            self.table_recap.setRowCount(0)
            return
        recap = self.service.recap_meilleur_dernier(cid, semestre)
        self.table_recap.setRowCount(0)
        lignes = [
            ("Meilleur élève (G)", recap.premier_garcon), ("Meilleure élève (F)", recap.premiere_fille),
            ("Dernier élève (G)", recap.dernier_garcon), ("Dernière élève (F)", recap.derniere_fille),
        ]
        for titre, r in lignes:
            row = self.table_recap.rowCount()
            self.table_recap.insertRow(row)
            self.table_recap.setItem(row, 0, _cellule(titre))
            self.table_recap.setItem(row, 1, _cellule(f"{r.eleve.nom} {r.eleve.prenom}" if r else "—"))
            self.table_recap.setItem(row, 2, _cellule(_fmt(r.moyenne_generale) if r else "—"))

    def _charger_honneur(self, cid: int, semestre: int) -> None:
        if semestre == 0:
            self.table_honneur.setRowCount(0)
            return
        lignes = self.service.tableau_honneur(cid, semestre)
        self.table_honneur.setRowCount(0)
        for r in lignes:
            row = self.table_honneur.rowCount()
            self.table_honneur.insertRow(row)
            self.table_honneur.setItem(row, 0, _cellule(f"{r.eleve.nom} {r.eleve.prenom}"))
            self.table_honneur.setItem(row, 1, _cellule(_fmt(r.moyenne_generale)))
            self.table_honneur.setItem(row, 2, _cellule(", ".join(r.distinctions)))

    def _charger_difficulte(self, cid: int, semestre: int) -> None:
        if semestre == 0:
            self.table_difficulte.setRowCount(0)
            return
        lignes = self.service.eleves_en_difficulte(cid, semestre)
        self.table_difficulte.setRowCount(0)
        for r in lignes:
            row = self.table_difficulte.rowCount()
            self.table_difficulte.insertRow(row)
            self.table_difficulte.setItem(row, 0, _cellule("" if r.rang is None else str(r.rang)))
            self.table_difficulte.setItem(row, 1, _cellule(f"{r.eleve.nom} {r.eleve.prenom}"))
            self.table_difficulte.setItem(row, 2, _cellule(_fmt(r.moyenne_generale)))

    def showEvent(self, event):
        super().showEvent(event)
        courant = self.combo_classe.currentData()
        self.combo_classe.blockSignals(True)
        self.combo_classe.clear()
        for c in self.classe_repo.lister(): self.combo_classe.addItem(c.nom, c.id)
        if courant is not None:
            idx = self.combo_classe.findData(courant)
            if idx >= 0: self.combo_classe.setCurrentIndex(idx)
        self.combo_classe.blockSignals(False)
        self._actualiser()
