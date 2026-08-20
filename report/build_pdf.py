#!/usr/bin/env python3
"""
Génère report/rapport_final.pdf à partir des captures d'écran Kibana.

Usage:
    python report/build_pdf.py
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

HERE = Path(__file__).resolve().parent
SHOTS = HERE / "screenshots"
OUT = HERE / "rapport_final.pdf"

GITHUB = "https://github.com/npeugenia/osint-ner-tass"
AUTHOR = "Nael Palluau"

ACCENT = colors.HexColor("#7A1220")
INK = colors.HexColor("#14161A")
MUTED = colors.HexColor("#5B6470")
LINE = colors.HexColor("#D8DDE5")
SOFT = colors.HexColor("#F5F6F8")
CALL_BG = colors.HexColor("#FDF6F2")
GREEN = colors.HexColor("#1A7A3C")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

# --------------------------------------------------------------------------- styles
ss = getSampleStyleSheet()

S = {
    "body": ParagraphStyle(
        "body", parent=ss["Normal"], fontName="Helvetica", fontSize=9.4,
        leading=13.6, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=6),
    "h1": ParagraphStyle(
        "h1", fontName="Helvetica-Bold", fontSize=13.5, leading=17,
        textColor=ACCENT, spaceBefore=16, spaceAfter=8),
    "h2": ParagraphStyle(
        "h2", fontName="Helvetica-Bold", fontSize=10.4, leading=14,
        textColor=INK, spaceBefore=11, spaceAfter=5),
    "cap": ParagraphStyle(
        "cap", fontName="Helvetica-Oblique", fontSize=7.8, leading=10.5,
        textColor=MUTED, spaceBefore=4, spaceAfter=12),
    "cell": ParagraphStyle(
        "cell", fontName="Helvetica", fontSize=8.3, leading=11, textColor=INK),
    "cellb": ParagraphStyle(
        "cellb", fontName="Helvetica-Bold", fontSize=8.3, leading=11, textColor=INK),
    "th": ParagraphStyle(
        "th", fontName="Helvetica-Bold", fontSize=8.3, leading=11, textColor=INK),
    "call": ParagraphStyle(
        "call", fontName="Helvetica", fontSize=9.1, leading=13.2,
        alignment=TA_JUSTIFY, textColor=INK),
    "note": ParagraphStyle(
        "note", fontName="Helvetica", fontSize=8.6, leading=12.4,
        alignment=TA_JUSTIFY, textColor=MUTED),
    "mono": ParagraphStyle(
        "mono", fontName="Courier", fontSize=7.6, leading=10.4, textColor=INK),
    "bullet": ParagraphStyle(
        "bullet", parent=ss["Normal"], fontName="Helvetica", fontSize=9.4,
        leading=13.4, alignment=TA_JUSTIFY, textColor=INK,
        leftIndent=11, bulletIndent=2, spaceAfter=4),
}


def P(t, s="body"):
    return Paragraph(t, S[s])


def H1(t):
    return Paragraph(t, S["h1"])


def H2(t):
    return Paragraph(t, S["h2"])


def BUL(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def NUM(items):
    return [Paragraph(f"<b>{i}.</b>&nbsp;&nbsp;{t}", S["bullet"])
            for i, t in enumerate(items, 1)]


def table(rows, widths, align_right=(), header=True, fs=8.3):
    data = []
    for r_i, row in enumerate(rows):
        line = []
        for c_i, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                line.append(cell)
            else:
                st = "th" if (header and r_i == 0) else "cell"
                if not header and c_i == 0 and r_i == 0:
                    st = "cell"
                line.append(Paragraph(str(cell), S[st]))
        data.append(line)

    t = Table(data, colWidths=widths, hAlign="LEFT", repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), SOFT),
            ("LINEBELOW", (0, 0), (-1, 0), 1.1, LINE),
        ]
    for c in align_right:
        style.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
    t.setStyle(TableStyle(style))
    return t


def callout(html, bg=CALL_BG, bar=ACCENT, style="call"):
    inner = Table([[Paragraph(html, S[style])]], colWidths=[CONTENT_W - 10 * mm])
    inner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 2.6, bar),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return inner


def note(html):
    return callout(html, bg=SOFT, bar=LINE, style="note")


def code(lines):
    body = "<br/>".join(l.replace(" ", "&nbsp;").replace("<", "&lt;")
                        for l in lines)
    t = Table([[Paragraph(body, S["mono"])]], colWidths=[CONTENT_W - 4 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("LINEBEFORE", (0, 0), (0, -1), 2.2, ACCENT),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
    ]))
    return t


def figure(name, caption, max_w_ratio=1.0, max_h=118 * mm):
    path = SHOTS / name
    if not path.exists():
        return [note(f"<b>Figure manquante :</b> screenshots/{name}"), Spacer(1, 6)]
    iw, ih = ImageReader(str(path)).getSize()
    w = CONTENT_W * max_w_ratio
    h = w * ih / iw
    if h > max_h:
        h = max_h
        w = h * iw / ih
    img = Image(str(path), width=w, height=h)
    img.hAlign = "CENTER"
    return [KeepTogether([img, Spacer(1, 2), Paragraph(caption, S["cap"])])]


# --------------------------------------------------------------------------- page furniture
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.4)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 11 * mm,
                      "AI Deployment — MSc 2025-2026 — Renseignement OSINT par NER supervisé")
    canvas.drawRightString(PAGE_W - MARGIN, 11 * mm, str(canvas.getPageNumber() - 1))
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.4)
    canvas.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
    canvas.restoreState()


def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(ACCENT)
    canvas.rect(0, PAGE_H - 12 * mm, PAGE_W, 12 * mm, stroke=0, fill=1)
    canvas.rect(0, 0, PAGE_W, 5 * mm, stroke=0, fill=1)
    canvas.restoreState()


def build():
    doc = BaseDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=20 * mm,
        title="Renseignement OSINT par NER supervisé — corpus TASS",
        author=AUTHOR, subject="AI Deployment — MSc 2025-2026",
    )
    frame = Frame(MARGIN, 20 * mm, CONTENT_W, PAGE_H - MARGIN - 20 * mm, id="main")
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[frame], onPage=on_cover),
        PageTemplate(id="body", frames=[frame], onPage=on_page),
    ])

    F = []

    # ---------------------------------------------------------------- COVER
    F += [
        Spacer(1, 42 * mm),
        Paragraph("Renseignement OSINT<br/>par NER supervisé",
                  ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=27,
                                 leading=33, alignment=TA_CENTER, textColor=INK)),
        Spacer(1, 7 * mm),
        Paragraph("Extraction d’entités militaires sur un corpus TASS<br/>"
                  "et restitution analytique sous Elasticsearch",
                  ParagraphStyle("s", fontName="Helvetica", fontSize=12.5, leading=18,
                                 alignment=TA_CENTER, textColor=MUTED)),
        Spacer(1, 9 * mm),
    ]
    rule = Table([[""]], colWidths=[26 * mm], rowHeights=[2.4])
    rule.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ACCENT)]))
    rule.hAlign = "CENTER"
    F += [rule, Spacer(1, 20 * mm)]

    kpi_style_v = ParagraphStyle("kv", fontName="Helvetica-Bold", fontSize=21,
                                 leading=25, alignment=TA_CENTER, textColor=ACCENT)
    kpi_style_l = ParagraphStyle("kl", fontName="Helvetica", fontSize=7.4,
                                 leading=10, alignment=TA_CENTER, textColor=MUTED)
    kpis = [("10 249", "ARTICLES TRAITÉS"), ("0,852", "F1 GLOBAL"),
            ("681", "ENTITÉS ANNOTÉES"), ("0", "OFFSET INVALIDE")]
    kt = Table([[Paragraph(v, kpi_style_v) for v, _ in kpis],
                [Paragraph(l, kpi_style_l) for _, l in kpis]],
               colWidths=[CONTENT_W / 4] * 4)
    kt.setStyle(TableStyle([("TOPPADDING", (0, 1), (-1, 1), 1),
                            ("BOTTOMPADDING", (0, 0), (-1, 0), 1)]))
    F += [kt, Spacer(1, 40 * mm)]

    meta = ParagraphStyle("m", fontName="Helvetica", fontSize=9.6, leading=17,
                          alignment=TA_CENTER, textColor=MUTED)
    F += [
        Paragraph("<b><font color='#14161A'>AI Deployment — Déploiement de "
                  "solutions d’IA</font></b><br/>MSc 2025-2026", meta),
        Spacer(1, 7 * mm),
        Paragraph(f"<b><font color='#14161A'>{AUTHOR}</font></b>", meta),
        Spacer(1, 7 * mm),
        Paragraph(f"Dépôt&nbsp;: <font face='Courier' size='8.4'>{GITHUB}</font>", meta),
        NextPageTemplate("body"),
        PageBreak(),
    ]

    # ------------------------------------------------------------ 1. CADRE
    F += [H1("1.&nbsp;&nbsp;Objet et cadre méthodologique")]
    F += [P("Ce travail construit une chaîne de traitement complète allant d’un corpus "
            "d’articles bruts à des tableaux de bord analytiques, dans le but d’identifier "
            "des tendances exploitables en renseignement : quels systèmes d’armes sont "
            "cités, quelles unités apparaissent, et comment ces mentions évoluent dans le temps.")]
    F += [callout(
        "<b>Avertissement sur la source.</b> TASS est une agence de presse d’État russe. "
        "Le corpus porte un biais éditorial structurel. La chaîne construite ici n’extrait "
        "pas des faits : elle extrait <i>ce qu’une source affirme</i>. Toute conclusion tirée "
        "des tableaux de bord décrit le <b>discours de TASS</b> sur le conflit, en aucun cas la "
        "réalité du terrain. La fiabilité et l’intention de la source sont traitées comme "
        "des composantes de l’analyse et non comme une réserve de forme : elles sont "
        "matérialisées dans la donnée par les champs <font face='Courier' size='8'>source</font> "
        "et <font face='Courier' size='8'>source_bias</font> de l’index Elasticsearch."), Spacer(1, 9)]

    F += [H2("Périmètre retenu")]
    F += [table([
        ["Paramètre", "Valeur", "Justification"],
        ["Corpus source", "21 742 articles", "Export JSON complet de tass.com"],
        ["Rubrique", "<font face='Courier' size='8'>/defense/</font>",
         "Homogénéité thématique ; 94 % du corpus"],
        ["Période", "2022 – 2025", "Recentrage sur le conflit en Ukraine"],
        ["Longueur minimale", "200 caractères", "Écarte les dépêches flash sans contenu"],
        [Paragraph("<b>Corpus retenu</b>", S["cellb"]),
         Paragraph("<b>10 249 articles</b>", S["cellb"]),
         Paragraph("2022-01-01 → 2025-10-26", S["cell"])],
    ], [38 * mm, 34 * mm, CONTENT_W - 72 * mm], align_right=(1,)), Spacer(1, 8)]
    F += [P("Répartition annuelle : 2 560 articles en 2022, 4 037 en 2023, 2 414 en "
            "2024, 1 238 en 2025. Longueur médiane du texte : 1 086 caractères.")]

    # ---------------------------------------------------------- 2. PIPELINE
    F += [H1("2.&nbsp;&nbsp;Architecture du pipeline")]
    F += [table([
        ["Étape", "Traitement", "Sortie"],
        ["1", "Parsing JSON, filtrage, normalisation des dates, nettoyage minimal, déduplication",
         "<font face='Courier' size='7.6'>corpus.jsonl</font><br/>10 249 articles"],
        ["2", "Échantillonnage stratifié, pré-annotation LLM, résolution déterministe des "
              "offsets, validation humaine",
         "<font face='Courier' size='7.6'>annotations.json</font><br/>681 entités"],
        ["3", "Split train/dev au niveau article, conversion DocBin, fine-tuning depuis "
              "<font face='Courier' size='7.6'>en_core_web_sm</font>",
         "<font face='Courier' size='7.6'>model-best</font><br/>F1 0,852"],
        ["4", "Inférence sur le corpus non vu, normalisation par table d’alias",
         "<font face='Courier' size='7.6'>articles_enriched</font><br/>10 100 articles"],
        ["5", "Mapping explicite, ingestion bulk idempotente, tableaux de bord",
         "Index Elasticsearch<br/>+ Kibana"],
    ], [12 * mm, CONTENT_W - 52 * mm, 40 * mm]), Spacer(1, 9)]

    F += [H2("Pourquoi un NER et non un LLM en production")]
    F += [table([
        ["Critère", "NER spaCy", "LLM"],
        ["Coût de traitement", "Nul — exécution locale sur CPU", "Facturation par appel API"],
        ["Débit", "10 100 articles en ~3 minutes", "Plusieurs heures, limites de débit"],
        ["Déterminisme", "Entrée identique → sortie identique", "Variabilité entre exécutions"],
        ["Souveraineté", "Aucune donnée transmise à un tiers", "Envoi vers infrastructure externe"],
        ["Sortie", "Offsets exacts, labels typés", "Texte à parser, format à contraindre"],
    ], [34 * mm, (CONTENT_W - 34 * mm) / 2, (CONTENT_W - 34 * mm) / 2]), Spacer(1, 8)]
    F += [P("Le déterminisme est le critère décisif en contexte de renseignement. Une analyse "
            "doit être reproductible et auditable : un tiers doit pouvoir rejouer la chaîne et "
            "obtenir les mêmes agrégats. Un modèle génératif non déterministe rend cette "
            "vérification impossible.")]
    F += [P("Le LLM n’est pas écarté pour autant — il est déplacé en amont, là où sa "
            "capacité de compréhension contextuelle est décisive et où son coût reste marginal : "
            "<b>le LLM produit le jeu d’entraînement, le NER assure la production.</b>")]

    F += [PageBreak()]

    # ----------------------------------------------------------- 3. SCHEMA
    F += [H1("3.&nbsp;&nbsp;Schéma d’annotation")]
    F += [table([
        ["Label", "Définition retenue", "Exemples du corpus"],
        ["<font face='Courier' size='8'>WEAPON</font>",
         "Désignation <i>nommée</i> d’un système d’armes, plateforme ou munition",
         "Kalibr, HIMARS, Su-34, Leopard 2, Kh-31PD"],
        ["<font face='Courier' size='8'>MIL_UNIT</font>",
         "Formation de combat identifiée",
         "72nd Mechanized Brigade, Battlegroup Center, 2nd Army Corps"],
        ["<font face='Courier' size='8'>MIL_ORG</font>",
         "Structure institutionnelle militaire ou de défense",
         "Defense Ministry, NATO, Black Sea Fleet, Rostec"],
    ], [24 * mm, 62 * mm, CONTENT_W - 86 * mm]), Spacer(1, 9)]

    F += [H2("Règles de frontière — une asymétrie délibérée")]
    F += [P("Pour <font face='Courier' size='8'>WEAPON</font>, seule la désignation nommée est "
            "annotée : <i>« Russian Kalibr cruise missiles »</i> produit le span "
            "<font face='Courier' size='8'>Kalibr</font>, sans l’adjectif de nationalité ni le nom "
            "de type. Un tableau de bord de renseignement doit répondre à « quels systèmes sont "
            "cités », non « combien de fois le mot missile apparaît ».")]
    F += [P("Pour <font face='Courier' size='8'>MIL_UNIT</font>, le nom de type est au contraire "
            "<b>inclus</b> : <font face='Courier' size='8'>72nd Mechanized Brigade</font> en entier, "
            "numéro ordinal compris. Le terme <i>Brigade</i> porte le niveau de la formation — "
            "distinguer une brigade d’un bataillon est en soi une information de renseignement.")]

    F += [H2("Cas limites tranchés avant annotation")]
    F += [table([
        ["Cas ambigu", "Décision", "Critère"],
        ["National Guard, Rosgvardia", "MIL_ORG", "Structure institutionnelle nationale"],
        ["Wagner", "MIL_ORG", "Société militaire privée = organisation"],
        ["Azov", "MIL_UNIT", "Formation de combat niveau régiment"],
        ["Battlegroup Center", "MIL_UNIT", "Groupement opérationnel engagé"],
        ["Black Sea Fleet", "MIL_ORG", "Niveau service, au-dessus de la formation"],
        ["Rostec, Almaz-Antey", "MIL_ORG", "Extension documentée (ci-dessous)"],
    ], [50 * mm, 24 * mm, CONTENT_W - 74 * mm]), Spacer(1, 8)]
    F += [note("<b>Extension assumée du schéma.</b> Le cours définit MIL_ORG comme "
               "« organisations de haut niveau ». L’industrie de défense y a été intégrée : "
               "ces acteurs sont structurellement militaires, massivement présents dans le corpus "
               "(Rostec : 636 occurrences) et porteurs d’une forte valeur de renseignement sur les "
               "capacités de production. Ce choix élargit le schéma initial et est revendiqué "
               "comme tel."), Spacer(1, 6)]

    F += [PageBreak()]

    # ------------------------------------------------- 4. METHODE OFFSETS
    F += [H1("4.&nbsp;&nbsp;Méthode d’annotation — résolution déterministe des offsets")]
    F += [P("C’est le point technique central de ce travail, et celui qui conditionne tout le reste.")]

    F += [H2("Le problème")]
    F += [P("L’approche naturelle consiste à demander au LLM de produire directement le format "
            "spaCy, offsets compris :")]
    F += [code(['("The brigade fired Kalibr missiles.",',
                ' {"entities": [(4, 11, "MIL_UNIT"), (18, 24, "WEAPON")]})']), Spacer(1, 8)]
    F += [P("Un LLM ne compte pas les caractères. Il génère du texte token par token et ne "
            "dispose d’aucun mécanisme fiable pour produire un index de position exact. En "
            "pratique, les décalages de 1 à 3 caractères affectent 10 à 20 % des entités.")]
    F += [callout("<b>Le danger réel est le silence.</b> spaCy accepte des offsets erronés sans "
                  "lever d’exception : il découpe le texte aux positions fournies et entraîne le "
                  "modèle sur <font face='Courier' size='8'>he bri</font> au lieu de "
                  "<font face='Courier' size='8'>brigade</font>. Aucune erreur n’apparaît. Le F1 est "
                  "mauvais, on ajuste les hyperparamètres, on réentraîne — et la cause reste "
                  "introuvable."), Spacer(1, 9)]

    F += [H2("La parade retenue")]
    F += [P("Le LLM ne produit <b>que la chaîne exacte</b> de chaque entité, jamais sa position :")]
    F += [code(['{"id": 1392633,',
                ' "WEAPON":   ["Grad", "2S1 Gvozdika", "T-72", "BMP-2", "BTR-80"],',
                ' "MIL_UNIT": ["201st military base"],',
                ' "MIL_ORG":  ["Central Military District"]}']), Spacer(1, 8)]
    F += [P("Les offsets sont ensuite calculés par un script déterministe en quatre passes :")]
    F += NUM([
        "<b>Recherche exacte</b> de toutes les occurrences, sensible à la casse.",
        "<b>Filtrage sur frontières de mots</b> — empêche <font face='Courier' size='8'>Tor</font> "
        "(système anti-aérien) de matcher dans <font face='Courier' size='8'>Territorial</font>.",
        "<b>Résolution des chevauchements</b> — le span le plus long l’emporte : "
        "<i>Ukrainian Armed Forces</i> prime sur <i>Armed Forces</i>.",
        "<b>Alignement sur les tokens spaCy</b> via <font face='Courier' size='8'>Doc.char_span</font> "
        "en mode <font face='Courier' size='8'>contract</font>.",
    ])
    F += [Spacer(1, 4)]
    F += [P("Toute mention non résolue est <b>rejetée et tracée</b> — jamais devinée, jamais "
            "approximée. Une syntaxe de désambiguïsation "
            "<font face='Courier' size='8'>surface@contexte</font> traite les chaînes ambiguës : "
            "<font face='Courier' size='8'>\"Army@the Army and the Navy\"</font> cible "
            "l’organisation sans capturer le grade dans <i>« Army General Sergey Shoigu »</i>.")]

    F += [H2("Résultat mesuré")]
    F += [table([
        ["Contrôle", "Résultat"],
        ["Articles annotés", "149"],
        ["Entités produites", "681"],
        ["Mentions introuvables dans le texte (rejetées)", "0"],
        ["Spans non alignables sur les tokens (rejetés)", "0"],
        ["Spans écartés pour chevauchement", "16"],
        [Paragraph("<b>Offsets invalides dans le fichier final</b>", S["cellb"]),
         Paragraph("<b>0</b>", S["cellb"])],
    ], [CONTENT_W - 30 * mm, 30 * mm], align_right=(1,)), Spacer(1, 8)]
    F += [P("Le taux d’offsets invalides est nul <i>par construction</i>, et non par chance : le "
            "script ne peut produire un offset qu’à partir d’une chaîne effectivement retrouvée "
            "dans le texte de référence.")]

    F += [H2("Validation humaine")]
    F += [P("Un outil de relecture affiche les articles avec les entités surlignées, permettant de "
            "vérifier que <font face='Courier' size='8'>text[start:end]</font> tombe bien sur "
            "l’entité. L’inventaire des formes de surface compte <b>113 formes distinctes pour "
            "207 entités WEAPON</b>. Aucune violation de la règle de frontière n’a été détectée — "
            "aucune occurrence de <i>Kalibr missiles</i> au milieu des <i>Kalibr</i>.")]

    F += [H2("Rééquilibrage d’un label rare")]
    F += [P("Le premier échantillon stratifié par année (119 articles) ne produisait que "
            "<b>33 entités MIL_UNIT</b> contre 298 MIL_ORG. Avec un split 80/20, le jeu de dev "
            "n’aurait contenu que 7 entités MIL_UNIT — un F1 dénué de signification statistique. "
            "Un second échantillon de 30 articles a donc été sélectionné sur la présence d’un "
            "motif de formation numérotée, portant MIL_UNIT à <b>109 entités</b>.")]
    F += [note("<b>Biais de sélection assumé.</b> Cet échantillonnage actif n’est pas neutre : "
               "le jeu de dev surreprésente les communiqués de type « bilan de frappes », genre "
               "éditorial où les brigades sont nommées. Le F1 MIL_UNIT est donc mesuré sur un "
               "sous-genre particulier. Ce biais est documenté plutôt que masqué — une métrique "
               "dont on connaît le biais vaut mieux qu’une métrique instable dont on ne sait rien.")]

    F += [PageBreak()]

    # ------------------------------------------------ 5. ENTRAINEMENT
    F += [H1("5.&nbsp;&nbsp;Entraînement et métriques")]

    F += [H2("Configuration — deux écueils non documentés par le cours")]
    F += [P("Le cours indique d’ajouter <font face='Courier' size='8'>source = \"en_core_web_sm\"</font> "
            "dans la section <font face='Courier' size='8'>[components.ner]</font>. Cette instruction "
            "seule échoue :")]
    F += [code(["✘ Config error for 'ner'",
                "ner -> source   unexpected argument: 'source'"]), Spacer(1, 8)]
    F += [P("<font face='Courier' size='8'>spacy init config</font> remplit la section avec "
            "<font face='Courier' size='8'>factory</font>, <font face='Courier' size='8'>model</font> "
            "et plusieurs sous-sections. spaCy refuse le mélange : une section décrit soit "
            "<i>comment construire</i> un composant, soit <i>où le prendre</i>. Il faut donc "
            "supprimer les blocs générés avant d’ajouter "
            "<font face='Courier' size='8'>source</font>.")]
    F += [P("Second point : <b>le composant <font face='Courier' size='8'>tok2vec</font> doit "
            "également être sourcé</b>. Le NER de "
            "<font face='Courier' size='8'>en_core_web_sm</font> consomme les représentations "
            "produites par le tok2vec de ce même modèle via un mécanisme de <i>listener</i>. "
            "Sourcer le NER seul le brancherait sur un tok2vec aux poids aléatoires — on "
            "récupérerait l’architecture sans le savoir qu’elle encode.")]

    F += [H2("Jeu de données")]
    F += [table([
        ["Label", "Total", "Train", "Dev"],
        ["<font face='Courier' size='8'>WEAPON</font>", "207", "156", "51"],
        ["<font face='Courier' size='8'>MIL_UNIT</font>", "109", "81", "28"],
        ["<font face='Courier' size='8'>MIL_ORG</font>", "365", "285", "80"],
        [Paragraph("<b>Total</b>", S["cellb"]), Paragraph("<b>681</b>", S["cellb"]),
         Paragraph("<b>522</b>", S["cellb"]), Paragraph("<b>159</b>", S["cellb"])],
    ], [CONTENT_W - 72 * mm, 24 * mm, 24 * mm, 24 * mm],
        align_right=(1, 2, 3)), Spacer(1, 8)]
    F += [P("Le split est réalisé <b>au niveau article</b>, jamais au niveau phrase. Un article "
            "TASS répète ses formulations entre chapô et corps de texte ; répartir ses phrases "
            "entre train et dev créerait une fuite de données. L’absence d’intersection entre les "
            "deux ensembles a été vérifiée programmatiquement.")]

    F += [H2("Résultats")]
    F += [table([
        ["Label", "Precision", "Recall", "F1", "Support dev"],
        ["<font face='Courier' size='8'>WEAPON</font>", "0,841", "0,725", "0,779", "51"],
        ["<font face='Courier' size='8'>MIL_UNIT</font>", "0,880", "0,786", "0,830", "28"],
        ["<font face='Courier' size='8'>MIL_ORG</font>", "0,854", "0,950", "0,899", "80"],
        [Paragraph("<b>Global</b>", S["cellb"]), Paragraph("<b>0,854</b>", S["cellb"]),
         Paragraph("<b>0,849</b>", S["cellb"]), Paragraph("<b>0,852</b>", S["cellb"]),
         Paragraph("<b>159</b>", S["cellb"])],
    ], [CONTENT_W - 108 * mm, 27 * mm, 27 * mm, 27 * mm, 27 * mm],
        align_right=(1, 2, 3, 4)), Spacer(1, 9)]

    F += [H2("Mesure de l’apport du transfer learning")]
    F += [P("Une baseline a été entraînée sur les mêmes données avec une configuration "
            "identique, mais <b>sans</b> sourcer "
            "<font face='Courier' size='8'>en_core_web_sm</font> — tok2vec initialisé "
            "aléatoirement. L’écart isole précisément l’apport du modèle pré-entraîné.")]
    gain = lambda s: Paragraph(f"<b><font color='#1A7A3C'>{s}</font></b>", S["cell"])
    F += [table([
        ["Métrique", "Baseline", "Transfer learning", "Écart"],
        ["WEAPON — rappel", "0,392", "0,725", gain("+33,3 pts")],
        ["WEAPON — F1", "0,556", "0,779", gain("+22,3 pts")],
        ["MIL_UNIT — F1", "0,800", "0,830", gain("+3,0 pts")],
        ["MIL_ORG — F1", "0,896", "0,899", gain("+0,3 pt")],
        [Paragraph("<b>Global — F1</b>", S["cellb"]), Paragraph("<b>0,793</b>", S["cellb"]),
         Paragraph("<b>0,852</b>", S["cellb"]), gain("+5,9 pts")],
    ], [CONTENT_W - 105 * mm, 28 * mm, 40 * mm, 37 * mm],
        align_right=(1, 2, 3)), Spacer(1, 9)]

    F += [callout(
        "<b>Le gain n’est pas uniforme, et sa répartition est le résultat le plus instructif.</b> "
        "MIL_ORG ne progresse que de 0,3 point, WEAPON de 22,3. Cette asymétrie s’explique par "
        "la diversité lexicale : MIL_ORG compte peu de formes très répétées — "
        "<i>Defense Ministry</i> apparaît 44 fois dans le jeu d’entraînement — et le modèle "
        "peut mémoriser. WEAPON compte <b>113 formes distinctes pour 207 entités</b>, dont la "
        "majorité n’apparaît qu’une fois : la mémorisation est impossible, il faut "
        "généraliser à partir de la morphologie et du contexte.<br/><br/>"
        "<i>Le bénéfice du transfer learning ne se lit pas dans le F1 global, mais dans la "
        "structure lexicale du corpus.</i>"), Spacer(1, 9)]

    F += [H2("Oubli catastrophique")]
    F += [P("Le modèle final expose 21 labels : les 18 catégories originales de "
            "<font face='Courier' size='8'>en_core_web_sm</font> plus les 3 du schéma. "
            "L’inventaire a survecu au réentraînement. La capacité de prédiction, non :")]
    F += [code(['nlp("Sergey Shoigu visited Moscow on Tuesday to inspect',
                '     Kalibr missiles of the 155th brigade.")',
                "→ [('Kalibr', 'WEAPON'), ('155th brigade', 'MIL_UNIT')]"]), Spacer(1, 8)]
    F += [P("<font face='Courier' size='8'>Sergey Shoigu</font> n’est plus reconnu comme PERSON, "
            "ni <font face='Courier' size='8'>Moscow</font> comme GPE. Les 149 articles "
            "d’entraînement n’annotaient que les 3 labels du schéma ; tout le reste y figurait "
            "implicitement comme « hors entité », et le modèle a appris à supprimer ces "
            "prédictions. <b>Sourcer un composant préserve la structure, pas les compétences non "
            "réentretenues.</b>")]

    F += [PageBreak()]

    # -------------------------------------------- 6. INFERENCE / ERREURS
    F += [H1("6.&nbsp;&nbsp;Inférence et analyse d’erreurs")]
    F += [P("Le modèle a traité les 10 100 articles non vus à l’entraînement — les 149 "
            "articles annotés sont exclus, mesurer des tendances sur des textes mémorisés "
            "fausserait l’analyse. Résultat : <b>36 000 entités</b> extraites (21 457 MIL_ORG, "
            "10 486 WEAPON, 3 982 MIL_UNIT), soit <b>6 557 formes de surface distinctes</b>, "
            "dont 60 % n’apparaissent qu’une seule fois.")]

    F += [H2("Taxonomie des erreurs observées")]
    F += [table([
        ["Famille", "Exemples relevés", "Mécanisme"],
        ["<b>1. Frontières</b>",
         "<font face='Courier' size='7.6'>19th motorized</font>, "
         "<font face='Courier' size='7.6'>16 BrahMos</font>",
         "Entité détectée, span mal découpé. Erreur la plus fréquente et la moins grave."],
        ["<b>2. Hors schéma</b>",
         "<font face='Courier' size='7.6'>Rear Admiral Oleg Zhuravlyov</font>, "
         "<font face='Courier' size='7.6'>Nagorno-Karabakh</font>, "
         "<font face='Courier' size='7.6'>Almaty Airport</font>",
         "Conséquence de l’oubli catastrophique : privé de PERSON ou GPE, le modèle force ces "
         "entités vers la classe restante la plus proche."],
        ["<b>3. Généralisation<br/>morphologique</b>",
         "<font face='Courier' size='7.6'>.308</font>, "
         "<font face='Courier' size='7.6'>12.7-millimeter</font>, "
         "<font face='Courier' size='7.6'>10:50 am GMT</font>",
         "Le motif « alphanumérique avec tiret en contexte militaire » (T-72, S-400) est "
         "appliqué à des calibres, distances, horaires. Forme captée sans la sémantique."],
        ["<b>4. Confusion<br/>inter-labels</b>",
         "<font face='Courier' size='7.6'>MLRS</font> en MIL_ORG, "
         "<font face='Courier' size='7.6'>Kalashnikov Group</font> en MIL_UNIT",
         "Frontière UNIT/ORG mal apprise sur les entités absentes du jeu d’entraînement."],
    ], [30 * mm, 47 * mm, CONTENT_W - 77 * mm]), Spacer(1, 9)]

    F += [callout(
        "<b>Contrepartie positive — la généralisation fonctionne.</b> Le modèle détecte "
        "<i>VSU-5</i>, <i>S-13</i>, <i>Mk-41</i>, <i>BrahMos</i>, <i>45th separate brigade</i>, "
        "<i>58th combined arms army</i> : aucune de ces désignations ne figure dans les 149 "
        "articles annotés. Le modèle n’a pas mémorisé une liste, il a appris des motifs. "
        "C’est le résultat qui valide le choix du transfer learning.")]

    F += [PageBreak()]

    # ------------------------------------------------ 7. ELASTICSEARCH
    F += [H1("7.&nbsp;&nbsp;Modélisation Elasticsearch")]
    F += [P("Le mapping est déclaré explicitement, avec "
            "<font face='Courier' size='8'>dynamic: \"strict\"</font> : tout champ non prévu "
            "provoque une erreur d’ingestion au lieu d’être ajouté silencieusement.")]
    F += [table([
        ["Champ", "Type", "Raison du choix"],
        ["<font face='Courier' size='7.6'>date</font>",
         "<font face='Courier' size='7.6'>date</font>",
         "Indispensable à l’agrégation <font face='Courier' size='7.6'>date_histogram</font>"],
        ["<font face='Courier' size='7.6'>entities.weapon</font><br/>"
         "<font face='Courier' size='7.6'>entities.mil_unit</font><br/>"
         "<font face='Courier' size='7.6'>entities.mil_org</font>",
         "<font face='Courier' size='7.6'>keyword</font>",
         "Valeur atomique, agrégeable par <font face='Courier' size='7.6'>terms</font>"],
        ["<font face='Courier' size='7.6'>text, title, lead</font>",
         "<font face='Courier' size='7.6'>text</font>",
         "Recherche plein texte avec racinisation anglaise"],
        ["<font face='Courier' size='7.6'>entities_nested</font>",
         "<font face='Courier' size='7.6'>nested</font>",
         "Conserve chaque mention avec ses offsets — traçabilité"],
        ["<font face='Courier' size='7.6'>source, source_bias</font>",
         "<font face='Courier' size='7.6'>keyword</font>",
         "Le biais de source porté par la donnée"],
    ], [42 * mm, 22 * mm, CONTENT_W - 64 * mm]), Spacer(1, 9)]

    F += [callout(
        "<b>Le choix <font face='Courier' size='8'>keyword</font> contre "
        "<font face='Courier' size='8'>text</font> est déterminant.</b> En type "
        "<font face='Courier' size='8'>text</font>, Elasticsearch découpe <i>Storm Shadow</i> en "
        "deux tokens et l’agrégation <font face='Courier' size='8'>terms</font> les compte "
        "séparément. Tout classement d’entités devient inexploitable. La règle appliquée : "
        "<i>type <font face='Courier' size='8'>text</font> pour ce qui est cherché, "
        "<font face='Courier' size='8'>keyword</font> pour ce qui est agrégé.</i>"), Spacer(1, 8)]
    F += [P("L’identifiant de document reprend l’identifiant TASS : l’ingestion est "
            "<b>idempotente</b>, une réexécution écrase les documents au lieu d’en créer des "
            "doublons. Sans cette précaution, un second passage produirait 20 200 documents et des "
            "agrégats faux. Résultat : <b>10 100 documents indexés, 0 erreur</b>.")]

    F += [PageBreak()]

    # ------------------------------------------------- 8. DASHBOARDS
    F += [H1("8.&nbsp;&nbsp;Tableaux de bord et lecture analytique")]
    F += [H2("Choix de la métrique")]
    F += [P("Toutes les visualisations utilisent "
            "<font face='Courier' size='8'>unique_count(id)</font> et non "
            "<font face='Courier' size='8'>count of records</font>. La distinction est "
            "sémantique : on mesure le nombre d’<b>articles distincts</b> dans lesquels une "
            "entité apparaît, donc sa <i>diffusion</i> dans le discours de TASS, et non le volume "
            "rhétorique d’une dépêche isolée. En renseignement, la question pertinente est "
            "« combien de fois le sujet est revenu à l’agenda », non « combien de fois le mot "
            "a été répété ».")]

    # --- 8.1 WEAPON
    F += [H2("8.1&nbsp;&nbsp;Systèmes d’armes — un référent adverse en tête")]
    F += figure("03-top-weapon.png",
                "<b>Figure 1</b> — Top 15 des systèmes d’armes. Agrégation "
                "<font face='Courier' size='7.4'>terms</font> sur "
                "<font face='Courier' size='7.4'>entities.weapon</font>, mesure en articles distincts.")
    F += [P("<b>HIMARS occupe la première place</b> avec environ 390 articles, devant tout système "
            "russe. Le lance-roquettes le plus cité par l’agence d’État russe est un matériel "
            "américain livré à l’Ukraine.")]
    F += [P("Deux lectures sont possibles et le dispositif ne permet pas de trancher. "
            "<i>Lecture opérationnelle</i> : le système est massivement employé, donc "
            "massivement mentionné. <i>Lecture éditoriale</i> : TASS communique intensément sur "
            "les HIMARS <i>détruits ou interceptés</i>, chaque destruction annoncée servant à "
            "démontrer l’efficacité de la défense russe. Le système fonctionnerait alors comme "
            "trophée narratif.")]
    F += [P("La suite du classement mêle matériels russes (<i>D-20</i>, <i>Msta-B</i>, "
            "<i>Kalibr</i>) et occidentaux (<i>F-16</i>, <i>A-10</i>, <i>M777</i>). Une agrégation "
            "de fréquence <b>ne distingue pas l’arme employée de l’arme visée</b> — limite "
            "structurelle à intégrer à toute lecture de ce graphique.")]

    F += [PageBreak()]

    # --- 8.2 MIL_UNIT
    F += [H2("8.2&nbsp;&nbsp;Unités — une asymétrie de désignation")]
    F += figure("04-top-milunit.png",
                "<b>Figure 2</b> — Top 15 des unités combattantes, après normalisation des variantes.")
    F += [P("Les six premières places sont occupées par des groupements <b>russes</b> — "
            "Battlegroup East, West, South, Center, North, Dnepr — de 125 à 335 articles. Les "
            "brigades ukrainiennes n’apparaissent qu’à partir de la 10<super>e</super> place, "
            "entre 16 et 27 articles : <b>un ordre de grandeur d’écart</b>.")]
    F += [P("Ce déséquilibre est structurel et non conjoncturel : les communiqués du ministère "
            "russe de la Défense sont organisés par groupement de forces, ce qui produit "
            "mécaniquement une désignation systématique des unités russes. L’adversaire n’est "
            "nommé qu’occasionnellement, le plus souvent pour annoncer ses pertes.")]
    F += [P("On relève aussi dans ce classement deux faux positifs caractéristiques — "
            "<i>Nagorno-Karabakh</i> (région) et <i>11th Moscow Conference</i> (événement) — "
            "ainsi qu’une confusion inter-labels, <i>Kalashnikov Group</i> classé MIL_UNIT alors "
            "que le guide d’annotation le place en MIL_ORG.")]

    F += [H2("8.3&nbsp;&nbsp;Un défaut identifié en lisant le tableau de bord")]
    F += [P("La première version de cette visualisation faisait apparaître <b>trois entrées "
            "distinctes pour une même unité</b> : <i>Battlegroup West</i> (280 articles), "
            "<i>western battlegroup</i> (30) et <i>West battlegroup</i> (25). La table de "
            "normalisation couvrait la forme canonique mais pas les inversions produites par le "
            "modèle.")]
    F += figure("04b-top-milunit-avant.png",
                "<b>Figure 3</b> — Avant correction. Les variantes fragmentées occupent trois "
                "lignes du classement et masquent des unités réelles.", max_h=95 * mm)
    F += [P("Après ajout des alias et réexécution de la chaîne d’inférence et d’ingestion :")]
    F += BUL([
        "<i>Battlegroup West</i> passe de la <b>4<super>e</super> à la 2<super>e</super> place</b> "
        "(280 → 325 articles) : <i>le classement précédent était faux</i>.",
        "Quatre brigades ukrainiennes remontent dans le top 15 — 72<super>e</super>, "
        "67<super>e</super>, 128<super>e</super> défense territoriale, 24<super>e</super> "
        "mécanisée — jusque-là masquées par la fragmentation.",
    ])
    F += [Spacer(1, 4)]
    F += [P("Cet épisode illustre que la normalisation d’entités n’est pas un détail "
            "cosmétique : elle <b>modifie l’ordre des résultats</b>, donc les conclusions.")]

    F += [Spacer(1, 6)]

    # --- 8.4 MIL_ORG
    F += [H2("8.4&nbsp;&nbsp;Organisations — un corpus adossé à une source institutionnelle")]
    F += figure("05-top-milorg.png",
                "<b>Figure 4</b> — Top 15 des organisations militaires. Échelle d’un ordre de "
                "grandeur supérieure aux deux graphiques précédents.")
    F += [P("Le <b>ministère russe de la Défense apparaît dans près de 3 850 articles</b>, soit "
            "environ <b>38 % du corpus</b>. Ce chiffre ne décrit pas une réalité opérationnelle "
            "mais une <b>dépendance de sourcing</b> : la rubrique défense de TASS fonctionne "
            "largement comme un canal de reprise des communiqués du ministère. C’est le constat "
            "le plus structurant du corpus, et il conditionne la lecture de tous les autres.")]
    F += [callout(
        "<b>Un renversement apparent, en réalité cohérent.</b> Les <i>Ukrainian Armed Forces</i> "
        "(≈ 1 700 articles) devancent légèrement les <i>Russian Armed Forces</i> "
        "(≈ 1 600). L’adversaire est donc <b>plus cité que soi-même au niveau "
        "institutionnel</b>, alors qu’il est <b>dix fois moins nommé au niveau des unités</b> "
        "(figure 2).<br/><br/>Les deux observations se complètent au lieu de se contredire : "
        "l’adversaire est désigné de façon <b>agrégée et impersonnelle</b> — « les forces "
        "armées ukrainiennes » comme entité abstraite — tandis que les forces russes sont "
        "décrites par leurs formations nommées. Ce contraste de granularité est un marqueur "
        "éditorial identifiable, mesurable, et reproductible sur un autre corpus."), Spacer(1, 9)]
    F += [P("Le reste du classement dessine trois strates. Les <b>armes de service</b> "
            "(<i>Aerospace Forces</i>, <i>Navy</i>, flottes du Pacifique et du Nord) occupent la "
            "tranche intermédiaire. Les <b>industriels de défense</b> — <i>Rostec</i> "
            "(≈ 295 articles), <i>Rosoboronexport</i> (≈ 190) — restent nettement en retrait : "
            "le discours de TASS est <b>opérationnel avant d’être industriel</b>, contrairement à "
            "ce que laisserait attendre l’importance du complexe militaro-industriel dans la "
            "communication publique russe.")]
    F += [P("Deux entrées méritent une mention particulière. <b>NATO</b> (≈ 600 articles) est "
            "la première organisation non russophone du classement, ce qui confirme son rôle "
            "d’antagoniste structurel du récit. Et le <b>Centre russe de réconciliation des "
            "parties en Syrie</b> (≈ 280 articles) révèle un <b>théâtre secondaire persistant</b> "
            "— la Syrie continue d’alimenter la rubrique défense sur toute la période, ce qu’une "
            "lecture centrée sur l’Ukraine aurait manqué.")]

    F += [Spacer(1, 6)]

    # --- 8.5 HEATMAP
    F += [H2("8.5&nbsp;&nbsp;Co-occurrences — qui est associé à quoi")]
    F += figure("06-heatmap.png",
                "<b>Figure 5</b> — Carte thermique des co-occurrences unité × système d’armes, "
                "au sein d’un même article. Top 10 en abscisse, top 10 élargi en ordonnée.")
    F += [P("Cette visualisation répond à une question qu’aucun classement ne peut traiter : "
            "<b>quelle unité est associée à quel système</b>. Elle est aussi la plus révélatrice "
            "des limites du dispositif.")]
    F += BUL([
        "<b>Un bloc dense en haut à gauche.</b> Les six Battlegroups russes croisent fortement "
        "<i>HIMARS</i>, <i>S-300</i>, <i>D-20</i> et <i>2S1 Gvozdika</i> (cellules rouges, "
        "≥ 98 articles). C’est le cœur opérationnel du corpus : les comptes rendus de "
        "groupement énumèrent systématiquement le matériel adverse détruit.",
        "<b>Une longue traîne très creuse.</b> Les brigades ukrainiennes nommées "
        "(35<super>e</super> et 36<super>e</super> Marine, 72<super>e</super> mécanisée, "
        "128<super>e</super> assaut de montagne) n’affichent que des cellules bleues isolées, "
        "à 1-25 articles.",
        "<b>Des grappes hors sujet.</b> <i>Northern fleet</i> × <i>Kalibr</i>, "
        "<i>Taipei administration</i> et <i>South Korean Air Force</i> × <i>F-16</i> / <i>F-15</i> "
        "signalent des théâtres distincts — Arctique, Asie-Pacifique — présents dans la "
        "rubrique défense mais sans lien avec le conflit ukrainien.",
        "<b>Des faux positifs rendus visibles.</b> <i>9th Sevastopol International Maritime "
        "Business Forum</i>, <i>Eastern Europe</i> ou <i>Kalashnikov Group of Companies</i> "
        "classés MIL_UNIT apparaissent ici en lignes propres. La heatmap agit comme un "
        "<b>révélateur d’erreurs d’extraction</b> que les classements agrégés dissimulaient.",
    ])
    F += [Spacer(1, 5)]
    F += [callout(
        "<b>La sparsité de la matrice est en elle-même le résultat.</b> La densité se concentre "
        "dans un bloc 6 × 6 en haut à gauche ; le reste est quasi vide. Autrement dit, TASS "
        "associe des systèmes d’armes à <b>ses propres groupements</b>, rarement à des unités "
        "adverses nommément désignées. La co-occurrence confirme, à l’échelle de l’article, "
        "l’asymétrie de désignation observée à l’échelle du corpus."), Spacer(1, 8)]
    F += [note("<b>Lecture prudente.</b> Une co-occurrence dans un même article n’établit aucun "
               "lien opérationnel. Elle indique seulement que deux entités sont mentionnées "
               "ensemble — ce qui peut signifier « cette unité emploie ce système » comme "
               "« cette unité a détruit ce système ». La granularité de l’article est trop "
               "grossière pour trancher ; une analyse au niveau de la phrase serait nécessaire.")]

    F += [PageBreak()]

    # -------------------------------------------------- 9. NOTE DE RENSEIGNEMENT
    F += [H1("9.&nbsp;&nbsp;Note de renseignement")]
    F += [callout(
        "<b>Source :</b> TASS (agence de presse d’État, Fédération de Russie).<br/>"
        "<b>Corpus :</b> 10 249 articles, rubrique défense, 1<super>er</super> janvier 2022 – "
        "26 octobre 2025.<br/>"
        "<b>Méthode :</b> extraction automatisée d’entités par NER supervisé (F1 0,852), "
        "agrégation Elasticsearch.<br/>"
        "<b>Fiabilité de la source :</b> faible — média d’État, biais éditorial structurel. "
        "<b>Confiance dans l’extraction :</b> moyenne à élevée."), Spacer(1, 9)]

    F += [H2("Appréciation d’ensemble")]
    F += [P("Sur la période 2022-2025, la rubrique défense de TASS fonctionne d’abord comme un "
            "<b>canal de reprise institutionnel</b> : le ministère russe de la Défense apparaît "
            "dans près de 38 % des articles. Le récit s’organise autour de deux axes stables — "
            "une désignation systématique des groupements de forces russes, et une focalisation "
            "sur les matériels occidentaux livrés à l’Ukraine, dont HIMARS constitue le référent "
            "dominant.")]

    F += [H2("Constats")]
    F += NUM([
        "<b>Le système le plus cité est adverse.</b> HIMARS (≈ 390 articles) devance tout "
        "matériel russe. Un système d’armes occidental structure le récit de l’agence davantage "
        "que les capacités nationales.",
        "<b>La désignation des unités est fortement asymétrique.</b> Groupements russes : 125 à "
        "335 articles. Brigades ukrainiennes : 16 à 27. L’écart d’un ordre de grandeur reflète "
        "une organisation du récit par groupement côté russe.",
        "<b>L’adversaire est nommé en bloc, jamais en détail.</b> Les <i>Ukrainian Armed Forces</i> "
        "devancent les forces russes au niveau institutionnel tout en étant dix fois moins "
        "désignées au niveau des unités. Ce contraste de granularité est un marqueur éditorial "
        "mesurable.",
        "<b>Le discours est opérationnel avant d’être industriel.</b> Rostec et Rosoboronexport "
        "restent très en retrait des institutions opérationnelles, ce qui contraste avec la place "
        "du complexe militaro-industriel dans la communication publique russe.",
        "<b>Un théâtre secondaire persiste.</b> Le Centre russe de réconciliation en Syrie "
        "(≈ 280 articles) traverse toute la période : la couverture défense ne se réduit pas "
        "au conflit ukrainien.",
    ])

    F += [H2("Réserves analytiques")]
    F += BUL([
        "<b>Une mention n’est pas un fait.</b> La chaîne compte des occurrences dans un discours, "
        "pas des événements. Un pic de citations peut refléter une intensification "
        "opérationnelle comme une campagne de communication.",
        "<b>Emploi et ciblage sont indistincts.</b> L’agrégation ne dit pas si un système est "
        "cité parce qu’il est utilisé ou parce qu’il est détruit — ambiguïté particulièrement "
        "forte sur les matériels occidentaux.",
        "<b>Source unique, aucun recoupement.</b> Sans source contradictoire, impossible de "
        "distinguer le fait du cadrage éditorial.",
        "<b>Bruit d’extraction résiduel.</b> Quatre familles d’erreurs identifiées, dont des "
        "faux positifs morphologiques et des confusions inter-labels sur les entités rares.",
    ])

    F += [H2("Orientation de collecte")]
    F += [P("La valeur analytique de ce dispositif serait considérablement accrue par "
            "l’application de la même chaîne à une source non russe couvrant la même période. "
            "La comparaison des classements d’entités entre deux corpus adverses mesurerait "
            "directement l’<b>écart narratif</b> : quels systèmes chaque camp choisit de nommer, "
            "quelles unités chaque camp reconnaît. C’est cet écart, davantage que les fréquences "
            "absolues, qui constitue l’information exploitable.")]

    F += [PageBreak()]

    # ---------------------------------------------------- 10. LIMITES
    F += [H1("10.&nbsp;&nbsp;Limites et pistes")]
    F += [table([
        ["Limite", "Effet", "Piste"],
        ["Oubli catastrophique", "Perte des entités génériques, report vers le schéma",
         "Rehearsal, ou second pipe NER dédié"],
        ["Jeu de dev de 159 entités", "F1 par label sensibles à quelques entités",
         "Annoter davantage, ou validation croisée"],
        ["Coordinations non annotées",
         "<font face='Courier' size='7.4'>33rd mechanized and 44th artillery brigades</font> ignoré",
         "Post-traitement par règles"],
        ["Biais de sélection MIL_UNIT", "Dev surreprésentant les bilans de frappes",
         "Documenté ; à citer avec les métriques"],
        ["Faux positifs morphologiques", "Calibres et unités de mesure classés WEAPON",
         "Filtre de post-traitement"],
        ["Normalisation partielle", "Longue traîne non couverte par les alias",
         "Clustering de formes de surface"],
        ["Co-occurrence au niveau article", "Ne distingue pas emploi et ciblage",
         "Analyse au niveau de la phrase"],
        ["Source unique", "Aucun recoupement possible", "Second corpus adverse"],
    ], [44 * mm, 58 * mm, CONTENT_W - 102 * mm]), Spacer(1, 10)]

    # ------------------------------------------- 11. REPRODUCTIBILITE
    F += [H1("11.&nbsp;&nbsp;Reproductibilité")]
    F += [P(f"Dépôt : <font face='Courier' size='8'>{GITHUB}</font>")]
    F += [code([
        "python src/s1_extract.py --section defense --year-min 2022",
        "python src/s2a_sample.py --n 120 --seed 42",
        "python src/s2b_build_annotations.py",
        "python src/s3_build_docbin.py --dev-ratio 0.2 --seed 42",
        "python -m spacy init config config/config.cfg --lang en --pipeline ner",
        "python src/patch_config.py config/config.cfg",
        "python -m spacy train config/config.cfg --output ./output \\",
        "    --paths.train ./data/processed/train.spacy \\",
        "    --paths.dev ./data/processed/dev.spacy",
        "python src/eval_report.py --model ./output/model-best",
        "python src/s4_infer.py --model ./output/model-best",
        "python src/s5_index_es.py --recreate",
    ]), Spacer(1, 8)]
    F += [P("Toutes les graines aléatoires sont fixées "
            "(<font face='Courier' size='8'>seed = 42</font> pour l’échantillonnage et le split, "
            "<font face='Courier' size='8'>seed = 7</font> pour l’échantillon ciblé). La chaîne "
            "est déterministe de bout en bout : une réexécution produit le même jeu de données, "
            "le même découpage et les mêmes agrégats.")]

    doc.build(F)
    print(f"[pdf] -> {OUT}")


if __name__ == "__main__":
    build()
