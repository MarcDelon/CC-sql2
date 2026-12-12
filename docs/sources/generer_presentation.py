"""
Génère la présentation de soutenance (15 diapositives, 16:9) avec transitions et animations.

    python docs/sources/generer_presentation.py

Les animations (apparition, balayage) sont écrites directement dans le XML de chaque
diapositive (élément <p:timing>), car python-pptx ne sait pas les créer.
"""
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt, Emu

MARINE = RGBColor(0x14, 0x21, 0x3D)
ORANGE = RGBColor(0xE8, 0x7D, 0x1E)
CREME = RGBColor(0xF6, 0xF3, 0xEC)
GRIS = RGBColor(0x5B, 0x61, 0x6E)
GRIS_CLAIR = RGBColor(0xDD, 0xD8, 0xCC)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
VERT = RGBColor(0x2E, 0x7D, 0x4F)
ROUGE = RGBColor(0xB3, 0x3A, 0x2E)
TITRE = "Bahnschrift"
TEXTE = "Segoe UI"
CODE = "Consolas"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VIDE = prs.slide_layouts[6]
NUM = [0]


# ----------------------------------------------------------------- utilitaires de dessin
def fond(slide, couleur):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = couleur


def boite(slide, x, y, w, h, couleur, forme=MSO_SHAPE.RECTANGLE, trait=None):
    s = slide.shapes.add_shape(forme, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = couleur
    if trait:
        s.line.color.rgb = trait
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if forme == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def texte(slide, x, y, w, h, contenu, taille=18, couleur=MARINE, gras=False, police=TEXTE,
          align=PP_ALIGN.LEFT, ancre=MSO_ANCHOR.TOP, interligne=1.1):
    """contenu : str ou liste de lignes ; '**x**' met x en gras ; ligne commençant par '· ' = puce."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = ancre
    lignes = contenu if isinstance(contenu, list) else [contenu]
    for i, ligne in enumerate(lignes):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.line_spacing = interligne
        puce = ligne.startswith("· ")
        if puce:
            ligne = ligne[2:]
            r = par.add_run()
            r.text = "—  "
            r.font.color.rgb = ORANGE
            r.font.size = Pt(taille)
            r.font.name = police
            r.font.bold = True
        for k, morceau in enumerate(ligne.split("**")):
            if not morceau:
                continue
            r = par.add_run()
            r.text = morceau
            r.font.size = Pt(taille)
            r.font.name = police
            r.font.bold = gras or (k % 2 == 1)
            r.font.color.rgb = couleur
        if puce:
            par.space_after = Pt(6)
    return tb


def code(slide, x, y, w, h, contenu, taille=12):
    b = boite(slide, x, y, w, h, MARINE, MSO_SHAPE.ROUNDED_RECTANGLE)
    b.adjustments[0] = 0.04
    t = texte(slide, x + 0.2, y + 0.15, w - 0.4, h - 0.3, contenu.strip("\n").split("\n"),
              taille, RGBColor(0xF2, 0xEE, 0xE4), police=CODE, interligne=1.0)
    return b, t


def pied(slide, sombre=False):
    NUM[0] += 1
    c = BLANC if sombre else GRIS
    texte(slide, 0.6, 7.02, 7, 0.3, "Projet 8  ·  Billetterie LittoralExpress  ·  Keyce Informatique & IA - IUGEE",
          10, c)
    texte(slide, 12.0, 7.02, 0.8, 0.3, f"{NUM[0]:02d}", 10, c, gras=True, align=PP_ALIGN.RIGHT)


def entete(slide, numero, titre, sous_titre=None):
    texte(slide, 0.6, 0.38, 8.0, 0.4, numero, 14, ORANGE, gras=True, police=TITRE)
    t = texte(slide, 0.6, 0.65, 11.5, 0.8, titre, 32, MARINE, gras=True, police=TITRE)
    s = None
    if sous_titre:
        s = texte(slide, 0.6, 1.35, 11.8, 0.5, sous_titre, 15, GRIS)
    return t, s


def notes(slide, txt):
    slide.notes_slide.notes_text_frame.text = txt


# ----------------------------------------------------------------- transitions et animations
P = "http://schemas.openxmlformats.org/presentationml/2006/main"


def transition(slide, type_="fade", direction=None):
    t = etree.SubElement(slide._element, qn("p:transition"))
    t.set("spd", "med")
    e = etree.SubElement(t, qn(f"p:{type_}"))
    if direction:
        e.set("dir", direction)


EFFETS = {  # nom -> (presetID, presetSubtype, filtre)
    "fondu": (10, 0, "fade"),
    "gauche": (22, 8, "wipe(left)"),
    "bas": (22, 4, "wipe(down)"),
    "haut": (22, 1, "wipe(up)"),
}


def animer(slide, groupes):
    """groupes : liste d'étapes ; chaque étape = liste de (forme, effet).
    Étape 0 : démarre seule après la transition ; étapes suivantes : au clic.
    Dans une étape, les éléments apparaissent l'un après l'autre (après le précédent)."""
    ident = [2]

    def nid():
        ident[0] += 1
        return ident[0]

    racine = etree.Element(qn("p:timing"))
    tnlst = etree.SubElement(racine, qn("p:tnLst"))
    par0 = etree.SubElement(tnlst, qn("p:par"))
    ctn0 = etree.SubElement(par0, qn("p:cTn"), id="1", dur="indefinite", restart="never", nodeType="tmRoot")
    ch0 = etree.SubElement(ctn0, qn("p:childTnLst"))
    seq = etree.SubElement(ch0, qn("p:seq"), concurrent="1", nextAc="seek")
    ctn_seq = etree.SubElement(seq, qn("p:cTn"), id="2", dur="indefinite", nodeType="mainSeq")
    ch_seq = etree.SubElement(ctn_seq, qn("p:childTnLst"))
    for g, groupe in enumerate(groupes):
        par_g = etree.SubElement(ch_seq, qn("p:par"))
        ctn_g = etree.SubElement(par_g, qn("p:cTn"), id=str(nid()), fill="hold")
        st = etree.SubElement(ctn_g, qn("p:stCondLst"))
        etree.SubElement(st, qn("p:cond"), delay="indefinite")
        if g == 0:
            c = etree.SubElement(st, qn("p:cond"), evt="onBegin", delay="0")
            etree.SubElement(c, qn("p:tn"), val="2")
        ch_g = etree.SubElement(ctn_g, qn("p:childTnLst"))
        delai = 0
        for k, (forme, effet) in enumerate(groupe):
            preset, sous, filtre = EFFETS[effet]
            duree = 500
            par_i = etree.SubElement(ch_g, qn("p:par"))
            ctn_i = etree.SubElement(par_i, qn("p:cTn"), id=str(nid()), fill="hold")
            sti = etree.SubElement(ctn_i, qn("p:stCondLst"))
            etree.SubElement(sti, qn("p:cond"), delay=str(delai))
            chi = etree.SubElement(ctn_i, qn("p:childTnLst"))
            par_e = etree.SubElement(chi, qn("p:par"))
            type_noeud = "afterEffect" if (g == 0 or k > 0) else "clickEffect"
            ctn_e = etree.SubElement(par_e, qn("p:cTn"), id=str(nid()), presetID=str(preset),
                                     presetClass="entr", presetSubtype=str(sous), fill="hold",
                                     nodeType=type_noeud)
            ste = etree.SubElement(ctn_e, qn("p:stCondLst"))
            etree.SubElement(ste, qn("p:cond"), delay="0")
            che = etree.SubElement(ctn_e, qn("p:childTnLst"))
            # rendre visible
            st_set = etree.SubElement(che, qn("p:set"))
            cb = etree.SubElement(st_set, qn("p:cBhvr"))
            ct = etree.SubElement(cb, qn("p:cTn"), id=str(nid()), dur="1", fill="hold")
            s2 = etree.SubElement(ct, qn("p:stCondLst"))
            etree.SubElement(s2, qn("p:cond"), delay="0")
            tg = etree.SubElement(cb, qn("p:tgtEl"))
            etree.SubElement(tg, qn("p:spTgt"), spid=str(forme.shape_id))
            an = etree.SubElement(cb, qn("p:attrNameLst"))
            etree.SubElement(an, qn("p:attrName")).text = "style.visibility"
            to = etree.SubElement(st_set, qn("p:to"))
            etree.SubElement(to, qn("p:strVal"), val="visible")
            # effet
            ae = etree.SubElement(che, qn("p:animEffect"), transition="in", filter=filtre)
            cb2 = etree.SubElement(ae, qn("p:cBhvr"))
            etree.SubElement(cb2, qn("p:cTn"), id=str(nid()), dur=str(duree))
            tg2 = etree.SubElement(cb2, qn("p:tgtEl"))
            etree.SubElement(tg2, qn("p:spTgt"), spid=str(forme.shape_id))
            delai += 350
    prev = etree.SubElement(seq, qn("p:prevCondLst"))
    c = etree.SubElement(prev, qn("p:cond"), evt="onPrev", delay="0")
    etree.SubElement(etree.SubElement(c, qn("p:tgtEl")), qn("p:sldTgt"))
    nxt = etree.SubElement(seq, qn("p:nextCondLst"))
    c = etree.SubElement(nxt, qn("p:cond"), evt="onNext", delay="0")
    etree.SubElement(etree.SubElement(c, qn("p:tgtEl")), qn("p:sldTgt"))
    slide._element.append(racine)


def logos_bas(slide):
    slide.shapes.add_picture("logos/logo_iugee.png", Inches(9.8), Inches(6.93), height=Inches(0.42))
    slide.shapes.add_picture("logos/logo_keyce.png", Inches(11.0), Inches(6.95), height=Inches(0.38))


def nouvelle(sombre=False):
    s = prs.slides.add_slide(VIDE)
    fond(s, MARINE if sombre else CREME)
    return s


# =================================================================== 01 TITRE
s = nouvelle(sombre=True)
boite(s, 0, 0, 0.28, 7.5, ORANGE)
carte = boite(s, 8.65, 0.55, 4.15, 1.35, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
l1 = s.shapes.add_picture("logos/logo_iugee.png", Inches(8.85), Inches(0.82), height=Inches(0.78))
l2 = s.shapes.add_picture("logos/logo_keyce.png", Inches(11.05), Inches(0.92), height=Inches(0.58))
k = texte(s, 0.9, 1.0, 7, 0.4, "BASE DE DONNÉES RELATIONNELLES, SQL ET STRUCTURE DE DONNÉES II", 13, ORANGE,
          gras=True, police=TITRE)
t1 = texte(s, 0.9, 2.05, 11, 1.0, "Un siège, un billet.", 60, BLANC, gras=True, police=TITRE)
t2 = texte(s, 0.9, 3.15, 11, 1.2, ["Empêcher la double vente dans la billetterie", "de LittoralExpress"], 28, BLANC,
           police=TITRE)
sep = boite(s, 0.92, 4.55, 1.2, 0.06, ORANGE)
eq = texte(s, 0.9, 4.8, 7.5, 1.3, ["NZENANG TCHOUANTCHEU Marc Delon", "YOUP YOUP Soter Auton",
                                   "NYEMECK Charles Stéphane"], 17, BLANC)
ens = texte(s, 8.65, 5.0, 4.2, 1.0, ["Enseignant : **M. TOBOU Patrick**", "Projet 8  ·  2026 - 2027"], 15, BLANC,
            align=PP_ALIGN.RIGHT)
texte(s, 0.9, 6.85, 8, 0.3, "Keyce Informatique & IA  ·  IUGEE  ·  Campus de Douala-Bonapriso", 11,
      RGBColor(0xB8, 0xC0, 0xD0))
NUM[0] += 1
transition(s, "fade")
animer(s, [[(k, "fondu"), (t1, "gauche"), (t2, "gauche"), (sep, "gauche"), (eq, "fondu"), (ens, "fondu")]])
notes(s, "Présentation du groupe et du sujet : projet 8, billetterie de transport interurbain. "
         "Notre fil rouge tient en une phrase : un siège, un billet.")

# =================================================================== 02 CONTEXTE
s = nouvelle()
entete(s, "01  CONTEXTE", "LittoralExpress, une compagnie qui vend partout à la fois",
       "Compagnie fictive de bus interurbains : toutes les données du projet sont inventées.")
chiffres = [("12", "villes desservies", "Douala, Yaoundé, Bafoussam, Kribi, Limbé, Buea..."),
            ("132", "lignes", "chaque couple de villes, dans les deux sens"),
            ("100", "bus", "de 30 à 70 places, soit 5 000 sièges"),
            ("12", "départs / jour", "de 5 h 00 à 18 h 45")]
anim = []
for i, (n, lib, det) in enumerate(chiffres):
    x = 0.6 + i * 3.1
    c = boite(s, x, 2.15, 2.85, 2.2, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
    t = texte(s, x + 0.25, 2.3, 2.5, 1.0, n, 54, ORANGE, gras=True, police=TITRE)
    l = texte(s, x + 0.25, 3.25, 2.5, 0.4, lib, 17, MARINE, gras=True)
    d = texte(s, x + 0.25, 3.68, 2.45, 0.7, det, 12, GRIS)
    anim.append([(c, "haut"), (t, "fondu"), (l, "fondu"), (d, "fondu")])
bande = boite(s, 0.6, 4.75, 12.1, 1.75, MARINE, MSO_SHAPE.ROUNDED_RECTANGLE)
bt = texte(s, 0.95, 4.92, 3.4, 1.4, ["3 canaux", "vendent les mêmes", "sièges en même temps"], 18, BLANC, gras=True,
           police=TITRE)
canaux = texte(s, 4.4, 4.95, 8.1, 1.45,
               ["· **12 agences** en propre, une par ville",
                "· **88 points relais** (boutiques partenaires)",
                "· **un site web** ouvert 24 h / 24, paiement Orange Money, MTN MoMo, carte"], 15, BLANC)
logos_bas(s)
pied(s)
transition(s, "push", "u")
animer(s, [sum(anim, []), [(bande, "gauche"), (bt, "fondu"), (canaux, "fondu")]])
notes(s, "Contexte : 12 villes, 132 lignes, 100 bus. Le point important est en bas : trois canaux vendent les "
         "mêmes sièges au même moment. C'est l'origine du problème.")

# =================================================================== 03 PROBLEMATIQUE
s = nouvelle()
entete(s, "02  PROBLÉMATIQUE", "Deux voyageurs, un seul siège")
# deux billets
b1 = boite(s, 0.7, 1.9, 3.6, 1.55, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE, trait=MARINE)
t_b1 = texte(s, 0.9, 2.0, 3.3, 1.4, ["BILLET n° 94041", "Douala → Yaoundé", "15/12  05 h 00   ·   **Siège 12**",
                                     "Vendu au guichet de Douala"], 13, MARINE)
b2 = boite(s, 0.7, 3.75, 3.6, 1.55, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE, trait=MARINE)
t_b2 = texte(s, 0.9, 3.85, 3.3, 1.4, ["BILLET n° 94042", "Douala → Yaoundé", "15/12  05 h 00   ·   **Siège 12**",
                                      "Vendu en ligne, 2 s plus tard"], 13, MARINE)
fl = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(4.55), Inches(3.15), Inches(1.0), Inches(0.6))
fl.fill.solid(); fl.fill.fore_color.rgb = ORANGE; fl.line.fill.background()
siege = boite(s, 5.7, 2.6, 2.1, 1.7, ROUGE, MSO_SHAPE.ROUNDED_RECTANGLE)
t_siege = texte(s, 5.7, 2.75, 2.1, 1.4, ["Siège 12", "vendu 2 fois"], 22, BLANC, gras=True, police=TITRE,
                align=PP_ALIGN.CENTER)
q = boite(s, 8.1, 1.9, 4.6, 3.4, MARINE, MSO_SHAPE.ROUNDED_RECTANGLE)
tq = texte(s, 8.4, 2.05, 4.1, 3.2,
           ["LA QUESTION DU SUJET", "",
            "Comment empêcher la vente simultanée d'un même siège par plusieurs guichets ou canaux, "
            "tout en gardant un système **fluide**, capable de traiter de nombreuses réservations en parallèle ?"],
           15, BLANC)
ten = texte(s, 0.7, 5.6, 12, 1.2,
            ["· Tout bloquer pendant chaque vente : plus de double vente... mais tout le monde attend.",
             "· Ne rien bloquer : c'est rapide... mais les doubles ventes reviennent.",
             "· Notre objectif : **verrouiller juste ce qu'il faut**, au bon moment."], 15, MARINE)
logos_bas(s)
pied(s)
transition(s, "fade")
animer(s, [[(b1, "gauche"), (t_b1, "fondu"), (b2, "gauche"), (t_b2, "fondu")],
           [(fl, "gauche"), (siege, "fondu"), (t_siege, "fondu")],
           [(q, "bas"), (tq, "fondu")],
           [(ten, "fondu")]])
notes(s, "Le problème vécu : deux billets pour le siège 12 du même départ, vendus à 2 secondes d'écart. "
         "La difficulté est d'éviter cela sans ralentir toutes les ventes.")

# =================================================================== 04 DEMARCHE
s = nouvelle()
entete(s, "03  DÉMARCHE", "Du besoin à la preuve, en cinq étapes",
       "Chaque étape reprend une partie du cours ; chaque décision est vérifiée par un test.")
etapes = [("1", "Analyser", "Acteurs, 11 règles de gestion, volumétrie"),
          ("2", "Modéliser", "Dépendances fonctionnelles, MCD, MLD, 1FN → 3FN"),
          ("3", "Implémenter", "MySQL 8.0 : 13 tables, contraintes, déclencheurs, procédures"),
          ("4", "Tester", "Transactions, 2 sessions, interblocage, 50 connexions"),
          ("5", "Optimiser", "EXPLAIN avant / après, index B+, sauvegarde")]
ligne = boite(s, 0.9, 3.55, 11.6, 0.06, GRIS_CLAIR)
anim = [(ligne, "gauche")]
for i, (n, tit, det) in enumerate(etapes):
    x = 0.6 + i * 2.5
    rond = boite(s, x + 0.75, 3.1, 0.95, 0.95, ORANGE if i == 3 else MARINE, MSO_SHAPE.OVAL)
    tn = texte(s, x + 0.75, 3.22, 0.95, 0.7, n, 26, BLANC, gras=True, police=TITRE, align=PP_ALIGN.CENTER)
    tt = texte(s, x, 4.3, 2.45, 0.5, tit, 20, MARINE, gras=True, police=TITRE, align=PP_ALIGN.CENTER)
    td = texte(s, x + 0.1, 4.8, 2.25, 1.2, det, 13, GRIS, align=PP_ALIGN.CENTER)
    anim += [(rond, "fondu"), (tn, "fondu"), (tt, "fondu"), (td, "fondu")]
outils = texte(s, 0.6, 6.15, 12, 0.5, "Outils : MySQL 8.0 (InnoDB) dans Docker  ·  HeidiSQL  ·  Git / GitHub  ·  "
                                       "scripts .sql rejouables dans l'ordre (installer.sh)", 13, GRIS,
               align=PP_ALIGN.CENTER)
anim.append((outils, "fondu"))
logos_bas(s)
pied(s)
transition(s, "push", "l")
animer(s, [anim])
notes(s, "Notre démarche suit le plan du cours : analyse, modélisation, implémentation, tests, optimisation.")

# =================================================================== 05 REGLES DE GESTION
s = nouvelle()
entete(s, "04  RÈGLES DE GESTION", "Chaque règle devient un mécanisme de la base",
       "Rien ne repose sur la bonne volonté du programme qui écrit dans la base.")
regles = [("RG1", "Un siège = une seule réservation active par départ", "UNIQUE + verrou FOR UPDATE"),
          ("RG2", "Le siège doit appartenir au bus du départ", "Déclencheur BEFORE INSERT"),
          ("RG4", "Non payé en 15 min → la réservation expire", "Procédure + événement chaque minute"),
          ("RG5", "Montant payé = prix du billet", "Déclencheur sur paiement"),
          ("RG6", "On n'efface jamais une réservation : on l'annule", "Déclencheur BEFORE DELETE"),
          ("RG7", "Remboursement 90 % (≥ 24 h avant) ou 50 %", "Procédure sp_annuler"),
          ("RG8", "Tout changement de statut est tracé", "Déclencheurs → journal_audit")]
anim = []
for i, (c, r, m) in enumerate(regles):
    y = 1.95 + i * 0.66
    fond_l = boite(s, 0.6, y, 12.1, 0.58, BLANC if i % 2 == 0 else RGBColor(0xEF, 0xEB, 0xE2))
    tc = texte(s, 0.75, y + 0.1, 0.9, 0.4, c, 15, ORANGE, gras=True, police=TITRE)
    tr = texte(s, 1.7, y + 0.1, 6.6, 0.4, r, 15, MARINE)
    tm = texte(s, 8.4, y + 0.1, 4.2, 0.4, m, 14, MARINE, gras=True)
    anim.append([(fond_l, "gauche"), (tc, "fondu"), (tr, "fondu"), (tm, "fondu")])
logos_bas(s)
pied(s)
transition(s, "fade")
animer(s, [sum(anim[:3], []), sum(anim[3:], [])])
notes(s, "Sept des onze règles de gestion. À gauche la règle métier, à droite le mécanisme SQL qui la garantit.")

# =================================================================== 06 NORMALISATION
s = nouvelle()
entete(s, "05  NORMALISATION", "Du « cahier du guichet » au schéma en 3FN",
       "On part d'un fichier plat : une ligne par billet vendu, comme le tiendrait un guichet sans base.")
plat = code(s, 0.6, 1.95, 12.1, 0.75,
            "BILLET (num_billet, client, telephones, ligne, ville_depart, ville_arrivee, prix_ligne,\n"
            "        date_depart, immatriculation, marque_bus, num_siege, montant_paye, modes_paiement)", 12)
fn = [("1FN", "Une seule valeur par case",
       "« telephones » et « modes_paiement » contiennent des listes → un téléphone par client, "
       "un paiement par billet dans sa propre table."),
      ("2FN", "Toute la clé", "Avec la clé (date, immatriculation, siège), la marque ne dépend que de "
                              "l'immatriculation : dépendance partielle → table BUS."),
      ("3FN", "Rien que la clé", "num_billet → ligne → prix_ligne : dépendance transitive. Si le tarif change, "
                                 "il faudrait corriger des milliers de billets → tables LIGNE et DEPART.")]
anim = [[plat[0], plat[1]]]
anim = [[(plat[0], "fondu"), (plat[1], "fondu")]]
for i, (f, tit, det) in enumerate(fn):
    x = 0.6 + i * 4.1
    c = boite(s, x, 3.0, 3.85, 2.75, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = texte(s, x + 0.25, 3.1, 3.4, 0.7, f, 34, ORANGE, gras=True, police=TITRE)
    tt = texte(s, x + 0.25, 3.8, 3.4, 0.4, tit, 16, MARINE, gras=True)
    td = texte(s, x + 0.25, 4.25, 3.4, 1.5, det, 12.5, GRIS)
    anim.append([(c, "haut"), (tf, "fondu"), (tt, "fondu"), (td, "fondu")])
res = texte(s, 0.6, 6.0, 12.1, 0.6, "Résultat : 13 tables vérifiées une à une avec les trois questions du cours  "
                                    "(attributs simples ?  toute la clé ?  directement la clé ?)", 14, MARINE,
            gras=True, align=PP_ALIGN.CENTER)
anim.append([(res, "fondu")])
logos_bas(s)
pied(s)
transition(s, "push", "u")
animer(s, anim)
notes(s, "Démonstration de la normalisation sur un exemple concret. Insister sur la 3FN : dépendance transitive "
         "billet → ligne → prix.")

# =================================================================== 07 MCD
s = nouvelle()
texte(s, 0.6, 0.3, 6.0, 0.4, "06  MCD", 14, ORANGE, gras=True, police=TITRE)
texte(s, 0.6, 0.55, 8, 0.6, "Le modèle conceptuel (Merise)", 26, MARINE, gras=True, police=TITRE)
cadre = boite(s, 0.45, 1.2, 8.15, 5.7, BLANC)
img = s.shapes.add_picture("docs/images/mcd.png", Inches(0.55), Inches(1.27), height=Inches(5.56))
lec = texte(s, 8.9, 1.3, 3.9, 5.5,
            ["11 entités, 14 associations", "",
             "RESERVATION (1,1) — (0,n) DEPART", "Une réservation concerne un seul départ ; un départ a 0 ou "
             "plusieurs réservations.", "",
             "RESERVATION (0,1) — (1,1) PAIEMENT", "Au plus un paiement : une réservation peut expirer sans être "
             "payée.", "",
             "ATTENDRE porte date_demande et statut : ils dépendent du client ET du départ."], 12, MARINE)
logos_bas(s)
pied(s)
transition(s, "fade")
animer(s, [[(cadre, "fondu"), (img, "fondu")], [(lec, "fondu")]])
notes(s, "Le MCD, dessiné dans le style WinDesign. Lire deux cardinalités à voix haute.")

# =================================================================== 08 MLD
s = nouvelle()
entete(s, "07  MLD ET DONNÉES", "13 tables, près de 100 000 réservations",
       "Jeu de données généré en SQL (CTE récursives + CRC32) : reproductible, entièrement fictif.")
mld = code(s, 0.6, 1.95, 7.3, 4.65, """LIGNE       (id_ligne, code_ligne, ..., #ville_depart,
             #ville_arrivee)
BUS         (id_bus, immatriculation, marque, ...)
SIEGE       (id_siege, numero_siege, #id_bus)
DEPART      (id_depart, date_heure_depart, statut,
             #id_ligne, #id_bus)
CLIENT      (id_client, nom, prenom, telephone, ...)
RESERVATION (id_reservation, date_reservation, prix,
             statut, siege_actif, #id_depart,
             #id_siege, #id_client, #id_agence)
PAIEMENT    (id_paiement, montant, ..., #id_reservation)
ANNULATION  (id_annulation, ..., #id_reservation)
LISTE_ATTENTE (#id_depart, #id_client, date_demande,
               statut)
+ VILLE, AGENCE, REMBOURSEMENT, JOURNAL_AUDIT""", 11.5)
vol = [("94 000", "réservations"), ("85 000", "paiements"), ("8 300", "annulations"), ("2 700", "départs")]
anim = []
for i, (n, l) in enumerate(vol):
    x = 8.25 + (i % 2) * 2.25
    y = 1.95 + (i // 2) * 1.55
    c = boite(s, x, y, 2.1, 1.38, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
    tn = texte(s, x + 0.15, y + 0.12, 1.9, 0.7, n, 28, ORANGE, gras=True, police=TITRE)
    tl = texte(s, x + 0.15, y + 0.78, 1.9, 0.4, l, 13, MARINE)
    anim += [(c, "fondu"), (tn, "fondu"), (tl, "fondu")]
ch = texte(s, 8.25, 5.15, 4.45, 1.4, ["Chargement complet : **≈ 25 s**",
                                       "Toutes les tables > 100 lignes", "(sauf VILLE, table de paramétrage)"],
           13, MARINE)
logos_bas(s)
pied(s)
transition(s, "push", "l")
animer(s, [[(mld[0], "fondu"), (mld[1], "fondu")], anim + [(ch, "fondu")]])
notes(s, "Passage au MLD : les associations (1,1)-(0,n) deviennent des clés étrangères, ATTENDRE devient la table "
         "LISTE_ATTENTE à clé composée.")

# =================================================================== 09 SOLUTION 2 NIVEAUX
s = nouvelle()
entete(s, "08  LA SOLUTION", "Deux barrières contre la double vente")
n1 = texte(s, 0.6, 1.55, 6, 0.5, "BARRIÈRE 1  ·  LE SCHÉMA", 15, ORANGE, gras=True, police=TITRE)
c1 = code(s, 0.6, 2.05, 6.0, 2.05, """siege_actif INT GENERATED ALWAYS AS
  (CASE WHEN statut IN ('EN_ATTENTE','CONFIRMEE')
        THEN id_siege END) STORED,

UNIQUE (id_depart, siege_actif)""", 12.5)
e1 = texte(s, 0.6, 4.25, 6.0, 2.3,
           ["· siege_actif vaut NULL quand le billet est annulé ou expiré.",
            "· MySQL accepte plusieurs NULL dans un UNIQUE : le siège peut être **revendu**.",
            "· Mais jamais deux réservations **actives** : erreur 1062, quel que soit le programme."], 13.5, MARINE)
n2 = texte(s, 6.95, 1.55, 6, 0.5, "BARRIÈRE 2  ·  LA TRANSACTION", 15, ORANGE, gras=True, police=TITRE)
c2 = code(s, 6.95, 2.05, 5.8, 2.05, """START TRANSACTION;
SELECT id_bus FROM siege
 WHERE id_siege = p_id_siege FOR UPDATE;
-- contrôles, puis INSERT
COMMIT;""", 12.5)
e2 = texte(s, 6.95, 4.25, 5.8, 2.3,
           ["· Verrou exclusif sur **un seul siège** : les autres ventes continuent.",
            "· La 2e session attend, puis reçoit un refus propre : « Siège déjà réservé ».",
            "· Le tout dans sp_reserver : ROLLBACK automatique en cas d'erreur."], 13.5, MARINE)
logos_bas(s)
pied(s)
transition(s, "fade")
animer(s, [[(n1, "fondu"), (c1[0], "fondu"), (c1[1], "fondu")], [(e1, "fondu")],
           [(n2, "fondu"), (c2[0], "fondu"), (c2[1], "fondu")], [(e2, "fondu")]])
notes(s, "Cœur du projet. Barrière 1 : le schéma lui-même. Barrière 2 : la transaction avec FOR UPDATE. "
         "Défense en profondeur : si un programme oublie le verrou, UNIQUE protège quand même.")

# =================================================================== 10 SCENARIO
s = nouvelle()
entete(s, "09  DÉMONSTRATION", "Deux guichets, le même siège, au même moment",
       "Scénario rejoué en direct avec deux sessions MySQL côte à côte.")
texte(s, 1.0, 1.95, 5.3, 0.4, "Session A  ·  guichet de Douala", 15, MARINE, gras=True, police=TITRE)
texte(s, 7.0, 1.95, 5.6, 0.4, "Session B  ·  vente en ligne", 15, MARINE, gras=True, police=TITRE)
axe = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.7), Inches(2.4), Inches(0.7), Inches(6.6))
axe.line.color.rgb = GRIS
axe.line.width = Pt(2)
etapes = [("A", "START TRANSACTION", MARINE),
          ("A", "SELECT ... FROM siege WHERE id_siege = 4824 FOR UPDATE  → verrou", MARINE),
          ("B", "CALL sp_reserver(...)   → bloquée, elle attend le verrou", GRIS),
          ("A", "INSERT INTO reservation (...)", MARINE),
          ("A", "COMMIT   → verrou libéré", MARINE),
          ("B", "« Siège déjà réservé pour ce départ »   → ROLLBACK", ROUGE)]
groupes = []
for i, (sess, txt, coul) in enumerate(etapes):
    y = 2.5 + i * 0.68
    x = 1.0 if sess == "A" else 7.0
    w = 5.7 if sess == "A" else 5.75
    b = boite(s, x, y, w, 0.55, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE, trait=coul)
    t = texte(s, x + 0.15, y + 0.11, w - 0.3, 0.4, txt, 12, coul, gras=(coul == ROUGE))
    groupes.append([(b, "gauche" if sess == "A" else "haut"), (t, "fondu")])
logos_bas(s)
pied(s)
transition(s, "push", "u")
animer(s, groupes)
notes(s, "À dérouler clic par clic, puis à refaire en direct (guide de soutenance, scénario 1).")

# =================================================================== 11 ISOLATION / DEADLOCK
s = nouvelle()
entete(s, "10  ISOLATION ET INTERBLOCAGE", "Quel niveau d'isolation choisir ?")
cols = [("READ COMMITTED", "A lit 5 places, puis 4", "Lecture non répétable : la valeur change en cours de "
                                                      "transaction.", GRIS),
        ("REPEATABLE READ", "A lit 12, puis encore 12", "Instantané stable. Choix retenu, mais avec FOR UPDATE : "
                                                        "la lecture seule ne verrouille rien.", VERT),
        ("SERIALIZABLE", "ERROR 1213 Deadlock", "Sûr, mais les lectures posent des verrous : attentes et "
                                                "interblocages.", ROUGE)]
groupes = []
for i, (niv, obs, exp, coul) in enumerate(cols):
    x = 0.6 + i * 4.1
    c = boite(s, x, 1.65, 3.85, 2.55, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE, trait=coul)
    bd = boite(s, x, 1.65, 3.85, 0.12, coul)
    tn = texte(s, x + 0.2, 1.9, 3.5, 0.4, niv, 17, MARINE, gras=True, police=TITRE)
    to = texte(s, x + 0.2, 2.4, 3.5, 0.4, obs, 14, coul, gras=True)
    te = texte(s, x + 0.2, 2.9, 3.5, 1.3, exp, 12.5, GRIS)
    groupes.append([(c, "haut"), (bd, "fondu"), (tn, "fondu"), (to, "fondu"), (te, "fondu")])
dl = boite(s, 0.6, 4.45, 12.1, 2.15, MARINE, MSO_SHAPE.ROUNDED_RECTANGLE)
dlt = texte(s, 0.9, 4.6, 5.5, 1.9, ["**Interblocage provoqué**", "A verrouille le siège X puis veut Y ;",
                                     "B verrouille Y puis veut X.",
                                     "InnoDB détecte le cycle : « WE ROLL BACK TRANSACTION (2) »."], 14, BLANC)
dlc = texte(s, 6.6, 4.6, 5.9, 1.9, ["**Correction**", "Toujours verrouiller dans le même ordre :",
                                    "SELECT ... WHERE id_siege IN (X, Y)", "ORDER BY id_siege FOR UPDATE;"], 14,
            BLANC)
logos_bas(s)
pied(s)
transition(s, "fade")
animer(s, groupes + [[(dl, "gauche"), (dlt, "fondu"), (dlc, "fondu")]])
notes(s, "Résultats réels des scénarios 3a, 3b, 3c et 4 (scripts auto_scenario3.sh et auto_scenario4.sh).")

# =================================================================== 12 TEST DE CHARGE
s = nouvelle()
entete(s, "11  TEST DE CHARGE", "50 connexions en même temps : sûr ET fluide")
ca = boite(s, 0.6, 1.6, 5.95, 2.85, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
ta = texte(s, 0.9, 1.75, 5.5, 2.6, ["TEST A  ·  50 guichets, LE MÊME siège", "",
                                     "1 réussite   ·   49 refus propres", "",
                                     "1 seule réservation active dans la base", "en 233 ms"], 15, MARINE)
grand_a = texte(s, 4.35, 2.45, 2.1, 1.0, "1/50", 40, ORANGE, gras=True, police=TITRE, align=PP_ALIGN.RIGHT)
cb = boite(s, 6.75, 1.6, 5.95, 2.85, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
tb_ = texte(s, 7.05, 1.75, 5.5, 2.6, ["TEST B  ·  50 clients, 50 sièges différents", "",
                                       "50 réservations sur 50", "",
                                       "aucune attente inutile", "en 300 ms"], 15, MARINE)
grand_b = texte(s, 10.4, 2.45, 2.2, 1.0, "50/50", 40, VERT, gras=True, police=TITRE, align=PP_ALIGN.RIGHT)
bug = boite(s, 0.6, 4.7, 12.1, 1.95, MARINE, MSO_SHAPE.ROUNDED_RECTANGLE)
bugt = texte(s, 0.9, 4.82, 11.5, 1.75,
             ["**Ce que le test nous a appris**",
              "Dans notre 1re version, le verrou était posé APRÈS une première lecture. En REPEATABLE READ, "
              "l'instantané était donc pris trop tôt : 14 sessions sur 49 ne voyaient pas la vente précédente et "
              "c'est la contrainte UNIQUE qui les a arrêtées. Correction : poser le verrou en premier → 49 refus "
              "propres."], 13.5, BLANC)
logos_bas(s)
pied(s)
transition(s, "push", "l")
animer(s, [[(ca, "haut"), (ta, "fondu"), (grand_a, "fondu")], [(cb, "haut"), (tb_, "fondu"), (grand_b, "fondu")],
           [(bug, "gauche"), (bugt, "fondu")]])
notes(s, "Script test_charge_50.sh. Le défaut de la première version est un bon exemple d'esprit critique : "
         "sans le UNIQUE, il y aurait eu des doubles ventes.")

# =================================================================== 13 EXPLAIN
s = nouvelle()
entete(s, "12  OPTIMISATION", "EXPLAIN avant / après : jusqu'à 18 fois plus rapide",
       "Médiane de 7 exécutions EXPLAIN ANALYZE, temps en millisecondes (échelle logarithmique).")
donnees = CategoryChartData()
donnees.categories = ["E5 Historique client", "E4 Remplissage demain", "E3 Ventes 7 jours",
                      "E2 Encaissements du mois", "E1 Réservations à expirer"]
donnees.add_series("Avant index", (0.62, 3.0, 204.0, 55.0, 49.6))
donnees.add_series("Après index", (0.54, 0.8, 11.2, 12.1, 0.03))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.85), Inches(7.6), Inches(4.85), donnees)
graph = gf.chart
graph.has_legend = True
graph.legend.position = XL_LEGEND_POSITION.BOTTOM
graph.legend.include_in_layout = False
graph.legend.font.size = Pt(12)
graph.series[0].format.fill.solid(); graph.series[0].format.fill.fore_color.rgb = GRIS_CLAIR
graph.series[1].format.fill.solid(); graph.series[1].format.fill.fore_color.rgb = ORANGE
for se in graph.series:
    se.data_labels.show_value = True
    se.data_labels.font.size = Pt(10)
    se.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
graph.category_axis.tick_labels.font.size = Pt(11)
graph.value_axis.tick_labels.font.size = Pt(10)
graph.value_axis.has_major_gridlines = False
from pptx.enum.chart import XL_AXIS_CROSSES
graph.value_axis.crosses = XL_AXIS_CROSSES.MINIMUM
sc = graph.value_axis._element.find(qn("c:scaling"))
lb = etree.SubElement(sc, qn("c:logBase")); lb.set("val", "10")
sc.insert(0, lb)
mn = etree.SubElement(sc, qn("c:min")); mn.set("val", "0.01")
expl = texte(s, 8.4, 1.9, 4.4, 4.8,
             ["**Index B+ composite**", "(statut, date_reservation) : égalité d'abord, plage ensuite.", "",
              "**Index couvrant**", "Toutes les colonnes sont dans l'index : la table n'est même pas lue "
              "(« Using index »).", "",
              "**Requête SARGable**", "DATE_FORMAT(date) = '2026-11' empêche l'index ; une plage de dates "
              "l'utilise.", "",
              "**E1 : 94 149 lignes lues → 1**"], 13, MARINE)
logos_bas(s)
pied(s)
transition(s, "fade")
animer(s, [[(gf, "fondu")], [(expl, "fondu")]])
notes(s, "Tableau complet dans docs/mesures_explain.md. E5 montre qu'un index n'apporte pas toujours de gain de "
         "temps : il supprime surtout le tri (filesort).")

# =================================================================== 14 SECURITE / SAUVEGARDE
s = nouvelle()
entete(s, "13  SÉCURITÉ ET SAUVEGARDE", "Moindre privilège et reprise après incident")
droits = [("Profil", "Peut", "Ne peut pas"),
          ("Guichetier", "Lire les vues, appeler sp_reserver / sp_payer / sp_annuler",
           "Lire paiement, voir l'e-mail, faire un UPDATE direct"),
          ("Gestionnaire", "Tout lire, programmer départs, lignes, bus", "Modifier une réservation"),
          ("Administrateur", "Tous les droits sur la base", "-")]
tbl = s.shapes.add_table(4, 3, Inches(0.6), Inches(1.65), Inches(7.4), Inches(2.6)).table
for i, ligne_ in enumerate(droits):
    for j, val in enumerate(ligne_):
        cel = tbl.cell(i, j)
        cel.text = val
        cel.fill.solid()
        cel.fill.fore_color.rgb = MARINE if i == 0 else (BLANC if i % 2 else RGBColor(0xEF, 0xEB, 0xE2))
        for par in cel.text_frame.paragraphs:
            for r in par.runs:
                r.font.size = Pt(12)
                r.font.name = TEXTE
                r.font.bold = i == 0 or j == 0
                r.font.color.rgb = BLANC if i == 0 else MARINE
tbl.columns[0].width = Inches(1.7)
tbl.columns[1].width = Inches(3.0)
tbl.columns[2].width = Inches(2.7)
tbl_shape = s.shapes[-1]
rv = texte(s, 0.6, 4.45, 7.4, 1.0, "REVOKE EXECUTE ON PROCEDURE sp_annuler → ERROR 1370 pour le guichetier ; "
                                   "GRANT lui rend le droit.", 12.5, GRIS)
sauv = [("4,7 s", "sauvegarde complète", "mysqldump --single-transaction"),
        ("0 écart", "après restauration", "13 tables comparées"),
        ("52 s", "RTO mesuré", "après un DELETE sans WHERE"),
        ("RPO", "= dernière sauvegarde", "→ journaux binaires en perspective")]
anim = []
for i, (n, l, d) in enumerate(sauv):
    y = 1.65 + i * 1.22
    c = boite(s, 8.4, y, 4.3, 1.1, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
    tn = texte(s, 8.6, y + 0.17, 1.7, 0.7, n, 22, ORANGE, gras=True, police=TITRE)
    tl = texte(s, 10.25, y + 0.15, 2.4, 0.9, [l, d], 11.5, MARINE)
    anim += [(c, "gauche"), (tn, "fondu"), (tl, "fondu")]
logos_bas(s)
pied(s)
transition(s, "push", "u")
animer(s, [[(tbl_shape, "fondu"), (rv, "fondu")], anim])
notes(s, "Le guichetier ne peut écrire qu'au travers des procédures (SQL SECURITY DEFINER). "
         "Sauvegarde et restauration mesurées par les scripts du dossier sauvegarde/.")

# =================================================================== 15 BILAN
s = nouvelle(sombre=True)
boite(s, 0, 0, 0.28, 7.5, ORANGE)
texte(s, 0.9, 0.5, 6, 0.4, "14  BILAN", 14, ORANGE, gras=True, police=TITRE)
t = texte(s, 0.9, 0.85, 11.5, 0.9, "Un siège, un billet : objectif tenu.", 36, BLANC, gras=True, police=TITRE)
r1 = texte(s, 0.9, 1.95, 5.8, 3.6,
           ["**Ce que nous avons démontré**",
            "· 0 siège vendu deux fois (contrôle R17), même sous 50 connexions",
            "· 50 ventes parallèles en 300 ms : le système reste fluide",
            "· 13 tables en 3FN, 18 requêtes, 4 procédures, 5 déclencheurs",
            "· Requêtes critiques jusqu'à 18 fois plus rapides"], 15, BLANC)
r2 = texte(s, 7.0, 1.95, 5.8, 3.6,
           ["**Limites et perspectives**",
            "· Guichets simulés par des sessions SQL",
            "· Restauration à un instant donné (mysqlbinlog) à tester",
            "· Liste d'attente servie automatiquement",
            "· Réplication primaire / réplica pour les tableaux de bord"], 15, BLANC)
merci = texte(s, 0.9, 5.6, 11.5, 0.8, "Merci de votre attention  ·  Place à la démonstration et à vos questions",
              22, ORANGE, gras=True, police=TITRE)
carte = boite(s, 9.1, 6.55, 3.7, 0.75, BLANC, MSO_SHAPE.ROUNDED_RECTANGLE)
s.shapes.add_picture("logos/logo_iugee.png", Inches(9.25), Inches(6.65), height=Inches(0.55))
s.shapes.add_picture("logos/logo_keyce.png", Inches(11.0), Inches(6.68), height=Inches(0.5))
NUM[0] += 1
transition(s, "fade")
animer(s, [[(t, "gauche")], [(r1, "fondu")], [(r2, "fondu")], [(merci, "bas")]])
notes(s, "Conclusion : rappeler la problématique, les deux barrières, les chiffres. Enchaîner sur la démonstration.")

prs.save("docs/Presentation_Projet8_Billetterie_LittoralExpress.pptx")
print(f"Présentation générée : {len(prs.slides)} diapositives")
