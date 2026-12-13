"""Export PDF des bulletins individuels."""
from __future__ import annotations
import sqlite3
from decimal import Decimal
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, Image

from config import LOGO_PATH
from repositories.classe_repository import ClasseRepository
from repositories.parametre_repository import ParametreRepository
from services.calcul_service import arrondir_2, classer, moyenne_annuelle
from services.resultats_service import ResultatsService

def _fmt(v) -> str:
    return "" if v is None else f"{arrondir_2(v):.2f}"

def _build_entete(styles, params, annee_libelle, classe_nom, effectif, eleve, ordre):
    normal = styles["Normal"]
    style_centre = ParagraphStyle(name='Center', parent=normal, alignment=1)
    style_droite = ParagraphStyle(name='Right', parent=normal, alignment=2)
    
    # Colonne gauche (Ministère uniquement, petite police)
    txt_gauche = f"<font size=7>{params.get('ministere')}</font>"
    
    # Colonne centrale (Logo + Nom de l'établissement)
    logo_flowable = ""
    if LOGO_PATH.exists():
        try:
            img = Image(str(LOGO_PATH)); img.drawHeight = 45; img.drawWidth = 45
            logo_flowable = img
        except: pass
        
    txt_centre = f"<b>{params.get('nom', '')}</b>"
    contenu_centre = [logo_flowable, Spacer(1, 2), Paragraph(txt_centre, style_centre)]
    
    # Colonne droite (Pays, devise, année, petite police)
    txt_droite = (
        f"<font size=7><b>{params.get('pays')}</b><br/>"
        f"<i>{params.get('devise')}</i><br/>"
        f"Année : {annee_libelle}</font>"
    )

    t = Table([[Paragraph(txt_gauche, normal), contenu_centre, Paragraph(txt_droite, style_droite)]], 
              colWidths=[180, 190, 180])
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), 
        ('ALIGN', (1, 0), (1, 0), 'CENTER'), 
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), 
        ('RIGHTPADDING', (0, 0), (-1, -1), 0), 
        ('TOPPADDING', (0, 0), (-1, -1), 0), 
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    redoublant = "Oui" if eleve.redoublant else "Non"
    ident_data = [
        [Paragraph(f"Nom et prénoms : <b>{eleve.nom} {eleve.prenom}</b>", normal), Paragraph(f"N° : <b>{ordre}</b>", normal)],
        [Paragraph(f"Né(e) le : {eleve.date_naissance or ''} à {eleve.lieu_naissance or ''}", normal), ""],
        [Paragraph(f"Classe : <b>{classe_nom}</b>", normal), Paragraph(f"Effectif : {effectif}", normal)],
        [Paragraph("Adresse des parents : ..............................................", normal), Paragraph(f"Redoublant(e) : {redoublant}", normal)],
    ]
    t_ident = Table(ident_data, colWidths=[380, 170])
    t_ident.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 1), ('TOPPADDING', (0, 0), (-1, -1), 1), ('LEFTPADDING', (0, 0), (-1, -1), 0),
    ]))
    
    # Ligne d'adresse et téléphone sous l'en-tête
    contact_txt = f"<font size=7>{params.get('adresse', '')} - Tél : {params.get('telephone', '')}</font>"
    t_contact = Table([[Paragraph(contact_txt, style_centre)]], colWidths=[550])
    
    return [t, Spacer(1, 4), t_contact, Spacer(1, 6), t_ident, Spacer(1, 6)]

def _build_titre(styles, semestre):
    titre = f"BULLETIN DU SEMESTRE {semestre}" if semestre in (1, 2) else "BULLETIN ANNUEL"
    t = Table([[titre]], colWidths=[550])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#2980B9")), ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return [t, Spacer(1, 6)]

