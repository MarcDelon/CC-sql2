"""
Génère le rapport du projet au format Word (docs/Rapport_Projet8_Billetterie_LittoralExpress.docx).
La conversion en PDF et la mise à jour du sommaire sont faites par docs/sources/convertir_pdf.ps1.

    python docs/sources/generer_rapport.py
"""
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

NOIR = RGBColor(0, 0, 0)
doc = Document()

# ------------------------------------------------------------------ mise en page
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.5)
sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.2)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(12)
st.font.color.rgb = NOIR
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15

for niveau, taille in ((1, 16), (2, 13.5), (3, 12)):
    h = doc.styles[f"Heading {niveau}"]
    h.font.name = "Times New Roman"
    h.element.rPr.rFonts.set(qn("w:asciiTheme"), "") if False else None
    rpr = h.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), "Times New Roman")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    h.font.size = Pt(taille)
    h.font.bold = True
    h.font.italic = False
    h.font.color.rgb = NOIR
    h.paragraph_format.space_before = Pt(18 if niveau == 1 else 12)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True


def champ(paragraphe, code):
    """Insère un champ Word (PAGE, TOC...)."""
    r = paragraphe.add_run()
    debut = OxmlElement("w:fldChar"); debut.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = code
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t"); txt.text = "(sommaire : clic droit > Mettre à jour le champ)"
    fin = OxmlElement("w:fldChar"); fin.set(qn("w:fldCharType"), "end")
    for e in (debut, instr, sep, txt, fin):
        r._r.append(e)


def p(texte="", gras=False, italique=False, align=None, taille=None, apres=None):
    par = doc.add_paragraph()
    par.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    # gestion simple du gras avec **...**
    morceaux = texte.split("**")
    for i, m in enumerate(morceaux):
        if not m:
            continue
        r = par.add_run(m)
        r.bold = gras or (i % 2 == 1)
        r.italic = italique
        if taille:
            r.font.size = Pt(taille)
    if apres is not None:
        par.paragraph_format.space_after = Pt(apres)
    return par


def puces(liste, style="List Bullet"):
    for t in liste:
        par = doc.add_paragraph(style=style)
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        morceaux = t.split("**")
        for i, m in enumerate(morceaux):
            if m:
                r = par.add_run(m)
                r.bold = i % 2 == 1
        par.paragraph_format.space_after = Pt(2)


def bordures(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for cote in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{cote}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "000000")
        b.append(e)
    tblPr.append(b)


