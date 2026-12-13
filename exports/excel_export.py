"""Export Excel du tableau de classe."""
from __future__ import annotations

import sqlite3

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from repositories.classe_repository import ClasseRepository
from services.calcul_service import arrondir_2
from services.resultats_service import ResultatsService


def generer_tableau_classe_excel(
    conn: sqlite3.Connection, classe_id: int, semestre: int, chemin_dest: str
):
    classe = ClasseRepository(conn).obtenir(classe_id)
    if not classe:
        raise ValueError("Classe introuvable.")

    service = ResultatsService(conn)
    resultats = service.calculer_classe(classe_id, semestre)
    
    # Matières
    matieres = list(resultats[0].resultats.values()) if resultats else []
    matieres.sort(key=lambda x: (x.matiere.groupe, x.matiere.nom))

    wb = Workbook()
    ws = wb.active
    ws.title = f"Tableau {classe.nom}"

    # En-têtes
    entetes = ["Rang", "Nom & Prénom", "Sexe"]
    for m in matieres:
        entetes.append(m.matiere.nom)
    entetes.extend(["Moyenne", "Appréciation"])

    for col, texte in enumerate(entetes, start=1):
        cell = ws.cell(row=1, column=col, value=texte)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="2980B9", end_color="2980B9", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col)].width = max(15, len(texte) + 4)

    # Données
    for row, r in enumerate(resultats, start=2):
        ws.cell(row=row, column=1, value=r.rang)
        ws.cell(row=row, column=2, value=f"{r.eleve.nom} {r.eleve.prenom}")
        ws.cell(row=row, column=3, value=r.eleve.sexe)

        col = 4
        for mc in matieres:
            rm = r.resultats.get(mc.mc.id)
            val = ""
            if rm and not rm.exclue and rm.resultat.ms is not None:
                val = float(arrondir_2(rm.resultat.ms))
            ws.cell(row=row, column=col, value=val)
            ws.cell(row=row, column=col).alignment = Alignment(horizontal="center")
            col += 1

        moy = float(arrondir_2(r.moyenne_generale)) if r.moyenne_generale is not None else ""
        ws.cell(row=row, column=col, value=moy)
        ws.cell(row=row, column=col).alignment = Alignment(horizontal="center")
        ws.cell(row=row, column=col+1, value=", ".join(r.distinctions) or "")

    # Bordures
    thin = Side(border_style="thin", color="000000")
    border = Border(top=thin, left=thin, right=thin, bottom=thin)
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=len(entetes)):
        for cell in row:
            cell.border = border

    wb.save(chemin_dest)