def _build_bloc_matiere(styles, titre_bloc, elements_rm):
    # ... (identique aux versions précédentes) ...
    normal = styles["Normal"]
    data = [["Matières", "MI", "D1", "D2", "Moy/20", "Coef", "Note coef.", "Rang", "Appréc.", "Visa"]]
    total_coef = Decimal("0"); total_notes = Decimal("0")
    for rm in elements_rm:
        if rm.exclue or rm.resultat.ms is None:
            data.append([Paragraph(f"{rm.matiere.nom}<br/><font size=5>{rm.mc.enseignant or ''}</font>", normal), "", "", "", "", str(rm.mc.coefficient), "", "", "", ""])
            continue
        mi_val = _fmt(rm.resultat.mi); d1 = rm.notes.get("D1"); d2 = rm.notes.get("D2")
        d1_val = _fmt(d1) if d1 is not None else ""; d2_val = _fmt(d2) if d2 is not None else ""
        if rm.mc.note_unique: mi_val = d1_val = d2_val = ""
        moy = _fmt(rm.resultat.ms); note_coef = _fmt(rm.resultat.note_coef)
        total_coef += Decimal(rm.mc.coefficient); total_notes += rm.resultat.note_coef
        data.append([Paragraph(f"{rm.matiere.nom}<br/><font size=5>{rm.mc.enseignant or ''}</font>", normal), mi_val, d1_val, d2_val, moy, str(rm.mc.coefficient), note_coef, str(rm.rang or ""), rm.resultat.appreciation, ""])
    moy_bloc = total_notes / total_coef if total_coef > 0 else None
    data.append([Paragraph("<b>TOTAL</b>", normal), "", "", "", Paragraph(f"<b>{_fmt(moy_bloc)}</b>", normal), str(total_coef), _fmt(total_notes), "", "", ""])
    t = Table(data, colWidths=[170, 35, 35, 35, 45, 30, 45, 35, 65, 25], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('SPAN', (0, -1), (3, -1)), ('ALIGN', (0, -1), (0, -1), 'RIGHT'), ('BACKGROUND', (0, -1), (-1, -1), colors.whitesmoke),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'), ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
    ]))
    titre = Table([[titre_bloc]], colWidths=[550])
    titre.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#D5D8DC")), ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    return [titre, t, Spacer(1, 4)]