def tableau(lignes, largeurs=None, taille=10, entete=True):
    t = doc.add_table(rows=len(lignes), cols=len(lignes[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordures(t)
    for i, ligne in enumerate(lignes):
        for j, val in enumerate(ligne):
            c = t.cell(i, j)
            c.text = ""
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.0
            r = par.add_run(str(val))
            r.font.size = Pt(taille)
            r.bold = entete and i == 0
            if largeurs:
                c.width = Cm(largeurs[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code(texte, taille=8.5):
    t = doc.add_table(rows=1, cols=1)
    bordures(t)
    c = t.cell(0, 0)
    c.text = ""
    lignes = texte.strip("\n").split("\n")
    par = c.paragraphs[0]
    par.paragraph_format.space_after = Pt(0)
    par.paragraph_format.line_spacing = 1.0
    for k, l in enumerate(lignes):
        r = par.add_run(l)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(taille)
        if k < len(lignes) - 1:
            r.add_break()
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


NUM_FIG = [0]


def figure(chemin, largeur_cm, legende):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(chemin, width=Cm(largeur_cm))
    NUM_FIG[0] += 1
    lg = p(f"Figure {NUM_FIG[0]} - {legende}", italique=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=10)
    lg.paragraph_format.space_after = Pt(10)


def saut():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# =================================================================== PAGE DE GARDE
t = doc.add_table(rows=1, cols=2)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
c1, c2 = t.cell(0, 0), t.cell(0, 1)
c1.paragraphs[0].add_run().add_picture("logos/logo_iugee.png", width=Cm(5.2))
c2.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
c2.paragraphs[0].add_run().add_picture("logos/logo_keyce.png", width=Cm(6.0))

p("", apres=30)
p("KEYCE INFORMATIQUE ET INTELLIGENCE ARTIFICIELLE - IUGEE", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=12)
p("Campus de Douala-Bonapriso", align=WD_ALIGN_PARAGRAPH.CENTER, apres=30)
p("Base de données relationnelles, langage SQL et structure de données II",
  italique=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=13, apres=40)
p("RAPPORT DE PROJET", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=20, apres=6)
p("Projet 8 - Billetterie de transport interurbain :", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=15, apres=2)
p("empêcher la vente d'un même siège deux fois", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=15, apres=50)

p("Présenté par :", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, apres=4)
for nom in ("NZENANG TCHOUANTCHEU Marc Delon", "YOUP YOUP Soter Auton", "NYEMECK Charles Stéphane"):
    p(nom, align=WD_ALIGN_PARAGRAPH.CENTER, apres=2)
p("", apres=24)
p("Sous la direction de :", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, apres=4)
p("M. TOBOU Patrick", align=WD_ALIGN_PARAGRAPH.CENTER, apres=60)
p("Année académique 2026 - 2027", align=WD_ALIGN_PARAGRAPH.CENTER)
saut()

# =================================================================== RESUME
doc.add_heading("Résumé", level=1)
p("La compagnie fictive LittoralExpress vend des billets de bus entre Douala, Yaoundé, Bafoussam, Kribi et huit "
  "autres villes, à la fois dans ses agences, dans des points relais et sur Internet. Comme ces canaux vendent en "
  "même temps, il arrive que deux voyageurs reçoivent un billet pour le même siège du même départ. Notre travail "
  "consistait à concevoir la base de données qui rend cette situation impossible, sans pour autant ralentir les "
  "ventes.")
p("Nous avons construit sous MySQL 8.0 une base de 13 tables normalisée en troisième forme normale, alimentée par "
  "un script reproductible (environ 94 000 réservations, 85 000 paiements et 2 700 départs). L'unicité d'un siège "
  "par départ est garantie à deux niveaux : par le schéma, grâce à une contrainte UNIQUE posée sur une colonne "
  "calculée qui ne compte que les réservations actives, et par les transactions, grâce à un verrou exclusif "
  "(SELECT ... FOR UPDATE) posé dans la procédure de réservation.")
p("Les tests le confirment : sur 50 connexions qui tentent d'acheter le même siège au même instant, une seule "
  "réussit et les 49 autres reçoivent un refus propre ; 50 clients qui réservent 50 sièges différents sont tous "
  "servis en environ 300 ms. Nous avons aussi reproduit un interblocage, comparé trois niveaux d'isolation, "
  "optimisé cinq requêtes à l'aide d'EXPLAIN (jusqu'à 18 fois plus rapides) et testé la sauvegarde et la "
  "restauration de la base (sauvegarde en 5 s, restauration vérifiée en moins d'une minute).")
p("**Mots-clés :** MySQL, InnoDB, transactions, ACID, verrouillage, niveaux d'isolation, interblocage, "
  "normalisation, index B+, EXPLAIN.")
saut()

# =================================================================== SOMMAIRE
doc.add_heading("Sommaire", level=1)
champ(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
saut()

# =================================================================== 1. INTRODUCTION
doc.add_heading("1. Introduction et contexte", level=1)
p("Le transport interurbain par bus est le moyen de déplacement le plus utilisé entre les grandes villes du "
  "Cameroun. Les compagnies vendent leurs billets au guichet de leurs agences, mais de plus en plus aussi par "
  "téléphone, par des boutiques partenaires et en ligne, avec un paiement par Orange Money ou MTN Mobile Money.")
p("LittoralExpress est une compagnie fictive qui nous sert de terrain d'étude. Elle exploite une flotte de 100 bus "
  "de 30 à 70 places et dessert 12 villes : Douala, Yaoundé, Bafoussam, Kribi, Limbé, Buea, Edéa, Nkongsamba, "
  "Dschang, Bamenda, Ebolowa et Bertoua, soit 132 lignes si l'on compte chaque sens. Elle vend ses billets par "
  "trois canaux :")
puces(["12 agences en propre, une par ville ;",
       "88 points relais (boutiques partenaires) ;",
       "un site de vente en ligne qui fonctionne 24 heures sur 24."])
p("Chaque jour, une douzaine de départs sont programmés. Un client réserve un siège précis, dispose de 15 minutes "
  "pour payer, puis peut annuler son billet et se faire rembourser selon des règles fixées par la compagnie.")
p("Ce rapport suit le plan demandé dans le sujet : après la problématique et l'analyse des besoins, nous présentons "
  "la conception (MCD, MLD, normalisation), l'implémentation sous MySQL, les requêtes d'exploitation, "
  "l'optimisation, la sauvegarde et la sécurité, puis un bilan critique. Toutes les données sont fictives : aucun "
  "nom, numéro de téléphone ou adresse ne correspond à une personne réelle.")

# =================================================================== 2. PROBLEMATIQUE
doc.add_heading("2. Problématique et objectifs", level=1)
doc.add_heading("2.1 Énoncé du problème", level=2)
p("Aujourd'hui, la compagnie constate deux difficultés. D'abord, il arrive que deux voyageurs se présentent à "
  "l'embarquement avec un billet pour le même siège : le guichet de Douala et le site web ont vendu ce siège à "
  "quelques secondes d'intervalle. Ensuite, les annulations et les remboursements sont gérés à la main, ce qui "
  "provoque des erreurs et des réclamations. La question posée par le sujet est la suivante :")
p("**Comment empêcher la vente simultanée d'un même siège par plusieurs guichets ou canaux, tout en conservant un "
  "système fluide capable de traiter de nombreuses réservations en parallèle ?**", italique=True)
p("Les deux exigences tirent en sens opposés. Pour être sûr de ne jamais vendre deux fois, on pourrait traiter les "
  "ventes une par une, mais tout le monde attendrait. Pour être rapide, on pourrait laisser chaque guichet travailler "
  "sans contrôle, mais les doubles ventes reviendraient. Tout l'enjeu est de verrouiller **juste ce qu'il faut**.")

doc.add_heading("2.2 Questions auxquelles le projet répond", level=2)
puces(["Comment le schéma lui-même peut-il interdire deux réservations actives sur un même siège d'un même départ, "
       "tout en permettant de revendre un siège annulé ?",
       "Quel mécanisme transactionnel (verrou, niveau d'isolation) faut-il utiliser, et que se passe-t-il quand deux "
       "sessions se disputent le même siège ?",
       "Comment provoquer, expliquer et éviter un interblocage ?",
       "Le système reste-t-il rapide avec des dizaines de connexions simultanées et un historique de près de "
       "100 000 réservations ?"])

doc.add_heading("2.3 Objectifs mesurables", level=2)
tableau([["Objectif", "Indicateur", "Résultat visé"],
         ["Aucune double vente", "Requête de contrôle R17 (doublons actifs)", "0 ligne"],
         ["Refus propre en cas de conflit", "Test de charge, 50 connexions sur un siège", "1 réussite, 49 refus"],
         ["Fluidité", "50 réservations de sièges différents en parallèle", "100 % réussies, < 1 s"],
         ["Performance", "Temps des requêtes critiques avant/après index", "Gain mesuré avec EXPLAIN"],
         ["Continuité", "Sauvegarde puis restauration complète", "0 écart, durée mesurée"]],
        [5, 6.5, 4.5])

doc.add_heading("2.4 Périmètre", level=2)
p("**Dans le périmètre :** les agences et points de vente, les villes et les lignes, les bus et leurs sièges, les "
  "départs, les clients, les réservations, les paiements, les annulations, les remboursements, la liste d'attente "
  "des départs complets et le journal d'audit.")
p("**Hors périmètre :** l'application de vente elle-même (interface web ou mobile), la connexion réelle aux "
  "opérateurs de paiement, la gestion du personnel et des chauffeurs, la maintenance des bus et la comptabilité. "
  "Le sujet nous demande uniquement la base de données ; les « applications » sont simulées par des sessions SQL.")

# =================================================================== 3. ANALYSE DES BESOINS
doc.add_heading("3. Analyse des besoins", level=1)
doc.add_heading("3.1 Acteurs", level=2)
tableau([["Acteur", "Rôle vis-à-vis de la base"],
         ["Guichetier (agence ou relais)", "Consulte les places libres, réserve, encaisse, annule à la demande du client"],
         ["Client en ligne", "Mêmes opérations par le site web (canal EN_LIGNE)"],
         ["Gestionnaire d'exploitation", "Programme les départs, affecte les bus, suit le remplissage et le chiffre d'affaires"],
         ["Administrateur de la base", "Gère les droits, les sauvegardes et les performances"],
         ["Planificateur MySQL (automate)", "Expire chaque minute les réservations non payées"]],
        [5.5, 10.5])

doc.add_heading("3.2 Règles de gestion", level=2)
p("Les règles de gestion ont été écrites avec la compagnie (fictive) puis traduites, chacune, en un mécanisme de la "
  "base. Le tableau indique où chaque règle est appliquée.")
tableau([["N°", "Règle de gestion", "Traduction dans la base"],
         ["RG1", "Un siège ne peut avoir qu'une seule réservation active (en attente ou confirmée) par départ.",
          "UNIQUE (id_depart, siege_actif) + verrou FOR UPDATE"],
         ["RG2", "Le siège réservé doit appartenir au bus affecté au départ.", "Déclencheur avant insertion"],
         ["RG3", "On ne réserve que sur un départ programmé qui n'est pas encore parti.", "Déclencheur + procédure"],
         ["RG4", "Une réservation non payée expire au bout de 15 minutes et libère le siège.",
          "Procédure + événement planifié"],
         ["RG5", "Le montant payé est égal au prix du billet ; un seul paiement par réservation.",
          "Déclencheur + UNIQUE"],
         ["RG6", "Une réservation ne se supprime jamais : elle s'annule (traçabilité).", "Déclencheur avant suppression"],
         ["RG7", "Remboursement de 90 % si l'annulation a lieu 24 h ou plus avant le départ, 50 % sinon, rien si le "
                 "billet n'était pas payé.", "Procédure sp_annuler"],
         ["RG8", "Tout changement de statut d'une réservation est enregistré (qui, quand, quoi).",
          "Déclencheurs d'audit"],
         ["RG9", "Un client ne s'inscrit qu'une fois sur la liste d'attente d'un départ.", "Clé primaire composée"],
         ["RG10", "Un bus ne peut pas avoir deux départs à la même date et heure.", "UNIQUE (id_bus, date_heure_depart)"],
         ["RG11", "Une ligne relie deux villes différentes ; prix, distance et durée sont positifs.", "CHECK"]],
        [1.3, 9.2, 5.5], taille=9.5)

doc.add_heading("3.3 Volumétrie", level=2)
p("Le jeu de données est produit par le script 02_donnees.sql. Il couvre 180 jours passés et 45 jours à venir, "
  "calculés à partir du jour du chargement : la base contient donc toujours des départs futurs, quel que soit le jour "
  "de la démonstration. Les volumes ci-dessous correspondent au chargement du 12 décembre 2026.")
tableau([["Table", "Lignes", "Table", "Lignes"],
         ["ville (paramétrage)", "12", "depart", "2 700"],
         ["ligne", "132", "reservation", "≈ 94 000"],
         ["agence", "101", "paiement", "≈ 85 000"],
         ["client", "600", "annulation", "≈ 8 300"],
         ["bus", "100", "remboursement", "≈ 5 800"],
         ["siege", "5 000", "liste_attente", "739"],
         ["journal_audit", "≈ 6 400", "", ""]], [4, 3, 4, 3])
p("Toutes les tables dépassent les 100 lignes exigées, sauf ville, qui est une table de paramétrage (12 villes "
  "desservies). Le chargement complet prend environ 25 secondes.")

doc.add_heading("3.4 Contraintes", level=2)
puces(["**Concurrence :** plusieurs canaux écrivent en même temps sur les mêmes départs, surtout en période de fêtes.",
       "**Coupures de courant :** une vente interrompue ne doit jamais laisser la base dans un état incohérent "
       "(réservation sans paiement confirmée, remboursement sans annulation...).",
       "**Budget limité :** logiciel libre et gratuit, fonctionnant sur un serveur modeste.",
       "**Données personnelles :** un guichetier n'a pas besoin de voir l'e-mail ou la date de naissance d'un client."])

# =================================================================== 4. CONCEPTION
doc.add_heading("4. Conception", level=1)
doc.add_heading("4.1 Des dépendances fonctionnelles au MCD", level=2)
p("Conformément au cours, nous sommes partis de la liste des propriétés, puis nous avons écrit les dépendances "
  "fonctionnelles (DF) qui les relient. Une DF a → b signifie qu'une valeur de a donne toujours une seule valeur "
  "de b. Nous n'avons gardé que les DF directes et élémentaires (couverture minimale) :")
code("""id_agence        -> nom_agence, type_point, telephone, date_ouverture, code_ville
code_ville       -> nom_ville, region
id_ligne         -> code_ligne, distance_km, duree_minutes, prix_base, ville_depart, ville_arrivee
id_bus           -> immatriculation, marque, date_mise_service, etat
id_siege         -> numero_siege, id_bus
id_depart        -> date_heure_depart, statut, id_ligne, id_bus
id_client        -> nom, prenom, telephone, email, date_naissance, date_inscription
id_reservation   -> date_reservation, prix, statut, id_depart, id_siege, id_client, id_agence
id_paiement      -> montant, mode_paiement, reference, date_paiement, id_reservation
id_annulation    -> date_annulation, motif, initiateur, id_reservation
id_remboursement -> montant, date_remboursement, statut, id_annulation
id_depart + id_client -> date_demande, statut_attente        (DF à source composée)""")
p("Quelques DF ont été volontairement écartées parce qu'elles sont transitives. Par exemple, id_reservation → "
  "id_depart et id_depart → id_bus donnent id_reservation → id_bus : cette DF se déduit des deux autres et ne doit "
  "pas apparaître dans le graphe. De même, id_agence → code_ville → region montre que la région ne doit pas être "
  "stockée dans l'agence. Nous avons aussi vérifié que certaines DF « intuitives » sont fausses : nom → telephone "
  "est fausse (notre jeu de données contient d'ailleurs plusieurs homonymes), et numero_siege → id_bus aussi "
  "(chaque bus a un siège n° 1).")
p("Le passage au MCD applique les quatre règles du cours : chaque identifiant devient une entité qui regroupe les "
  "propriétés qui en dépendent ; une DF entre deux identifiants devient une association binaire de cardinalités "
  "(1,1) - (0,n) ; les propriétés qui dépendent de plusieurs identifiants sont portées par une association. C'est le "
  "cas de date_demande et statut, qui dépendent à la fois du départ et du client : ils sont portés par "
  "l'association ATTENDRE.")

doc.add_heading("4.2 Modèle conceptuel de données (MCD)", level=2)
p("Le MCD complet est présenté en pleine page à la page suivante (orientation paysage, pour rester lisible). Il "
  "comporte 11 entités et 14 associations, dont une association porteuse de propriétés (ATTENDRE).")
from docx.enum.section import WD_ORIENT
sp = doc.add_section(WD_SECTION.NEW_PAGE)
sp.orientation = WD_ORIENT.LANDSCAPE
sp.page_width, sp.page_height = Cm(29.7), Cm(21.0)
sp.left_margin = sp.right_margin = Cm(1.5)
sp.top_margin, sp.bottom_margin = Cm(1.6), Cm(1.4)
figure("docs/images/mcd_nb.png", 22.5, "MCD de la billetterie LittoralExpress (formalisme Merise)")
sn = doc.add_section(WD_SECTION.NEW_PAGE)
sn.orientation = WD_ORIENT.PORTRAIT
sn.page_width, sn.page_height = Cm(21.0), Cm(29.7)
sn.left_margin = sn.right_margin = Cm(2.5)
sn.top_margin, sn.bottom_margin = Cm(2.3), Cm(2.2)
p("Lecture de quelques cardinalités :")
puces(["**RESERVATION (1,1) - CONCERNER - (0,n) DEPART :** une réservation concerne exactement un départ ; un départ "
       "peut n'avoir aucune réservation ou en avoir plusieurs.",
       "**BUS (1,n) - COMPORTER - (1,1) SIEGE :** un bus a au moins un siège ; un siège appartient à un seul bus.",
       "**RESERVATION (0,1) - REGLER - (1,1) PAIEMENT :** une réservation a au plus un paiement (elle peut expirer "
       "sans être payée) ; un paiement règle une seule réservation.",
       "**VILLE (0,n) - PARTIR_DE / ARRIVER_A - (1,1) LIGNE :** deux associations distinctes entre les mêmes entités, "
       "car une ligne a une ville de départ et une ville d'arrivée."])
p("La table journal_audit n'apparaît pas dans le MCD : c'est une table technique remplie uniquement par les "
  "déclencheurs, elle ne décrit pas une donnée du métier.")

doc.add_heading("4.3 Modèle logique de données (MLD)", level=2)
p("Le MLD est obtenu par les règles de passage habituelles : chaque entité devient une table ; une association "
  "(1,1) - (0,n) disparaît et l'identifiant du côté (0,n) devient clé étrangère (#) du côté (1,1) ; l'association "
  "ATTENDRE, de type (0,n) - (0,n), devient une table dont la clé primaire est la concaténation des deux "
  "identifiants. Les clés primaires sont soulignées dans le MCD et notées en premier ci-dessous.")
code("""VILLE         (code_ville, nom_ville, region)
AGENCE        (id_agence, nom_agence, type_point, telephone, date_ouverture, #code_ville)
LIGNE         (id_ligne, code_ligne, distance_km, duree_minutes, prix_base,
               #ville_depart, #ville_arrivee)
BUS           (id_bus, immatriculation, marque, date_mise_service, etat)
SIEGE         (id_siege, numero_siege, #id_bus)
DEPART        (id_depart, date_heure_depart, statut, #id_ligne, #id_bus)
CLIENT        (id_client, nom, prenom, telephone, email, date_naissance, date_inscription)
RESERVATION   (id_reservation, date_reservation, prix, statut, siege_actif*,
               #id_depart, #id_siege, #id_client, #id_agence)
PAIEMENT      (id_paiement, montant, mode_paiement, reference, date_paiement, #id_reservation)
ANNULATION    (id_annulation, date_annulation, motif, initiateur, #id_reservation)
REMBOURSEMENT (id_remboursement, montant, date_remboursement, statut, #id_annulation)
LISTE_ATTENTE (#id_depart, #id_client, date_demande, statut)
JOURNAL_AUDIT (id_audit, table_cible, operation, id_enregistrement,
               ancienne_valeur, nouvelle_valeur, utilisateur, date_operation)

* siege_actif : colonne calculée (voir 5.4), elle n'est pas saisie.""", taille=8.5)
p("Les associations (0,1) - (1,1) (REGLER, ANNULER, DONNER_LIEU) produisent une clé étrangère munie d'une "
  "contrainte UNIQUE : c'est ce qui traduit le « au plus un » dans le modèle physique.")

doc.add_heading("4.4 Démonstration de la normalisation", level=2)
p("Pour montrer l'intérêt de la normalisation, partons du « fichier » que tiendrait un guichet sans base de données : "
  "une ligne par billet vendu.")
code("""BILLET (num_billet, client, telephones, ligne, ville_depart, ville_arrivee, prix_ligne,
        date_depart, immatriculation, marque_bus, num_siege, montant_paye, modes_paiement)""")
p("**Première forme normale (1FN).** La colonne telephones contient parfois deux numéros (« 6xx..., 6yy... ») et "
  "modes_paiement peut contenir « Orange Money, espèces » : ces attributs ne sont pas atomiques. On garde un seul "
  "téléphone par client (identifiant de contact) et un seul paiement par billet, enregistré dans sa propre table. "
  "Le client, avec son nom et son prénom séparés, devient une entité.")
p("**Deuxième forme normale (2FN).** Si l'on identifie une vente par la clé composée (date_depart, "
  "immatriculation, num_siege), alors marque_bus ne dépend que d'immatriculation, c'est-à-dire d'une partie de la "
  "clé : c'est une dépendance partielle. On sort la marque dans la table BUS. Dans notre schéma final, la seule table "
  "à clé composée est LISTE_ATTENTE, et ses deux attributs (date_demande, statut) dépendent bien du couple "
  "(départ, client) : un client peut être en attente sur plusieurs départs, et un départ a plusieurs clients en "
  "attente.")
p("**Troisième forme normale (3FN).** Dans BILLET, num_billet → ligne → ville_depart, ville_arrivee, prix_ligne : "
  "ces attributs dépendent de la clé par l'intermédiaire d'un attribut non clé. C'est une dépendance transitive, "
  "source d'anomalies : si le prix de la ligne Douala-Yaoundé change, il faudrait modifier des milliers de billets. "
  "On crée donc LIGNE, puis DEPART (qui relie une ligne, un bus et une date), et le billet ne garde que des clés "
  "étrangères. Le même raisonnement sépare VILLE de AGENCE (agence → ville → région).")
p("Nous avons ensuite vérifié chaque table du MLD avec les trois questions du cours : attributs simples et "
  "monovalués ? dépendance de toute la clé ? dépendance directe de la clé ? La réponse est oui pour les 13 tables.")

doc.add_heading("4.5 Deux choix discutables, assumés", level=2)
p("**Le prix dans RESERVATION.** On pourrait croire à une dépendance transitive (réservation → départ → ligne → "
  "prix). En réalité, le prix d'une réservation est le prix **payé le jour de la vente**, alors que prix_base est le "
  "tarif actuel de la ligne, qui peut changer. Les deux informations sont différentes : il n'y a pas de redondance. "
  "De la même manière, paiement.montant est le montant réellement encaissé ; le déclencheur RG5 vérifie qu'il est "
  "égal au prix.")
p("**Pas de colonne « capacité » dans BUS.** La capacité d'un bus se déduit du nombre de ses sièges. La stocker "
  "aurait été une dénormalisation : il aurait fallu la tenir à jour à chaque ajout de siège. Nous la calculons avec "
  "la vue v_capacite_bus. Le prix à payer est une jointure supplémentaire dans les requêtes de remplissage, ce qui "
  "reste négligeable (moins de 1 ms).")

doc.add_heading("4.6 Dictionnaire de données", level=2)
p("Le dictionnaire ci-dessous décrit les tables principales. Les abréviations sont : PK clé primaire, FK clé "
  "étrangère, UQ unique, NN non nul, CK contrainte CHECK, DF valeur par défaut.")
DICO = [
    ("RESERVATION", [
        ["id_reservation", "INT", "PK, auto-incrément", "Numéro du billet"],
        ["id_depart", "INT", "FK depart, NN", "Départ réservé"],
        ["id_siege", "INT", "FK siege, NN", "Siège réservé"],
        ["id_client", "INT", "FK client, NN", "Voyageur"],
        ["id_agence", "INT", "FK agence, NN", "Point de vente"],
        ["date_reservation", "DATETIME", "NN, DF maintenant", "Moment de la réservation"],
        ["prix", "DECIMAL(8,0)", "NN, CK > 0", "Prix en FCFA au jour de la vente"],
        ["statut", "ENUM", "NN, DF EN_ATTENTE", "EN_ATTENTE, CONFIRMEE, ANNULEE, EXPIREE"],
        ["siege_actif", "INT calculée", "UQ avec id_depart", "id_siege si active, sinon NULL"]]),
    ("DEPART", [
        ["id_depart", "INT", "PK", "Identifiant du voyage"],
        ["id_ligne", "INT", "FK ligne, NN", "Ligne desservie"],
        ["id_bus", "INT", "FK bus, NN", "Bus affecté"],
        ["date_heure_depart", "DATETIME", "NN, UQ avec id_bus", "Date et heure de départ"],
        ["statut", "ENUM", "NN, DF PROGRAMME", "PROGRAMME, EFFECTUE, ANNULE"]]),
    ("CLIENT", [
        ["id_client", "INT", "PK", "Identifiant du client"],
        ["nom / prenom", "VARCHAR(50)", "NN", "Identité (fictive)"],
        ["telephone", "VARCHAR(13)", "NN, UQ, CK format", "+2376 suivi de 8 chiffres"],
        ["email", "VARCHAR(100)", "UQ, CK format", "Facultatif"],
        ["date_naissance", "DATE", "", "Facultative"],
        ["date_inscription", "DATETIME", "NN, DF maintenant", "Création du compte"]]),
    ("LIGNE", [
        ["id_ligne", "INT", "PK", "Identifiant"],
        ["code_ligne", "VARCHAR(7)", "NN, UQ", "Ex. DLA-YDE"],
        ["ville_depart / ville_arrivee", "CHAR(3)", "FK ville, NN, CK différentes", "Extrémités de la ligne"],
        ["distance_km / duree_minutes", "SMALLINT", "NN, CK > 0", "Distance et durée"],
        ["prix_base", "DECIMAL(8,0)", "NN, CK ≥ 500", "Tarif actuel en FCFA"]]),
    ("PAIEMENT", [
        ["id_paiement", "INT", "PK", "Identifiant"],
        ["id_reservation", "INT", "FK, NN, UQ", "Un paiement par réservation"],
        ["montant", "DECIMAL(8,0)", "NN, CK > 0", "Montant encaissé"],
        ["mode_paiement", "ENUM", "NN", "ESPECES, ORANGE_MONEY, MTN_MOMO, CARTE"],
        ["reference", "VARCHAR(20)", "NN, UQ", "Référence de transaction"],
        ["date_paiement", "DATETIME", "NN, DF maintenant", "Moment du paiement"]]),
]
for nom, lignes in DICO:
    p(f"Table {nom}", gras=True, apres=2, align=WD_ALIGN_PARAGRAPH.LEFT)
    tableau([["Colonne", "Type", "Contraintes", "Description"]] + lignes, [4.2, 2.8, 4.2, 4.8], taille=9)
DICO2 = [
    ("VILLE (paramétrage)", [
        ["code_ville", "CHAR(3)", "PK, CK majuscules", "Code de la ville (DLA, YDE...)"],
        ["nom_ville", "VARCHAR(50)", "NN, UQ", "Nom de la ville"],
        ["region", "VARCHAR(30)", "NN", "Région administrative"]]),
    ("AGENCE", [
        ["id_agence", "INT", "PK", "Identifiant du point de vente"],
        ["nom_agence", "VARCHAR(80)", "NN, UQ", "Nom affiché"],
        ["type_point", "ENUM", "NN, DF AGENCE", "AGENCE, RELAIS, EN_LIGNE"],
        ["code_ville", "CHAR(3)", "FK ville, NN", "Ville d'implantation"],
        ["telephone", "VARCHAR(13)", "NN, UQ", "Contact du point de vente"],
        ["date_ouverture", "DATE", "NN, DF aujourd'hui", "Date d'ouverture"]]),
    ("BUS", [
        ["id_bus", "INT", "PK", "Identifiant du véhicule"],
        ["immatriculation", "VARCHAR(12)", "NN, UQ", "Plaque (ex. LT-012-HD)"],
        ["marque", "VARCHAR(30)", "NN", "Constructeur"],
        ["date_mise_service", "DATE", "NN", "Entrée dans la flotte"],
        ["etat", "ENUM", "NN, DF EN_SERVICE", "EN_SERVICE, EN_MAINTENANCE, REFORME"]]),
    ("SIEGE", [
        ["id_siege", "INT", "PK", "Identifiant du siège"],
        ["id_bus", "INT", "FK bus, NN, UQ avec numero", "Bus auquel appartient le siège"],
        ["numero_siege", "TINYINT", "NN, CK 1 à 70", "Numéro affiché dans le bus"]]),
    ("ANNULATION", [
        ["id_annulation", "INT", "PK", "Identifiant"],
        ["id_reservation", "INT", "FK, NN, UQ", "Réservation annulée (une seule fois)"],
        ["date_annulation", "DATETIME", "NN, DF maintenant", "Moment de l'annulation"],
        ["motif", "VARCHAR(150)", "NN", "Raison donnée par le client"],
        ["initiateur", "ENUM", "NN, DF CLIENT", "CLIENT ou COMPAGNIE"]]),
    ("REMBOURSEMENT", [
        ["id_remboursement", "INT", "PK", "Identifiant"],
        ["id_annulation", "INT", "FK, NN, UQ", "Annulation à l'origine"],
        ["montant", "DECIMAL(8,0)", "NN, CK ≥ 0", "Montant rendu (RG7)"],
        ["date_remboursement", "DATETIME", "NN, DF maintenant", "Date du versement"],
        ["statut", "ENUM", "NN, DF EN_COURS", "EN_COURS, EFFECTUE"]]),
    ("LISTE_ATTENTE", [
        ["id_depart", "INT", "PK, FK depart", "Départ complet demandé"],
        ["id_client", "INT", "PK, FK client", "Client en attente"],
        ["date_demande", "DATETIME", "NN, DF maintenant", "Ordre d'arrivée"],
        ["statut", "ENUM", "NN, DF EN_ATTENTE", "EN_ATTENTE, SERVIE, ABANDONNEE"]]),
    ("JOURNAL_AUDIT (technique)", [
        ["id_audit", "BIGINT", "PK", "Numéro d'ordre"],
        ["table_cible / operation", "VARCHAR / ENUM", "NN", "Table et type d'opération"],
        ["id_enregistrement", "INT", "NN", "Ligne concernée"],
        ["ancienne_valeur / nouvelle_valeur", "VARCHAR(100)", "", "Avant / après (ex. statut)"],
        ["utilisateur", "VARCHAR(100)", "NN", "Compte MySQL (CURRENT_USER)"],
        ["date_operation", "DATETIME", "NN, DF maintenant", "Horodatage"]]),
]
for nom, lignes in DICO2:
    p(f"Table {nom}", gras=True, apres=2, align=WD_ALIGN_PARAGRAPH.LEFT)
    tableau([["Colonne", "Type", "Contraintes", "Description"]] + lignes, [4.2, 2.8, 4.2, 4.8], taille=9)

# =================================================================== 5. IMPLEMENTATION
doc.add_heading("5. Implémentation", level=1)
doc.add_heading("5.1 Choix du SGBD : MySQL 8.0", level=2)
p("Le sujet laissait le choix entre PostgreSQL, MySQL et SQL Server. Nous avons retenu MySQL 8.0 avec le moteur "
  "InnoDB pour quatre raisons :")
puces(["InnoDB gère les transactions ACID, le verrouillage au niveau de la ligne, SELECT ... FOR UPDATE, les quatre "
       "niveaux d'isolation et la détection automatique des interblocages, c'est-à-dire tout ce dont le projet 8 a "
       "besoin ;",
       "MySQL 8.0 accepte les contraintes CHECK, les colonnes calculées, les CTE, les fonctions de fenêtrage et "
       "EXPLAIN ANALYZE, utilisés dans ce projet ;",
       "il est gratuit et c'est le SGBD que nous utilisons déjà en cours (Laragon, HeidiSQL) ;",
       "son planificateur d'événements permet d'expirer les réservations sans programme externe."])
p("Pour que tous les membres du groupe et le jury travaillent sur exactement la même version, le serveur est lancé "
  "dans un conteneur Docker (fichier docker-compose.yml, image officielle mysql:8.0).")

doc.add_heading("5.2 Organisation des scripts", level=2)
tableau([["Script", "Contenu", "Durée"],
         ["01_schema.sql", "Base, 13 tables, 70 contraintes nommées", "< 15 s"],
         ["02_donnees.sql", "Génération reproductible (CTE récursives + CRC32)", "≈ 25 s"],
         ["03_vues.sql", "6 vues", "< 1 s"],
         ["04_procedures_triggers.sql", "5 déclencheurs, 4 procédures, 1 événement", "≈ 3 s"],
         ["05_securite.sql", "3 rôles, 3 utilisateurs, GRANT", "≈ 1 s"],
         ["06 à 08", "Requêtes, transactions, optimisation (démonstration)", ""]], [4.6, 8.4, 2.5])
p("Le script installer.sh exécute les cinq premiers fichiers dans l'ordre et s'arrête à la première erreur. Le jeu de "
  "données n'utilise aucune fonction aléatoire : la fonction CRC32 appliquée à un texte donne toujours le même "
  "nombre, ce qui permet de « tirer » un client, un statut ou un taux de remplissage de façon reproductible. Deux "
  "chargements le même jour produisent donc exactement les mêmes données.")

p("Voici, par exemple, la génération des réservations : pour chaque couple (départ, siège du bus), un calcul CRC32 "
  "décide si le siège est vendu, à qui, par quel canal et avec quel statut. Comme chaque couple n'est produit "
  "qu'une fois, le jeu de données respecte la règle RG1 par construction.")
code("""INSERT INTO reservation (id_reservation, id_depart, id_siege, id_client, id_agence,
                         date_reservation, prix, statut)
SELECT ROW_NUMBER() OVER (ORDER BY x.date_reservation, x.id_depart, x.id_siege), ...
FROM ( SELECT d.id_depart, s.id_siege, l.prix_base,
              1 + MOD(CRC32(CONCAT('c', d.id_depart, '-', s.numero_siege)), 600) AS id_client,
              MOD(CRC32(CONCAT('s', d.id_depart, '-', s.numero_siege)), 100)     AS b_statut,
              ...                                                                  AS taux
       FROM depart d JOIN ligne l ON l.id_ligne = d.id_ligne
                     JOIN siege s ON s.id_bus = d.id_bus ) AS x
WHERE MOD(CRC32(CONCAT('r', x.id_depart, '-', x.id_siege)), 100) < x.taux;""", taille=8)
p("Le taux de remplissage varie de 55 à 95 % pour les départs passés et décroît pour les départs lointains ; un "
  "départ futur sur 25 est complet, ce qui alimente la liste d'attente. 84 % des billets sont confirmés, 9 % "
  "annulés et 7 % expirent faute de paiement, des proportions plausibles pour une compagnie de ce type.")

doc.add_heading("5.3 Les vues", level=2)
p("Six vues simplifient les requêtes fréquentes et servent de support aux droits d'accès : on peut autoriser un "
  "profil à lire une vue sans lui donner accès aux tables sous-jacentes.")
tableau([["Vue", "Contenu", "Utilisateur"],
         ["v_capacite_bus", "Nombre de sièges de chaque bus (COUNT)", "Tous"],
         ["v_places_disponibles", "Places vendues et libres de chaque départ programmé", "Guichet"],
         ["v_sieges_libres", "Liste des sièges libres par départ (NOT EXISTS)", "Guichet"],
         ["v_billet", "Billet lisible : client, ligne, date, siège, bus, agence", "Guichet"],
         ["v_taux_remplissage_ligne", "Taux de remplissage des départs effectués", "Gestionnaire"],
         ["v_ca_par_ligne", "Encaissements, remboursements et CA net par ligne", "Gestionnaire"]],
        [4.5, 8.2, 3.3], taille=9.5)
code("""CREATE OR REPLACE VIEW v_places_disponibles AS
SELECT d.id_depart, l.code_ligne, vd.nom_ville AS ville_depart, va.nom_ville AS ville_arrivee,
       d.date_heure_depart, l.prix_base, cb.capacite,
       COUNT(r.id_reservation)               AS places_vendues,
       cb.capacite - COUNT(r.id_reservation) AS places_libres
FROM depart d
JOIN ligne l           ON l.id_ligne = d.id_ligne
JOIN ville vd          ON vd.code_ville = l.ville_depart
JOIN ville va          ON va.code_ville = l.ville_arrivee
JOIN v_capacite_bus cb ON cb.id_bus = d.id_bus
LEFT JOIN reservation r ON r.id_depart = d.id_depart AND r.statut IN ('EN_ATTENTE','CONFIRMEE')
WHERE d.statut = 'PROGRAMME'
GROUP BY d.id_depart, l.code_ligne, vd.nom_ville, va.nom_ville, d.date_heure_depart,
         l.prix_base, cb.capacite;""", taille=8)
p("Le LEFT JOIN est indispensable : avec une jointure interne, un départ sans aucune réservation disparaîtrait de "
  "la liste alors que c'est justement celui qui a le plus de places libres.")

doc.add_heading("5.4 La contrainte centrale : un siège actif par départ", level=2)
p("La première idée est une contrainte UNIQUE (id_depart, id_siege). Elle empêche bien la double vente, mais elle "
  "empêche aussi de revendre un siège annulé ou expiré, ce qui est inacceptable pour la compagnie. Nous avons donc "
  "ajouté une colonne calculée siege_actif qui vaut id_siege lorsque la réservation est active et NULL sinon :")
code("""siege_actif INT GENERATED ALWAYS AS
    (CASE WHEN statut IN ('EN_ATTENTE','CONFIRMEE') THEN id_siege END) STORED,
CONSTRAINT uq_siege_par_depart UNIQUE (id_depart, siege_actif)""")
p("Comme MySQL accepte plusieurs valeurs NULL dans un index unique, un même siège peut apparaître plusieurs fois "
  "pour un départ, mais **une seule fois avec le statut actif**. La règle RG1 est ainsi garantie par le schéma "
  "lui-même, quel que soit le programme qui écrit dans la base.")

doc.add_heading("5.5 Déclencheurs", level=2)
tableau([["Déclencheur", "Moment", "Rôle"],
         ["trg_reservation_avant_insert", "BEFORE INSERT", "RG2 siège du bon bus, RG3 départ programmé"],
         ["trg_reservation_apres_insert", "AFTER INSERT", "RG8 trace de la création"],
         ["trg_reservation_apres_update", "AFTER UPDATE", "RG8 trace de chaque changement de statut"],
         ["trg_reservation_avant_delete", "BEFORE DELETE", "RG6 suppression interdite"],
         ["trg_paiement_avant_insert", "BEFORE INSERT", "RG5 montant = prix du billet"]], [5.6, 3.2, 7.2], taille=9.5)
code("""CREATE TRIGGER trg_reservation_avant_insert BEFORE INSERT ON reservation
FOR EACH ROW
BEGIN
  DECLARE v_bus_depart INT;  DECLARE v_bus_siege INT;  DECLARE v_statut VARCHAR(20);
  SELECT id_bus, statut INTO v_bus_depart, v_statut FROM depart WHERE id_depart = NEW.id_depart;
  SELECT id_bus INTO v_bus_siege FROM siege WHERE id_siege = NEW.id_siege;
  IF v_bus_siege <> v_bus_depart THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RG2 : ce siège n''appartient pas au bus de ce départ';
  END IF;
  IF v_statut <> 'PROGRAMME' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RG3 : ce départ n''est plus ouvert à la réservation';
  END IF;
END""", taille=8)
p("Les déclencheurs signalent une erreur avec SIGNAL SQLSTATE '45000' et un message clair, par exemple « RG6 : "
  "suppression interdite, utilisez sp_annuler ». Ils sont créés après le chargement des données historiques, sinon "
  "la règle RG3 aurait refusé les réservations des départs passés.")

doc.add_heading("5.6 Procédures stockées et transactions", level=2)
p("Les guichets ne modifient jamais les tables directement : ils appellent quatre procédures. Chacune forme une "
  "transaction complète avec un gestionnaire d'erreur qui fait ROLLBACK et renvoie le message au guichet.")
code("""CREATE PROCEDURE sp_reserver(IN p_id_depart INT, IN p_id_siege INT, IN p_id_client INT,
                             IN p_id_agence INT, OUT p_id_reservation INT, OUT p_message VARCHAR(200))
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    GET DIAGNOSTICS CONDITION 1 p_message = MESSAGE_TEXT;
    ROLLBACK;  SET p_id_reservation = NULL;
  END;
  START TRANSACTION;
  -- 1) verrou exclusif sur le siège, AVANT toute lecture
  SELECT id_bus INTO v_bus_siege FROM siege WHERE id_siege = p_id_siege FOR UPDATE;
  -- 2) contrôles sur le départ (programmé, pas encore parti)
  -- 3) le siège est-il déjà pris ?
  SELECT COUNT(*) INTO v_occupe FROM reservation
  WHERE id_depart = p_id_depart AND siege_actif = p_id_siege;
  IF v_occupe > 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Siège déjà réservé pour ce départ';
  END IF;
  -- 4) enregistrement
  INSERT INTO reservation (...) VALUES (...);
  COMMIT;
END""")
p("sp_payer verrouille la réservation, vérifie le délai de 15 minutes (sinon la réservation passe à EXPIREE) puis "
  "insère le paiement et confirme le billet. sp_annuler insère l'annulation, change le statut et calcule le "
  "remboursement dans une seule transaction. sp_expirer_reservations est appelée chaque minute par l'événement "
  "ev_expiration_reservations.")

doc.add_heading("5.7 Transactions illustrées", level=2)
p("Le fichier 07_transactions.sql montre quatre transactions, avec leur résultat réel :")
tableau([["N°", "Scénario", "Résultat observé"],
         ["T1", "Vente complète : réservation + paiement + confirmation, puis COMMIT",
          "Billet 94043 CONFIRMEE avec son paiement de 6 500 FCFA"],
         ["T2", "Le client renonce : insertion puis ROLLBACK", "Avant ROLLBACK : 1 ligne ; après : 0 ligne"],
         ["T3", "Réservation de groupe, SAVEPOINT après le 2e siège, ROLLBACK TO SAVEPOINT sur le 3e",
          "Seul le 2e siège est enregistré"],
         ["T4", "Procédures : paiement puis annulation", "Remboursement de 5 850 FCFA (90 %), 3 traces d'audit"]],
        [1.2, 8, 6.8], taille=9.5)
p("Ces exemples illustrent les propriétés ACID vues en cours. L'**atomicité** : dans T2, rien n'est enregistré ; si "
  "le courant coupe au milieu de sp_annuler, InnoDB annule au redémarrage la transaction incomplète grâce à son "
  "journal. La **cohérence** : les contraintes et déclencheurs sont vérifiés à chaque écriture. La **durabilité** : "
  "après COMMIT, le billet survit à un arrêt brutal du serveur. L'**isolation** est traitée ci-dessous.")

doc.add_heading("5.8 Concurrence : protocole et résultats", level=2)
p("Chaque scénario se joue avec deux sessions MySQL ouvertes côte à côte (A et B). Le fichier "
  "tests/concurrence/00_preparation.sql, exécuté dans les deux sessions, choisit le même départ et le même siège. "
  "Les scénarios existent aussi en version automatique (scripts auto_scenario*.sh) pour être rejoués à l'identique.")
figure("docs/images/chronologie_concurrence.png", 15.5, "Scénario 1 : deux guichets veulent le même siège")
tableau([["Scénario", "Ce qu'on fait", "Résultat observé"],
         ["1. Verrou FOR UPDATE", "A verrouille le siège ; B appelle sp_reserver",
          "B attend, puis reçoit « Siège déjà réservé pour ce départ »"],
         ["2. Code sans verrou", "A et B vérifient (0 réservation), puis insèrent tous les deux",
          "B bloque, puis ERROR 1062 sur uq_siege_par_depart"],
         ["3a. READ COMMITTED", "A lit les places libres deux fois ; B vend entre les deux", "A lit 5 puis 4"],
         ["3b. REPEATABLE READ", "Même scénario", "A lit 12 puis 12 (instantané stable)"],
         ["3c. SERIALIZABLE", "A et B lisent puis insèrent le même siège", "ERROR 1213 : interblocage, B annulée"],
         ["4. Interblocage", "A prend X puis Y ; B prend Y puis X", "ERROR 1213, B annulée par InnoDB"]],
        [3.6, 6.2, 6.2], taille=9.5)
p("Sortie réelle du scénario 2 (code « naïf », sans verrou) : les deux sessions pensent que le siège est libre, "
  "mais la seconde insertion est rejetée par le schéma.")
code("""[A] deja_pris = 0
[B] deja_pris = 0
[A] A a insere, attend 3 s avant COMMIT
[B] B insere (va attendre)
[A] A COMMIT
[B] ERROR 1062 (23000): Duplicate entry '2197-4824' for key 'reservation.uq_siege_par_depart'""", taille=8)
p("**Comparaison des niveaux d'isolation.** READ COMMITTED relit la dernière version validée à chaque requête : "
  "la même lecture peut changer au cours d'une transaction (lecture non répétable). REPEATABLE READ, le niveau par "
  "défaut de MySQL, garde le même instantané pendant toute la transaction : la lecture est stable, mais elle ne "
  "pose aucun verrou et ne protège donc pas, seule, contre la double vente. SERIALIZABLE transforme toutes les "
  "lectures en verrous partagés : la double vente est évitée, mais au prix d'interblocages fréquents et d'attentes. "
  "Nous avons donc gardé REPEATABLE READ avec un verrou explicite et ciblé (FOR UPDATE sur le seul siège concerné).")
p("**Analyse de l'interblocage (scénario 4).** La commande SHOW ENGINE INNODB STATUS affiche, dans la section "
  "LATEST DETECTED DEADLOCK, que la transaction (1) détient un verrou X sur le siège 4824 et attend le 4826, tandis "
  "que la transaction (2) détient le 4826 et attend le 4824. InnoDB rompt le cycle en annulant la transaction (2) "
  "(« WE ROLL BACK TRANSACTION (2) »). La correction consiste à toujours verrouiller les sièges dans le même ordre, "
  "en une seule instruction : SELECT ... WHERE id_siege IN (...) ORDER BY id_siege FOR UPDATE. Rejoué ainsi, le "
  "scénario ne produit plus d'interblocage : B attend simplement la fin de A.")

doc.add_heading("5.9 Test de charge : 50 connexions simultanées", level=2)
p("Le script test_charge_50.sh lance 50 clients mysql en parallèle (processus en arrière-plan). Résultats obtenus "
  "le 12 décembre 2026 :")
tableau([["Test", "Version de sp_reserver", "Réussites", "Refus par la procédure", "Refus par UNIQUE", "Durée"],
         ["A : 50 ventes du même siège", "Corrigée", "1", "49", "0", "233 ms"],
         ["A : 50 ventes du même siège", "Initiale (v1)", "1", "35", "14", "272 ms"],
         ["B : 50 sièges différents", "Corrigée", "50 / 50", "-", "-", "300 ms"]],
        [4.2, 3, 2, 2.6, 2.4, 1.8], taille=9)
p("Le test B montre que le système reste fluide : le verrou ne porte que sur un siège, les 50 ventes se font donc "
  "réellement en parallèle. Le test A montre qu'il n'y a jamais plus d'une réservation active par siège.")
p("La deuxième ligne mérite une explication, car c'est le défaut le plus intéressant rencontré pendant le projet. "
  "Dans notre première version, la procédure lisait d'abord le départ (lecture simple), puis posait le verrou sur "
  "le siège, puis comptait les réservations. Or, en REPEATABLE READ, l'instantané de la transaction est créé à la "
  "première lecture simple. Une session qui avait attendu le verrou comptait donc les réservations dans un "
  "instantané antérieur à la vente de la session précédente, trouvait 0 et tentait l'insertion : c'est la "
  "contrainte UNIQUE qui la refusait (14 fois sur 49). La base restait juste, mais le contrôle de la procédure ne "
  "servait plus. La correction a consisté à poser le verrou **avant** toute lecture. La version initiale est "
  "conservée dans le dépôt pour la démonstration.")

# =================================================================== 6. REQUETES
doc.add_heading("6. Exploitation des données : catalogue des requêtes", level=1)
p("Le fichier 06_requetes.sql contient 18 requêtes. Chacune répond à un besoin de la compagnie et met en œuvre une "
  "technique du cours. Le tableau ci-dessous les résume ; quelques-unes sont détaillées ensuite.")
tableau([["N°", "Besoin métier", "Technique"],
         ["R01", "Lignes les mieux remplies", "Vue, agrégation"],
         ["R02", "Chiffre d'affaires net par ligne", "5 jointures, LEFT JOIN, COALESCE"],
         ["R03", "Clients fidèles (≥ 160 voyages)", "GROUP BY + HAVING"],
         ["R04", "Taux d'annulation par mois", "SUM(CASE ...), DATE_FORMAT"],
         ["R05", "Départs Douala-Yaoundé des 3 prochains jours", "Vue + plage de dates SARGable"],
         ["R06", "Sièges libres du prochain départ", "NOT EXISTS (anti-jointure)"],
         ["R07", "Départs complets et clients en attente", "Sous-requête scalaire corrélée"],
         ["R08", "Bus disponibles pour un renfort", "LEFT JOIN ... IS NULL"],
         ["R09", "Encaissements mensuels et évolution", "CTE + LAG()"],
         ["R10", "Classement des agences", "CTE + RANK()"],
         ["R11", "Départs mieux remplis que la moyenne de leur ligne", "CTE + sous-requête corrélée"],
         ["R12", "Part de chaque mode de paiement", "SUM() OVER ()"],
         ["R13", "Remboursements par motif d'annulation", "Jointure + AVG"],
         ["R14", "Délai moyen entre achat et départ par canal", "TIMESTAMPDIFF + AVG"],
         ["R15", "Heures de départ les plus demandées", "HOUR() + HAVING"],
         ["R16", "Bus les plus sollicités (km parcourus)", "Jointure + SUM"],
         ["R17", "Contrôle : siège vendu deux fois ?", "GROUP BY + HAVING COUNT(*) > 1"],
         ["R18", "Contrôle : billet confirmé sans paiement ?", "NOT IN (sous-requête non corrélée)"]],
        [1.3, 8.7, 6], taille=9.5)

p("**R02 - Chiffre d'affaires net par ligne.** La direction veut savoir ce que rapporte réellement chaque ligne, "
  "remboursements déduits. Les remboursements sont reliés par deux LEFT JOIN, car la plupart des billets n'ont été "
  "ni annulés ni remboursés.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
code("""SELECT l.code_ligne, COUNT(p.id_paiement) AS billets_payes, SUM(p.montant) AS encaisse_fcfa,
       COALESCE(SUM(rb.montant), 0) AS rembourse_fcfa,
       SUM(p.montant) - COALESCE(SUM(rb.montant), 0) AS ca_net_fcfa
FROM paiement p
JOIN reservation r         ON r.id_reservation = p.id_reservation
JOIN depart d              ON d.id_depart = r.id_depart
JOIN ligne l               ON l.id_ligne = d.id_ligne
LEFT JOIN annulation a     ON a.id_reservation = r.id_reservation
LEFT JOIN remboursement rb ON rb.id_annulation = a.id_annulation
GROUP BY l.code_ligne ORDER BY ca_net_fcfa DESC LIMIT 10;""")
tableau([["code_ligne", "billets_payes", "encaisse_fcfa", "rembourse_fcfa", "ca_net_fcfa"],
         ["YDE-DLA", "7 613", "49 484 500", "2 798 250", "46 686 250"],
         ["DLA-YDE", "7 564", "49 166 000", "2 778 750", "46 387 250"],
         ["BRT-BUE", "548", "8 768 000", "432 000", "8 336 000"]], [3, 3, 3.3, 3.3, 3.3], taille=9)
p("Sans surprise, l'axe Douala-Yaoundé, desservi tous les jours dans les deux sens, domine largement.")

p("**R03 - Clients fidèles.** Le service commercial veut récompenser les meilleurs clients. WHERE filtre les "
  "billets confirmés avant le regroupement ; HAVING filtre les groupes après le calcul.")
code("""SELECT c.id_client, c.nom, c.prenom, COUNT(*) AS nb_voyages, SUM(r.prix) AS total_depense_fcfa
FROM client c JOIN reservation r ON r.id_client = c.id_client
WHERE r.statut = 'CONFIRMEE'
GROUP BY c.id_client, c.nom, c.prenom
HAVING COUNT(*) >= 160
ORDER BY nb_voyages DESC LIMIT 10;""")
p("Résultat : 10 clients, en tête ZANGA Linda avec 175 voyages pour 1 237 500 FCFA. On remarque deux clients nommés "
  "NGUEMA Esther (n° 197 et 287) : c'est la preuve concrète que le nom ne peut pas servir d'identifiant.")

p("**R09 - Évolution mensuelle des encaissements.** Une CTE calcule le total de chaque mois ; la fonction de "
  "fenêtrage LAG() va chercher la valeur du mois précédent sans auto-jointure.")
code("""WITH ca_mensuel AS (
  SELECT DATE_FORMAT(date_paiement, '%Y-%m') AS mois, SUM(montant) AS encaisse
  FROM paiement GROUP BY DATE_FORMAT(date_paiement, '%Y-%m'))
SELECT mois, encaisse, LAG(encaisse) OVER (ORDER BY mois) AS mois_precedent,
       ROUND(100 * (encaisse - LAG(encaisse) OVER (ORDER BY mois))
                 / LAG(encaisse) OVER (ORDER BY mois), 1) AS evolution_pct
FROM ca_mensuel ORDER BY mois;""")
p("Les encaissements sont stables autour de 85 à 89 millions de FCFA par mois de juillet à décembre (variations "
  "de -2,6 % à +0,1 %) ; les deux premiers mois sont partiels car l'historique commence en juin.")

p("**R06 - Plan du bus.** Le guichetier affiche les sièges encore libres. NOT EXISTS garde un siège si aucune "
  "réservation active ne le concerne ; la sous-requête s'arrête dès la première ligne trouvée.")
code("""SELECT s.numero_siege
FROM depart d JOIN siege s ON s.id_bus = d.id_bus
WHERE d.id_depart = 2173
  AND NOT EXISTS (SELECT 1 FROM reservation r
                  WHERE r.id_depart = d.id_depart AND r.id_siege = s.id_siege
                    AND r.statut IN ('EN_ATTENTE','CONFIRMEE'));""")

p("**R04 - Taux d'annulation par mois.** L'agrégation conditionnelle compte, dans un même GROUP BY, toutes les "
  "réservations et seulement les annulées.")
code("""SELECT DATE_FORMAT(r.date_reservation, '%Y-%m') AS mois, COUNT(*) AS reservations,
       SUM(CASE WHEN r.statut = 'ANNULEE' THEN 1 ELSE 0 END) AS annulations,
       ROUND(100 * SUM(CASE WHEN r.statut = 'ANNULEE' THEN 1 ELSE 0 END) / COUNT(*), 1) AS taux_annulation_pct
FROM reservation r GROUP BY DATE_FORMAT(r.date_reservation, '%Y-%m') ORDER BY mois;""", taille=8)
tableau([["mois", "réservations", "annulations", "taux (%)"],
         ["2026-07", "14 043", "1 229", "8,8"], ["2026-08", "13 998", "1 256", "9,0"],
         ["2026-09", "13 605", "1 197", "8,8"], ["2026-10", "13 689", "1 259", "9,2"],
         ["2026-11", "13 467", "1 215", "9,0"]], [3, 3, 3, 3], taille=9)
p("Le taux d'annulation reste proche de 9 %. Il sert à dimensionner la liste d'attente : sur un départ complet de "
  "70 places, on peut espérer environ six sièges libérés.")

p("**R07 - Départs complets et liste d'attente.** La sous-requête scalaire corrélée est recalculée pour chaque "
  "départ de la vue ; elle compte les clients encore en attente.")
code("""SELECT v.id_depart, v.code_ligne, v.date_heure_depart, v.capacite,
       (SELECT COUNT(*) FROM liste_attente la
        WHERE la.id_depart = v.id_depart AND la.statut = 'EN_ATTENTE') AS en_attente
FROM v_places_disponibles v WHERE v.places_libres = 0 ORDER BY v.date_heure_depart LIMIT 10;""", taille=8)
p("Résultat : dix départs complets (par exemple BUE-BDA le 13/12 à 7 h 30, 70 places), chacun avec 4 clients en "
  "attente.")

p("**R10 - Classement des points de vente.** RANK() attribue un rang à chaque agence selon le nombre de billets "
  "confirmés ; en cas d'égalité, deux agences auraient le même rang.")
tableau([["rang", "point de vente", "canal", "billets"],
         ["1", "LittoralExpress - Vente en ligne", "EN_LIGNE", "31 835"],
         ["2", "Agence LittoralExpress Douala", "AGENCE", "4 336"],
         ["3", "Agence LittoralExpress Yaoundé", "AGENCE", "4 238"],
         ["4", "Agence LittoralExpress Kribi", "AGENCE", "1 979"]], [1.5, 7, 3, 2.5], taille=9)
p("Le canal en ligne réalise à lui seul 40 % des ventes : c'est lui qui entre le plus souvent en concurrence avec "
  "les guichets, ce qui confirme l'importance du problème traité.")

p("**R11 - Départs au-dessus de la moyenne de leur ligne.** Une CTE calcule le nombre de billets de chaque départ ; "
  "une sous-requête corrélée sur cette CTE calcule la moyenne de la ligne du départ examiné. Le départ 440 "
  "(BFS-DSC) a ainsi vendu 61 places pour une moyenne de 33,6 sur sa ligne.")

p("**R12 - Modes de paiement.** La fonction de fenêtrage SUM(COUNT(*)) OVER () calcule le total général sans "
  "seconde requête, ce qui donne directement le pourcentage de chaque mode.")
tableau([["mode", "nombre", "total (FCFA)", "part (%)"],
         ["MTN_MOMO", "21 721", "150 076 500", "25,5"], ["CARTE", "21 669", "150 960 000", "25,4"],
         ["ORANGE_MONEY", "21 463", "149 320 500", "25,2"], ["ESPECES", "20 340", "141 014 500", "23,9"]],
        [4, 3, 4, 3], taille=9)

p("**R17 et R18 - Contrôles d'intégrité.** Ces deux requêtes sont celles qui répondent le plus directement à la "
  "problématique. R17 cherche un siège vendu deux fois pour un même départ ; R18 cherche un billet confirmé sans "
  "paiement. Après chargement, après les 50 connexions simultanées et après tous les scénarios de concurrence, les "
  "deux renvoient **0**.")

# =================================================================== 7. OPTIMISATION
doc.add_heading("7. Optimisation et performances", level=1)
doc.add_heading("7.1 Méthode de mesure", level=2)
p("Nous avons suivi la démarche du cours « Optimiser un SGBD » : mesurer, lire le plan, corriger, mesurer de nouveau. "
  "Au départ, la base n'a que les index créés automatiquement pour les clés primaires, les contraintes UNIQUE et les "
  "clés étrangères. Pour chaque requête, le script tests/mesurer_explain.py :")
puces(["affiche le plan estimé (EXPLAIN) : type d'accès, index utilisé, lignes estimées, colonne Extra ;",
       "exécute 7 fois EXPLAIN ANALYZE et garde la médiane du temps réel, pour lisser les variations ;",
       "compte les lignes réellement lues par InnoDB (compteur Innodb_rows_read)."])
p("Les cinq requêtes ont été choisies parmi les plus fréquentes : l'expiration (chaque minute), les tableaux de bord "
  "des agences et l'historique client, consulté à chaque appel d'un voyageur.")

doc.add_heading("7.2 Index B+ et index couvrants", level=2)
p("Dans InnoDB, chaque index est un arbre B+ : les nœuds internes guident la recherche et les feuilles, triées et "
  "chaînées entre elles, permettent de lire une plage de clés sans revenir à la racine. Avec plusieurs centaines de "
  "clés par page, l'arbre reste très peu profond (trois niveaux suffisent pour des millions de lignes). La figure "
  "suivante montre la recherche de la requête E1 dans l'index composite (statut, date_reservation).")
figure("docs/images/arbre_bplus.png", 16.0, "Parcours de l'index B+ idx_resa_statut_date pour la requête E1")
p("L'ordre des colonnes compte : la colonne testée par égalité (statut) vient en premier, la colonne testée par "
  "une plage (date) en second. Dans l'ordre inverse, MySQL devrait parcourir toutes les dates pour trouver le bon "
  "statut. Quand toutes les colonnes utiles à la requête sont dans l'index, MySQL ne lit même pas la table : c'est "
  "un index couvrant (« Using index » dans EXPLAIN).")

doc.add_heading("7.3 Résultats chiffrés", level=2)
tableau([["Requête", "Index créé", "Avant (ms)", "Après (ms)", "Gain", "Lignes lues avant / après"],
         ["E1 Réservations à expirer", "(statut, date_reservation)", "49,6", "0,03", "×1 800", "94 149 / 1"],
         ["E2 Encaissements du mois", "(date_paiement, montant) + réécriture", "55,0", "12,1", "×5", "85 163 / 12 262"],
         ["E3 Ventes par agence, 7 jours", "(date_reservation, statut, id_agence)", "204,0", "11,2", "×18",
          "94 149 / 11 301"],
         ["E4 Remplissage de demain", "(date_heure_depart) et (id_depart, statut)", "3,0", "0,8", "×4", "3 212 / 465"],
         ["E5 Historique d'un client", "(id_client, date_reservation)", "0,62", "0,54", "≈ ×1", "166 / 20"]],
        [3.6, 4.4, 1.6, 1.6, 1.4, 3.4], taille=8.5)
p("Extrait des plans de la requête E3, avant puis après création de l'index :")
code("""-- AVANT
| table       | type  | key                   | rows  | Extra       |
| reservation | index | fk_reservation_agence | 94328 | Using where |
-- APRES
| table       | type  | key                         | rows  | Extra                                     |
| reservation | range | idx_resa_date_statut_agence | 21270 | Using where; Using index; Using temporary |""", taille=8)
p("**E1** passe d'un balayage complet (type ALL, 94 000 lignes) à une lecture de plage dans l'index (type range, "
  "« Using index »). Le gain est spectaculaire parce qu'il n'y a presque jamais de réservation à expirer : l'index "
  "le sait immédiatement, alors que sans index il fallait tout parcourir chaque minute.")
p("**E2** illustre la notion de requête SARGable. La version initiale filtrait avec DATE_FORMAT(date_paiement, "
  "'%Y-%m') = '2026-11' : la fonction appliquée à la colonne empêche l'usage de tout index. Nous l'avons réécrite "
  "en plage (date_paiement >= '2026-11-01' AND date_paiement < '2026-12-01') ; l'index (date_paiement, montant) "
  "est alors utilisé et il est couvrant.")
p("**E3** était la requête la plus lente : MySQL parcourait l'index de la clé étrangère agence en entier. L'index "
  "couvrant (date_reservation, statut, id_agence) limite la lecture aux 7 derniers jours.")
p("**E4** évite le balayage des 2 700 départs et la lecture de chaque réservation pour en vérifier le statut. "
  "**E5** montre qu'un index n'apporte pas toujours de gain mesurable : le client n'a que 166 réservations, déjà "
  "trouvées par l'index de la clé étrangère. L'intérêt est ailleurs : le tri (« Using filesort ») disparaît, "
  "remplacé par une lecture de l'index à l'envers (« Backward index scan »), et seules 20 lignes sont lues au lieu "
  "de 166.")

doc.add_heading("7.4 Coût des index et partitionnement", level=2)
p("Un index accélère les lectures mais ralentit les écritures, puisque chaque INSERT doit aussi mettre à jour tous "
  "les arbres B+ de la table. La table reservation porte désormais 8 index ; c'est acceptable pour une billetterie "
  "où l'on consulte bien plus qu'on ne vend, mais il ne faut pas en ajouter « au hasard ». Nous avons d'ailleurs "
  "observé que MySQL supprime de lui-même l'index de la clé étrangère client dès que l'index composite "
  "(id_client, date_reservation) existe, car ce dernier peut le remplacer.")
p("Nous n'avons pas partitionné la table reservation. D'une part, son volume (moins de 100 000 lignes) ne le "
  "justifie pas : les index suffisent. D'autre part, MySQL n'accepte pas de clés étrangères sur une table "
  "partitionnée : partitionner aurait obligé à renoncer à l'intégrité référentielle, qui est au cœur de notre "
  "solution. Si l'historique atteignait plusieurs millions de lignes, nous proposerions plutôt d'archiver les "
  "réservations des départs effectués depuis plus d'un an dans une table d'historique, elle partitionnée par mois.")

# =================================================================== 8. SAUVEGARDE / SECURITE
doc.add_heading("8. Sauvegarde, restauration et sécurité", level=1)
doc.add_heading("8.1 Stratégie de sauvegarde", level=2)
p("Nous avons retenu une sauvegarde complète quotidienne avec mysqldump, lancée la nuit, complétée par les journaux "
  "binaires de MySQL (activés par défaut) qui enregistrent toutes les modifications entre deux sauvegardes. "
  "L'option --single-transaction réalise une copie cohérente sans bloquer les ventes, grâce au mécanisme "
  "d'instantané d'InnoDB ; les options --routines, --triggers et --events incluent procédures, déclencheurs et "
  "événement, sans lesquels la base restaurée ne respecterait plus les règles de gestion.")
tableau([["Mesure (12/12/2026)", "Valeur"],
         ["Durée de la sauvegarde complète", "4,7 s"],
         ["Taille du fichier", "13 Mo"],
         ["Durée de la restauration dans une base de test", "27,8 s"],
         ["Comparaison table par table (13 tables)", "0 écart"],
         ["Objets restaurés", "6 procédures, 5 déclencheurs, 6 vues"]], [9, 6])

doc.add_heading("8.2 Scénario de panne : suppression accidentelle", level=2)
p("Le script scenario_suppression_accidentelle.sh simule une erreur humaine courante : un DELETE FROM paiement "
  "sans clause WHERE. Il réalise une sauvegarde, enregistre trois ventes, provoque l'accident, puis restaure.")
tableau([["Étape", "Paiements"],
         ["Dans la sauvegarde", "85 195"],
         ["Après 3 nouvelles ventes", "85 198"],
         ["Après l'accident", "0"],
         ["Après restauration (durée : 51,8 s)", "85 195"]], [9, 6])
p("Le **RTO** mesuré (temps de remise en service) est d'environ 52 secondes. Le **RPO** (données perdues) "
  "correspond aux 3 ventes saisies entre la sauvegarde et l'accident. Avec une seule sauvegarde par jour, on "
  "pourrait perdre jusqu'à 24 heures de ventes. Pour ramener le RPO près de zéro, il faut rejouer les journaux "
  "binaires jusqu'à l'instant précédant l'accident avec l'outil mysqlbinlog. Cet outil n'étant pas inclus dans "
  "l'image Docker officielle que nous utilisons, nous n'avons pas pu tester cette étape : elle figure dans les "
  "perspectives.")

doc.add_heading("8.3 Droits d'accès", level=2)
p("Le principe retenu est celui du moindre privilège : chaque profil n'a que les droits nécessaires à son travail. "
  "Le guichetier ne peut écrire qu'en passant par les procédures, qui s'exécutent avec les droits de leur créateur "
  "(SQL SECURITY DEFINER) : il ne peut donc jamais contourner les contrôles.")
tableau([["Objet", "r_guichetier", "r_gestionnaire", "r_admin"],
         ["Vues places disponibles, sièges libres, billet", "SELECT", "SELECT", "Tous"],
         ["client (nom, prénom, téléphone)", "SELECT", "SELECT", "Tous"],
         ["client (e-mail, date de naissance)", "-", "SELECT", "Tous"],
         ["reservation, paiement, annulation", "- (via procédures)", "SELECT", "Tous"],
         ["depart, ligne, bus", "-", "SELECT, INSERT, UPDATE", "Tous"],
         ["sp_reserver, sp_payer, sp_annuler", "EXECUTE", "-", "Tous"]], [6.2, 3.3, 3.6, 2.4], taille=9.5)
p("Vérifications effectuées avec l'utilisateur guichet_douala : la lecture de la table paiement est refusée "
  "(ERROR 1142), la colonne email aussi (ERROR 1143), tout comme un UPDATE direct sur reservation. Après "
  "REVOKE EXECUTE ON PROCEDURE sp_annuler, l'appel de la procédure renvoie ERROR 1370 ; le GRANT rend le droit.")

# =================================================================== 9. BILAN
doc.add_heading("9. Bilan critique", level=1)
doc.add_heading("9.1 Résultats par rapport à la problématique", level=2)
p("La problématique demandait d'empêcher la double vente sans perdre en fluidité. Les deux objectifs sont atteints "
  "et mesurés : aucun doublon actif dans la base (R17 = 0) même après 50 tentatives simultanées sur un seul siège, "
  "et 50 ventes de sièges différents traitées en parallèle en 300 ms. La protection repose sur deux mécanismes "
  "indépendants : le verrou de la procédure, qui donne un refus propre et compréhensible au guichet, et la "
  "contrainte UNIQUE, qui protège la base même contre un programme mal écrit (scénario 2).")
doc.add_heading("9.2 Difficultés rencontrées", level=2)
puces(["**L'instantané pris trop tôt.** Le défaut de la première version de sp_reserver n'apparaissait pas avec deux "
       "sessions manuelles ; seul le test de charge l'a révélé. Il nous a fait comprendre concrètement la différence "
       "entre lecture simple (instantané) et lecture verrouillante en REPEATABLE READ.",
       "**Unicité et revente d'un siège.** Il a fallu trouver comment exprimer « unique seulement si actif » : la "
       "colonne calculée siege_actif s'est révélée plus simple et plus sûre qu'un déclencheur.",
       "**Identifiants non consécutifs.** Avec les insertions en masse, InnoDB peut laisser des trous dans les "
       "AUTO_INCREMENT ; le script de génération fixe donc explicitement les identifiants.",
       "**Outils manquants.** Les binaires MySQL de Laragon étaient absents sur une machine et mysqlbinlog n'existe pas "
       "dans l'image Docker : nous avons standardisé l'environnement avec Docker, au prix de l'abandon du test de "
       "restauration à un instant donné."])
doc.add_heading("9.3 Limites", level=2)
puces(["Les « guichets » sont des sessions SQL : la charge réelle d'une application web (centaines de connexions, "
       "réseau instable) n'est que simulée.",
       "Le verrou porte sur la ligne du siège, partagée par tous les départs du même bus : deux ventes du siège n° 12 "
       "sur deux départs différents de ce bus s'attendent mutuellement pendant quelques millisecondes.",
       "La réplication et la bascule vers un serveur de secours n'ont pas été mises en œuvre (ce n'était pas un axe "
       "du projet 8)."])
doc.add_heading("9.4 Perspectives", level=2)
puces(["Tester la restauration à un instant donné avec mysqlbinlog pour obtenir un RPO proche de zéro.",
       "Servir automatiquement le premier client de la liste d'attente quand un siège se libère (déclencheur sur "
       "l'annulation ou l'expiration).",
       "Mettre en place une réplication primaire/réplica pour répartir les lectures des tableaux de bord.",
       "Archiver et partitionner l'historique au-delà d'un an."])

# =================================================================== 10. CONCLUSION
doc.add_heading("10. Conclusion", level=1)
p("Ce projet nous a permis de relier presque toutes les notions du cours à un problème concret. La normalisation et "
  "les dépendances fonctionnelles nous ont donné un schéma sans redondance ; les contraintes, les déclencheurs et "
  "les procédures traduisent les règles de gestion de la compagnie ; les transactions et les verrous règlent le "
  "problème de la double vente ; les index B+ et EXPLAIN rendent les requêtes rapides ; la sauvegarde et les droits "
  "protègent les données.")
p("Le point que nous retiendrons le plus est sans doute qu'une solution qui semble correcte peut cacher un défaut "
  "que seuls des tests de concurrence réalistes révèlent. C'est aussi pour cela que nous avons choisi de protéger "
  "la règle principale à deux niveaux : dans le code et dans le schéma.")

# =================================================================== BIBLIOGRAPHIE
doc.add_heading("Bibliographie", level=1)
puces(["Support de cours « Bases de données relationnelles et SQL : les fondamentaux », Keyce Informatique et IA.",
       "Support de cours « Les dépendances fonctionnelles : structurer les données ».",
       "Support de cours « Normalisation de MCD ».",
       "Support de cours « Structures de données avancées : indexer, partitionner et distribuer ».",
       "Support de cours « Optimiser un SGBD : performance et résilience ».",
       "Fiches d'exercices : DF directes, transitives, correctes et incorrectes ; tables violant la 1FN, la 2FN et la "
       "3FN et leur normalisation ; travaux dirigés 1 et 2.",
       "Keyce Douala-Bonapriso, « Projets d'évaluation en groupe - Base de données 2026 », fiche du projet 8.",
       "Oracle, MySQL 8.0 Reference Manual, chapitres « InnoDB Locking and Transaction Model », « Deadlocks in "
       "InnoDB », « EXPLAIN Statement », « CREATE TABLE and Generated Columns », « mysqldump ».",
       "Docker Inc., documentation de l'image officielle mysql (Docker Hub)."], style="List Number")

# =================================================================== ANNEXES
doc.add_heading("Annexes", level=1)
doc.add_heading("Annexe A - Répartition des tâches", level=2)
tableau([["Membre", "Rôles", "Contributions principales"],
         ["NZENANG TCHOUANTCHEU Marc Delon", "Chef de projet, modélisation",
          "Dépendances fonctionnelles, MCD, MLD, normalisation, scénarios de concurrence, dépôt Git"],
         ["YOUP YOUP Soter Auton", "Développeur SQL",
          "Schéma, contraintes, jeu de données, déclencheurs, procédures, transactions, test de charge"],
         ["NYEMECK Charles Stéphane", "Performance, sauvegardes, documentation",
          "Requêtes avancées, EXPLAIN et index, droits d'accès, sauvegarde et restauration, rapport"]],
        [4.8, 4, 7.2], taille=9.5)
p("Chaque membre a relu l'ensemble des scripts et s'est entraîné à toutes les démonstrations.")

doc.add_heading("Annexe B - Déclaration d'usage de l'intelligence artificielle", level=2)
p("Conformément à la section 1.3 du sujet, nous déclarons avoir utilisé un assistant d'intelligence artificielle "
  "générative (Claude, de la société Anthropic) comme aide. Il a servi à proposer une première version de certains "
  "scripts SQL et de la mise en forme des documents, et à expliquer des messages d'erreur de MySQL. Toutes les "
  "requêtes ont été exécutées par le groupe sur MySQL 8.0 ; les résultats, les temps et les messages cités dans ce "
  "rapport proviennent de ces exécutions (sorties brutes conservées dans docs/resultats/). Le défaut de la "
  "première version de la procédure de réservation (section 5.9) a été détecté par nos propres tests de charge. Le "
  "groupe reste responsable de chaque ligne de code.")

doc.add_heading("Annexe C - Mise en route", level=2)
code("""docker compose up -d                                     # démarre MySQL 8.0 (port 3308)
docker exec billetterie_mysql bash /projet/installer.sh  # crée et remplit la base (≈ 1 min)
docker exec -it billetterie_mysql mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie

docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario4.sh
python tests/mesurer_explain.py
docker exec billetterie_mysql bash /projet/sauvegarde/sauvegarde_complete.sh
docker exec billetterie_mysql bash /projet/sauvegarde/restauration_test.sh""", taille=8)
p("Le guide détaillé des tests de soutenance se trouve dans docs/GUIDE_TESTS_SOUTENANCE.md.", align=WD_ALIGN_PARAGRAPH.LEFT)

doc.add_heading("Annexe D - Extrait du journal d'interblocage", level=2)
code("""LATEST DETECTED DEADLOCK
*** (1) HOLDS THE LOCK(S):
RECORD LOCKS ... index PRIMARY of table `billetterie`.`siege` trx id 3034 lock_mode X locks rec but not gap
*** (1) WAITING FOR THIS LOCK TO BE GRANTED:
RECORD LOCKS ... index PRIMARY of table `billetterie`.`siege` trx id 3034 lock_mode X locks rec but not gap waiting
*** (2) HOLDS THE LOCK(S):
RECORD LOCKS ... index PRIMARY of table `billetterie`.`siege` trx id 3035 lock_mode X locks rec but not gap
*** (2) WAITING FOR THIS LOCK TO BE GRANTED:
RECORD LOCKS ... index PRIMARY of table `billetterie`.`siege` trx id 3035 lock_mode X locks rec but not gap waiting
*** WE ROLL BACK TRANSACTION (2)""", taille=7.5)

# ------------------------------------------------------------------ en-tête / pied de page
for i_s, s in enumerate(doc.sections[:1]):
    s.different_first_page_header_footer = True
    hp = s.header.paragraphs[0]
    hp.text = "Projet 8 - Billetterie LittoralExpress"
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        r.font.size = Pt(9); r.italic = True
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    champ_page = fp
    r = fp.add_run()
    for typ, txt in (("begin", None), (None, "PAGE"), ("separate", None), ("end", None)):
        if typ:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), typ)
        else:
            e = OxmlElement("w:instrText"); e.text = txt
        r._r.append(e)

doc.save("docs/Rapport_Projet8_Billetterie_LittoralExpress.docx")
print("Rapport Word généré")
