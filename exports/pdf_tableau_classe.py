"""Export PDF du tableau de classe."""
from __future__ import annotations

import sqlite3

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from repositories.classe_repository import ClasseRepository
from services.calcul_service import arrondir_2
from services.resultats_service import ResultatsService


def _fmt(v) -> str:
    if v is None:
        return ""
    return f"{arrondir_2(v):.2f}"


def generer_tableau_classe_pdf(
    conn: sqlite3.Connection, classe_id: int, semestre: int, chemin_dest: str
):
    classe = ClasseRepository(conn).obtenir(classe_id)
    if not classe:
        raise ValueError("Classe introuvable.")

    service = ResultatsService(conn)
    resultats = service.calculer_classe(classe_id, semestre)
    matieres = list(resultats[0].resultats.values()) if resultats else []
    matieres.sort(key=lambda x: (x.matiere.groupe, x.matiere.nom))

    doc = SimpleDocTemplate(
        chemin_dest, pagesize=landscape(A4),
        rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20,
    )
    elements = []
    styles = getSampleStyleSheet()

    titre = f"Tableau de classe — {classe.nom} — Semestre {semestre}"
    elements.append(Paragraph(titre, styles["Title"]))
    elements.append(Spacer(1, 10))

    entetes = ["Rang", "Nom & Prénom", "Sexe"]
    for m in matieres:
        entetes.append(m.matiere.nom)
    entetes.extend(["Moy.", "Appréc."])

    data = [entetes]
    for r in resultats:
        ligne = [
            str(r.rang or ""),
            f"{r.eleve.nom} {r.eleve.prenom}",
            r.eleve.sexe,
        ]
        for m in matieres:
            rm = r.resultats.get(m.mc.id)
            val = ""
            if rm and not rm.exclue and rm.resultat.ms is not None:
                val = _fmt(rm.resultat.ms)
            ligne.append(val)
        ligne.append(_fmt(r.moyenne_generale))
        ligne.append(", ".join(r.distinctions) or "")
        data.append(ligne)

    col_widths = [30, 130, 30] + [45] * len(matieres) + [40, 90]
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2980B9")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
    ]))
    elements.append(t)
    doc.build(elements)