def generer_bulletins_pdf(conn: sqlite3.Connection, classe_id: int, semestre: int, chemin_dest: str):
    # ... (identique aux versions précédentes) ...
    classe = ClasseRepository(conn).obtenir(classe_id)
    if not classe: raise ValueError("Classe introuvable.")
    param_repo = ParametreRepository(conn)
    params = {
        "ministere": param_repo.obtenir("etablissement.ministere", "MINISTÈRE..."),
        "pays": param_repo.obtenir("etablissement.pays", "RÉPUBLIQUE DU BÉNIN"),
        "devise": param_repo.obtenir("etablissement.devise", "Fraternité – Justice – Travail"),
        "nom": param_repo.obtenir("etablissement.nom", ""),
        "adresse": param_repo.obtenir("etablissement.adresse", ""),
        "directeur": param_repo.obtenir("etablissement.directeur", ""),
        "telephone": param_repo.obtenir("etablissement.telephone", ""),
        "titre_signataire": param_repo.obtenir("etablissement.titre_signataire", "Le Proviseur"),
    }
    annee_row = conn.execute("SELECT libelle FROM annee_scolaire WHERE active = 1").fetchone()
    annee_libelle = annee_row["libelle"] if annee_row else ""

    service = ResultatsService(conn)
    res_s1 = service.calculer_classe(classe_id, 1)
    res_s2 = service.calculer_classe(classe_id, 2)
    annuelles = []
    for r1 in res_s1:
        r2 = next((r for r in res_s2 if r.eleve.id == r1.eleve.id), None)
        ma = moyenne_annuelle(r1.moyenne_generale, r2.moyenne_generale) if r2 else None
        annuelles.append((r1.eleve.id, ma))
    rangs_annuels = classer(annuelles)
    dict_annuels = {eid: (moy, rangs_annuels.get(eid)) for eid, moy in annuelles}

    resultats_courants = res_s1 if semestre == 1 else res_s2
    stats_classe = service.stats_classe(classe_id, semestre)
    moy_classe = stats_classe.moyenne_generale
    moy_1er = None; moy_dernier = None
    if resultats_courants:
        avec_moy = [r for r in resultats_courants if r.moyenne_generale is not None]
        if avec_moy:
            avec_moy.sort(key=lambda r: arrondir_2(r.moyenne_generale), reverse=True)
            moy_1er = avec_moy[0].moyenne_generale; moy_dernier = avec_moy[-1].moyenne_generale

    doc = SimpleDocTemplate(chemin_dest, pagesize=A4, rightMargin=15, leftMargin=15, topMargin=15, bottomMargin=15)
    styles = getSampleStyleSheet(); normal = styles["Normal"]
    elements = []
    eleves = service.eleve_repo.lister_par_classe(classe_id)

    for i, eleve in enumerate(eleves):
        resultat = next((r for r in resultats_courants if r.eleve.id == eleve.id), None)
        if not resultat: continue

        elements += _build_entete(styles, params, annee_libelle, classe.nom, len(eleves), eleve, i+1)
        elements += _build_titre(styles, semestre)

        blocs = {"A": [], "B": [], "C": []}
        for rm in resultat.resultats.values(): blocs[rm.matiere.groupe].append(rm)
        for g, nom_bloc in [("A", "A - MATIÈRES LITTÉRAIRES"), ("B", "B - MATIÈRES SCIENTIFIQUES"), ("C", "C - CONDUITE")]:
            if blocs[g]:
                blocs[g].sort(key=lambda x: x.matiere.nom)
                elements += _build_bloc_matiere(styles, nom_bloc, blocs[g])

        disc = conn.execute("SELECT * FROM discipline WHERE eleve_id = ? AND semestre = ?", (eleve.id, semestre)).fetchone()
        abs_j = disc["absences_justifiees"] if disc else ""; abs_nj = disc["absences_non_justifiees"] if disc else ""
        consignes = disc["consignes"] if disc else ""; avert = "X" if (disc and disc["avertissement_conduite"]) else " "
        blame = "X" if (disc and disc["blame_conduite"]) else " "; exclusion = disc["exclusion_jours"] if disc else ""

        def _cb(c): return f"[{c}]"
        dist = resultat.distinctions
        cb_fel = _cb("X" if "Félicitations" in dist else " "); cb_enc = _cb("X" if "Encouragements" in dist else " ")
        cb_tab = _cb("X" if "Tableau d'honneur" in dist else " "); cb_av = _cb("X" if "Avertissement travail" in dist else " ")
        cb_bl = _cb("X" if "Blâme travail" in dist else " ")

        r1 = next((r for r in res_s1 if r.eleve.id == eleve.id), None)
        r2 = next((r for r in res_s2 if r.eleve.id == eleve.id), None)
        s1 = _fmt(r1.moyenne_generale) if r1 else ""; s1_rang = str(r1.rang) if r1 and r1.rang else ""
        s2 = _fmt(r2.moyenne_generale) if r2 else ""; s2_rang = str(r2.rang) if r2 and r2.rang else ""
        
        ma, ma_rang_val = dict_annuels.get(eleve.id, (None, None))
        ma_str = _fmt(ma); ma_rang = str(ma_rang_val or "")

        decision = ""
        if semestre == 2 and ma is not None:
            decision = "PASSE" if arrondir_2(ma) >= Decimal("10") else "REDOUBLE"

        efforts = [rm.matiere.nom for rm in resultat.resultats.values() if rm.resultat.ms is not None and arrondir_2(rm.resultat.ms) < 10]
        efforts_txt = ", ".join(efforts) if efforts else "Aucun"

        pied_data = [
            [Paragraph("<b>Surveillance - Discipline</b>", normal), Paragraph("<b>Travail</b>", normal)],
            [Paragraph(f"Absences justifiées (J) : {abs_j}   Non justifiées (NJ) : {abs_nj}", normal), Paragraph(f"Total A+B+C : {_fmt(resultat.total_notes)}", normal)],
            [Paragraph(f"Consignes : {consignes}", normal), Paragraph(f"Total coef : {resultat.total_coef}", normal)],
            [Paragraph(f"Avert. conduite : {_cb(avert)}   Blâme conduite : {_cb(blame)}", normal), Paragraph(f"Moyenne semestre : <b>{_fmt(resultat.moyenne_generale)}</b>", normal)],
            [Paragraph(f"Exclusion (jours) : {exclusion}", normal), Paragraph(f"Rang : {resultat.rang} / {len(eleves)}", normal)],
            ["", Paragraph(f"Moyenne de la classe : {_fmt(moy_classe)}", normal)],
            ["", Paragraph(f"Moy 1er : {_fmt(moy_1er)}   Moy dernier : {_fmt(moy_dernier)}", normal)],
            [Paragraph("<b>Distinctions</b>", normal), ""],
            [Paragraph(f"{cb_fel} Félicitations    {cb_enc} Encouragements", normal), ""],
            [Paragraph(f"{cb_tab} Tableau d'honneur", normal), ""],
            [Paragraph(f"{cb_av} Avertissement travail   {cb_bl} Blâme travail", normal), ""],
        ]
        t_pied = Table(pied_data, colWidths=[275, 275])
        t_pied.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('FONTSIZE', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 1), ('TOPPADDING', (0, 0), (-1, -1), 1),
        ]))
        elements.append(t_pied); elements.append(Spacer(1, 4))

        moy_data = [
            ["", "Semestre 1", "Semestre 2", "Annuelle"],
            ["Moyenne", s1, s2, ma_str],
            ["Rang", s1_rang, s2_rang, ma_rang],
        ]
        if semestre == 2:
            moy_data.append(["Décision", "", decision, decision])
            t_moy = Table(moy_data, colWidths=[120, 140, 140, 140])
            t_moy.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'), ('GRID', (0, 0), (-1, -1), 0.5, colors.black), ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
                ('SPAN', (2, 3), (3, 3)), ('FONTNAME', (0, 3), (-1, 3), 'Helvetica-Bold'),
                ('TEXTCOLOR', (2, 3), (-1, 3), colors.red if decision == "REDOUBLE" else colors.green),
            ]))
        else:
            t_moy = Table(moy_data, colWidths=[120, 140, 140, 140])
            t_moy.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'), ('GRID', (0, 0), (-1, -1), 0.5, colors.black), ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
            ]))
        elements.append(t_moy); elements.append(Spacer(1, 4))

        obs_txt = (
            f"<b>Observations :</b> {_cb(' ')} Satisfaisant   {_cb(' ')} Doit persévérer   "
            f"{_cb(' ')} Trop d'absences   {_cb(' ')} Travail insuffisant   {_cb(' ')} Attention à la conduite<br/><br/>"
            f"<b>Un effort s'impose en :</b> {efforts_txt}"
        )
        elements.append(Paragraph(obs_txt, normal)); elements.append(Spacer(1, 6))

        sig_data = [
            [Paragraph(f"Absences annuelles non justifiées (en heures) : {eleve.absences_annuelles_non_justifiees or '......'}", normal), ""],
            [Paragraph("Lieu et date : ................................, le ..../..../20....", normal), Paragraph(f"<b>{params.get('titre_signataire')}</b>", normal)],
            ["", Paragraph(f"{params.get('directeur', '')}", normal)],
            ["", Paragraph("(Signature et cachet)", normal)],
        ]
        t_sig = Table(sig_data, colWidths=[300, 250])
        t_sig.setStyle(TableStyle([
            ('ALIGN', (1, 1), (1, 3), 'CENTER'), ('FONTSIZE', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        elements.append(t_sig)

        if i < len(eleves) - 1: elements.append(PageBreak())

    doc.build(elements)
