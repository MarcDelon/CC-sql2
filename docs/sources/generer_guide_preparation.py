"""
Génère le guide de préparation à la soutenance (docs/Guide_Preparation_Soutenance_Projet8.docx).
La conversion en PDF et la mise à jour du sommaire sont faites par docs/sources/convertir_pdf.ps1 :

    python docs/sources/generer_guide_preparation.py
    powershell -File docs/sources/convertir_pdf.ps1 -Docx docs/Guide_Preparation_Soutenance_Projet8.docx
"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

NOIR = RGBColor(0, 0, 0)
GRIS = RGBColor(0x40, 0x40, 0x40)
SORTIE = "docs/Guide_Preparation_Soutenance_Projet8.docx"
doc = Document()

# ------------------------------------------------------------------ mise en page
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.2)
sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)

POLICE = "Calibri"
st = doc.styles["Normal"]
st.font.name = POLICE
st.font.size = Pt(11)
st.font.color.rgb = NOIR
st.element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
st.paragraph_format.space_after = Pt(5)
st.paragraph_format.line_spacing = 1.12

for niveau, taille in ((1, 17), (2, 13), (3, 11.5)):
    h = doc.styles[f"Heading {niveau}"]
    rpr = h.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), POLICE)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    h.font.size = Pt(taille)
    h.font.bold = True
    h.font.italic = False
    h.font.color.rgb = NOIR
    h.paragraph_format.space_before = Pt(16 if niveau == 1 else 10)
    h.paragraph_format.space_after = Pt(5)
    h.paragraph_format.keep_with_next = True


def champ(paragraphe, code):
    r = paragraphe.add_run()
    debut = OxmlElement("w:fldChar"); debut.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = code
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t"); txt.text = "(sommaire)"
    fin = OxmlElement("w:fldChar"); fin.set(qn("w:fldCharType"), "end")
    for e in (debut, instr, sep, txt, fin):
        r._r.append(e)


def runs(par, texte, taille=None, gras=False, italique=False):
    """Ajoute du texte ; **...** = gras, `...` = police à chasse fixe."""
    for i, m in enumerate(texte.split("**")):
        if not m:
            continue
        for k, n in enumerate(m.split("`")):
            if not n:
                continue
            r = par.add_run(n)
            r.bold = gras or (i % 2 == 1)
            r.italic = italique
            if k % 2 == 1:
                r.font.name = "Consolas"
                r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
                r.font.size = Pt((taille or 11) - 1)
            elif taille:
                r.font.size = Pt(taille)


def p(texte="", gras=False, italique=False, align=None, taille=None, apres=None):
    par = doc.add_paragraph()
    par.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.LEFT
    runs(par, texte, taille, gras, italique)
    if apres is not None:
        par.paragraph_format.space_after = Pt(apres)
    return par


def puces(liste, style="List Bullet"):
    for t in liste:
        par = doc.add_paragraph(style=style)
        runs(par, t)
        par.paragraph_format.space_after = Pt(2)


def numeros(liste, debut=1):
    """Liste numérotée à la main (la numérotation Word continuerait d'une liste à l'autre)."""
    for k, t in enumerate(liste, debut):
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.9)
        par.paragraph_format.first_line_indent = Cm(-0.6)
        par.paragraph_format.space_after = Pt(2)
        runs(par, f"{k}.  " + t)


def bordures(table, couleur="000000", taille="4"):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for cote in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{cote}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), taille); e.set(qn("w:color"), couleur)
        b.append(e)
    tblPr.append(b)


def fond(cellule, couleur):
    tcPr = cellule._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), couleur)
    tcPr.append(shd)


def tableau(lignes, largeurs=None, taille=10):
    t = doc.add_table(rows=len(lignes), cols=len(lignes[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordures(t, "808080")
    for i, ligne in enumerate(lignes):
        for j, val in enumerate(ligne):
            c = t.cell(i, j)
            c.text = ""
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.0
            runs(par, str(val), taille, gras=(i == 0))
            if i == 0:
                fond(c, "E6E6E6")
            if largeurs:
                c.width = Cm(largeurs[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def code(texte, taille=9):
    t = doc.add_table(rows=1, cols=1)
    bordures(t, "A0A0A0")
    c = t.cell(0, 0)
    fond(c, "F4F4F4")
    c.text = ""
    par = c.paragraphs[0]
    par.paragraph_format.space_after = Pt(0)
    par.paragraph_format.line_spacing = 1.0
    lignes = texte.strip("\n").split("\n")
    for k, l in enumerate(lignes):
        r = par.add_run(l)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(taille)
        if k < len(lignes) - 1:
            r.add_break()
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def encadre(titre, texte):
    """Encadré « à dire » : bordure gauche épaisse, fond clair."""
    t = doc.add_table(rows=1, cols=1)
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for cote, val, sz in (("left", "single", "24"), ("top", "nil", "0"), ("bottom", "nil", "0"), ("right", "nil", "0")):
        e = OxmlElement(f"w:{cote}")
        e.set(qn("w:val"), val); e.set(qn("w:sz"), sz); e.set(qn("w:color"), "404040")
        b.append(e)
    tblPr.append(b)
    c = t.cell(0, 0)
    fond(c, "F2F2F2")
    par = c.paragraphs[0]
    par.paragraph_format.space_after = Pt(2)
    runs(par, titre, 10, gras=True)
    for ligne in texte.split("\n"):
        q = c.add_paragraph()
        q.paragraph_format.space_after = Pt(2)
        runs(q, ligne, 10.5, italique=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def figure(chemin, largeur_cm, legende):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(chemin, width=Cm(largeur_cm))
    p(legende, italique=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=9.5, apres=8)


def saut():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def cases(liste):
    for t in liste:
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.4)
        par.paragraph_format.space_after = Pt(2)
        r = par.add_run("☐  ")
        r.font.name = "Segoe UI Symbol"
        runs(par, t)


# ------------------------------------------------------------------ pied de page
pied = sec.footer.paragraphs[0]
pied.alignment = WD_ALIGN_PARAGRAPH.CENTER
runs(pied, "Projet 8 - Guide de préparation à la soutenance  -  page ", 9)
champ(pied, "PAGE")

# =================================================================== PAGE DE GARDE
t = doc.add_table(rows=1, cols=2)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
c1, c2 = t.cell(0, 0), t.cell(0, 1)
c1.paragraphs[0].add_run().add_picture("logos/logo_iugee.png", width=Cm(5.0))
c2.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
c2.paragraphs[0].add_run().add_picture("logos/logo_keyce.png", width=Cm(5.8))

p("", apres=40)
p("KEYCE INFORMATIQUE ET INTELLIGENCE ARTIFICIELLE - IUGEE", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=12)
p("Campus de Douala-Bonapriso", align=WD_ALIGN_PARAGRAPH.CENTER, apres=6)
p("Base de données relationnelles, langage SQL et structure de données II",
  italique=True, align=WD_ALIGN_PARAGRAPH.CENTER, apres=50)
p("GUIDE DE PRÉPARATION", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=24, apres=2)
p("à la soutenance", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=16, apres=24)
p("Projet 8 - Billetterie LittoralExpress", align=WD_ALIGN_PARAGRAPH.CENTER, taille=14, apres=2)
p("Empêcher la vente d'un même siège deux fois", italique=True, align=WD_ALIGN_PARAGRAPH.CENTER, taille=12, apres=50)
p("Document interne au groupe - à lire en entier par chaque membre", align=WD_ALIGN_PARAGRAPH.CENTER, taille=10.5, apres=40)
p("Membres du groupe", gras=True, align=WD_ALIGN_PARAGRAPH.CENTER, apres=4)
for nom in ("NZENANG TCHOUANTCHEU Marc Delon", "YOUP YOUP Soter Auton", "NYEMECK Charles Stéphane"):
    p(nom, align=WD_ALIGN_PARAGRAPH.CENTER, apres=1)
p("", apres=20)
p("Enseignant : M. TOBOU Patrick", align=WD_ALIGN_PARAGRAPH.CENTER, apres=2)
p("Dépôt : https://github.com/MarcDelon/CC-sql2", align=WD_ALIGN_PARAGRAPH.CENTER, taille=10)
saut()

# =================================================================== SOMMAIRE
doc.add_heading("Sommaire", level=1)
champ(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
saut()

# =================================================================== 1. MODE D'EMPLOI
doc.add_heading("1. Comment utiliser ce guide", level=1)
p("Ce guide rassemble tout ce qu'il faut savoir pour défendre le projet : les idées importantes, les notions du "
  "cours qu'on va nous demander, le déroulé exact de la soutenance, les commandes de la démonstration et les "
  "questions probables du jury.")
p("**Une règle du sujet à garder en tête :** « tout membre peut être interrogé sur n'importe quelle ligne de "
  "code ». Chacun doit donc comprendre **tout** le projet, pas seulement sa partie. La note individuelle peut "
  "varier de plus ou moins 2 points selon nos réponses.")

doc.add_heading("Le format de la soutenance (section 4 du sujet)", level=2)
tableau([["Séquence", "Durée", "Ce qu'on fait"],
         ["Présentation", "15 min", "Les 15 diapositives du PowerPoint. **Les trois membres parlent.**"],
         ["Démonstration", "5 min", "En direct : concurrence (deux guichets), test de charge, EXPLAIN avant/après."],
         ["Questions du jury", "10 min", "Questions au groupe et questions individuelles sur le rapport, les choix et les scripts."]],
        [3.5, 2, 11])
encadre("Phrase du sujet à retenir",
        "« Le jury évalue la capacité du groupe à défendre ses choix et à les relier à la problématique, "
        "et non la simple exécution d'une démonstration préparée. »\n"
        "Donc : pour chaque choix technique, savoir répondre à « pourquoi ? » en le reliant à la double vente.")

doc.add_heading("La grille de notation (sur 20)", level=2)
tableau([["Critère", "Points", "Où on le gagne"],
         ["Problématique et cadrage", "3", "Diapos 2 à 4 ; toujours relier nos choix à la double vente"],
         ["Modélisation et normalisation", "3", "MCD, DF, 1FN/2FN/3FN (diapos 5 à 8)"],
         ["Implémentation SQL, intégrité, transactions", "3", "Contraintes, triggers, procédures, concurrence"],
         ["Requêtes avancées", "3", "R01 à R18 (fichier 06), surtout R03, R09, R17"],
         ["Optimisation et performances", "3", "EXPLAIN avant/après, index B+, gains chiffrés"],
         ["Sauvegarde, restauration et sécurité", "1", "mysqldump, restauration testée, rôles GRANT/REVOKE"],
         ["Rapport écrit", "2", "Déjà rendu"],
         ["Soutenance", "2", "Clarté, aisance, **participation de chaque membre**"]],
        [6.5, 1.6, 8.4])

doc.add_heading("Planning de révision conseillé", level=2)
tableau([["Quand", "Quoi"],
         ["J-7", "Chacun installe le projet sur son ordinateur (section 12.1) et lit ce guide en entier."],
         ["J-6 à J-4", "Lire les fichiers sql/01 à 05 ligne par ligne. Noter ce qu'on ne comprend pas et en parler au groupe."],
         ["J-3", "Répétition complète n° 1 : présentation chronométrée + démonstration + 15 questions tirées au hasard (section 13)."],
         ["J-2", "Corriger ce qui a coincé. Chacun refait seul toute la démonstration sur sa machine."],
         ["J-1", "Répétition complète n° 2 en conditions réelles (debout, ordinateur branché au vidéoprojecteur si possible). Checklist de la veille (section 12.2)."],
         ["Jour J", "Réinstaller la base le matin (section 12.3). Arriver tôt."]],
        [2.6, 13.9])
saut()

# =================================================================== 2. LE PROJET EN UNE PAGE
doc.add_heading("2. Le projet en une page", level=1)
doc.add_heading("Le problème", level=2)
p("LittoralExpress est une compagnie fictive de bus entre Douala, Yaoundé, Bafoussam, Kribi et d'autres villes. "
  "Elle vend ses billets **en même temps** dans ses agences, dans des points relais et en ligne. Résultat : il "
  "arrive que **deux voyageurs aient un billet pour le même siège du même départ**. En plus, les annulations et "
  "remboursements sont faits à la main.")
encadre("La problématique (à savoir par cœur)",
        "Comment empêcher la vente simultanée d'un même siège par plusieurs guichets ou canaux, tout en conservant "
        "un système fluide capable de traiter de nombreuses réservations en parallèle ?")
p("Il y a **deux exigences opposées** : la **sûreté** (jamais deux billets pour un siège) et la **fluidité** (ne "
  "pas bloquer tout le monde). Toute notre solution consiste à obtenir les deux.")

doc.add_heading("Notre solution en trois phrases", level=2)
numeros(["**Barrière 1, le schéma :** une contrainte `UNIQUE (id_depart, siege_actif)` interdit deux réservations "
         "actives sur le même siège du même départ. Même un programme mal écrit ne peut pas la contourner.",
         "**Barrière 2, la transaction :** la procédure `sp_reserver` verrouille le siège avec `SELECT ... FOR UPDATE`. "
         "Le deuxième guichet attend quelques millisecondes, puis reçoit un refus clair.",
         "**Fluidité :** le verrou ne porte que sur **une ligne** (le siège demandé). Les ventes d'autres sièges continuent "
         "en parallèle sans attendre."])

doc.add_heading("Les chiffres à connaître", level=2)
tableau([["Mesure", "Résultat"],
         ["Taille de la base", "13 tables ; environ 94 000 réservations, 85 000 paiements, 2 700 départs, 600 clients"],
         ["50 guichets, le même siège, au même instant", "**1 vente, 49 refus**, 0 doublon, en 233 ms"],
         ["50 clients, 50 sièges différents", "**50 ventes sur 50** en 300 ms (le système reste fluide)"],
         ["Contrôle d'intégrité R17 (siège vendu deux fois ?)", "**0 ligne** : aucun doublon"],
         ["Index (requête E1, réservations à expirer)", "49,6 ms → 0,03 ms ; 94 149 lignes lues → 1"],
         ["Index (requête E3, ventes par agence)", "204 ms → 11 ms (environ 18 fois plus rapide)"],
         ["Sauvegarde complète (mysqldump)", "4,7 s, fichier de 13 Mo"],
         ["Restauration de test", "27,8 s, 0 différence sur les 13 tables"],
         ["Suppression accidentelle", "RTO 51,8 s (remise en service) ; RPO 3 ventes perdues"]],
        [7.2, 9.3])

doc.add_heading("Ce que le sujet demandait, et où on l'a fait", level=2)
tableau([["Travail demandé (fiche projet 8)", "Notre réponse"],
         ["1. Modéliser agences, bus, lignes, départs, sièges, clients, réservations, paiements, annulations, remboursements", "MCD + 13 tables (sql/01_schema.sql)"],
         ["2. Unicité du siège dans le schéma (UNIQUE) et dans la transaction (FOR UPDATE)", "siege_actif + uq_siege_par_depart ; sp_reserver"],
         ["3. Réservation, paiement, annulation, expiration automatique", "sp_reserver, sp_payer, sp_annuler, sp_expirer_reservations + événement chaque minute"],
         ["4. Tests de concurrence + script de charge 50 connexions", "Scénarios 1 à 4 + test_charge_50.sh"],
         ["5. Provoquer un interblocage, l'expliquer avec les journaux, le corriger", "Scénario 4 + SHOW ENGINE INNODB STATUS"],
         ["6. Requêtes : remplissage, CA par ligne, clients fidèles, annulations par période", "sql/06_requetes.sql (R01 à R18)"],
         ["Bonus : liste d'attente quand un départ est complet", "Table liste_attente (739 lignes)"]],
        [8.5, 8])

# =================================================================== 3. NOTIONS DU COURS
doc.add_heading("3. Les notions du cours à maîtriser", level=1)
p("Le jury vérifie qu'on connaît le vocabulaire. Pour chaque notion : une définition courte et **l'endroit où elle "
  "apparaît dans notre projet**. Si vous savez dire les deux, vous êtes prêts.")

doc.add_heading("3.1 Modélisation et normalisation", level=2)
tableau([["Notion", "Définition simple", "Dans notre projet"],
         ["MCD", "Modèle conceptuel (Merise) : entités, associations, cardinalités. Indépendant du SGBD.", "Figure du MCD (style WinDesign), diapo 7"],
         ["MLD", "Modèle logique : les tables, avec clés primaires et étrangères.", "13 tables, diapo 8"],
         ["Cardinalité", "Combien de fois une entité participe à une association (0,1 / 1,1 / 0,n / 1,n).", "Un départ a 0,n réservations ; une réservation concerne 1,1 départ"],
         ["Clé primaire (PK)", "Identifie chaque ligne de façon unique.", "id_reservation, id_depart..."],
         ["Clé étrangère (FK)", "Référence la PK d'une autre table ; empêche les liens vers rien.", "reservation.id_depart → depart"],
         ["Dépendance fonctionnelle (DF)", "A → B : connaître A permet de connaître B avec certitude.", "id_ligne → ville_depart, ville_arrivee, prix_base"],
         ["DF transitive", "A → B et B → C, donc A → C « en passant par » B. Source de redondance.", "On l'évite : le prix de la ligne n'est pas recopié dans le départ"],
         ["1FN", "Chaque attribut est atomique (une seule valeur par case).", "Pas de liste de sièges dans une colonne"],
         ["2FN", "1FN + aucun attribut ne dépend d'une partie seulement de la clé.", "liste_attente : clé (id_depart, id_client), tout dépend des deux"],
         ["3FN", "2FN + aucune dépendance transitive.", "Toutes nos tables sont en 3FN"]],
        [3.2, 7.3, 6])

doc.add_heading("3.2 Intégrité et objets programmés", level=2)
tableau([["Notion", "Définition simple", "Dans notre projet"],
         ["CHECK", "Condition que chaque ligne doit respecter.", "ck_ligne_villes (départ ≠ arrivée), ck_client_tel (+2376XXXXXXXX)"],
         ["UNIQUE", "Interdit deux fois la même valeur (plusieurs NULL autorisés en MySQL).", "uq_siege_par_depart : le cœur du projet"],
         ["Colonne générée", "Colonne calculée automatiquement à partir des autres.", "siege_actif = id_siege si actif, sinon NULL"],
         ["Vue", "Requête enregistrée qu'on interroge comme une table.", "v_places_disponibles, v_billet, v_ca_par_ligne..."],
         ["Procédure stockée", "Programme SQL rangé dans la base, appelé avec CALL, avec paramètres IN/OUT.", "sp_reserver, sp_payer, sp_annuler, sp_expirer_reservations"],
         ["Trigger (déclencheur)", "Programme attaché à une table, lancé automatiquement avant/après INSERT, UPDATE ou DELETE.", "RG2, RG3, RG5, RG6, RG8"],
         ["SIGNAL SQLSTATE '45000'", "Provoque volontairement une erreur avec notre message.", "« RG6 : suppression interdite »"],
         ["Événement (EVENT)", "Tâche planifiée exécutée par MySQL.", "ev_expiration_reservations, chaque minute"]],
        [3.4, 7.1, 6])

doc.add_heading("3.3 Transactions et concurrence (le cœur du projet 8)", level=2)
tableau([["Notion", "Définition simple", "Dans notre projet"],
         ["Transaction", "Groupe d'opérations qui réussit en entier ou pas du tout.", "Réserver = vérifier + insérer + tracer"],
         ["ACID", "Atomicité (tout ou rien), Cohérence (règles respectées), Isolation (pas d'interférence), Durabilité (validé = conservé).", "Fichier 07_transactions.sql"],
         ["COMMIT / ROLLBACK", "Valider / annuler la transaction.", "T1 COMMIT, T2 ROLLBACK"],
         ["SAVEPOINT", "Point de retour à l'intérieur d'une transaction.", "T3 : réservation de groupe, on annule seulement le 3e siège"],
         ["Verrou exclusif", "Une seule transaction peut modifier la ligne ; les autres attendent.", "SELECT ... FOR UPDATE sur le siège"],
         ["Niveau d'isolation", "Ce qu'une transaction voit des autres transactions en cours.", "Scénario 3 : RC, RR, SERIALIZABLE"],
         ["READ COMMITTED", "Chaque lecture voit la dernière version validée.", "A lit 5 puis 4 places"],
         ["REPEATABLE READ", "La transaction garde la même « photo » du début à la fin. Défaut de MySQL.", "A lit 12 puis 12"],
         ["SERIALIZABLE", "Les lectures posent des verrous partagés : le plus sûr, le moins fluide.", "Finit en interblocage (1213)"],
         ["Interblocage (deadlock)", "Deux transactions s'attendent mutuellement. InnoDB en annule une.", "Scénario 4 ; correction : verrouiller dans le même ordre"]],
        [3.4, 7.1, 6])

doc.add_heading("3.4 Performances, sécurité, sauvegarde", level=2)
tableau([["Notion", "Définition simple", "Dans notre projet"],
         ["Index", "Structure qui permet de trouver des lignes sans lire toute la table.", "6 index créés dans 08_optimisation.sql"],
         ["Arbre B+", "Arbre équilibré : nœuds internes pour guider, feuilles triées et chaînées.", "Figure arbre_bplus (requête E1)"],
         ["Index composite", "Index sur plusieurs colonnes ; l'ordre des colonnes compte.", "(date_reservation, statut, id_agence)"],
         ["Index couvrant", "L'index contient toutes les colonnes utiles : pas besoin de lire la table.", "E3 : « Covering index range scan »"],
         ["EXPLAIN / EXPLAIN ANALYZE", "Affiche le plan d'exécution ; ANALYZE l'exécute et donne les temps réels.", "Mesures avant/après (médiane de 7 exécutions)"],
         ["Requête SARGable", "La colonne filtrée n'est pas enfermée dans une fonction, donc l'index est utilisable.", "E2 : DATE_FORMAT(date) remplacé par une plage de dates"],
         ["Rôle, GRANT, REVOKE", "Un rôle regroupe des droits ; on les donne (GRANT) ou les retire (REVOKE).", "r_guichetier, r_gestionnaire, r_admin"],
         ["Moindre privilège", "Chacun n'a que les droits nécessaires à son travail.", "Le guichetier ne voit pas les paiements"],
         ["mysqldump", "Sauvegarde logique : un fichier SQL qui recrée tout.", "sauvegarde_complete.sh"],
         ["RPO", "Quantité de données qu'on accepte de perdre (temps depuis la dernière sauvegarde).", "3 ventes perdues dans le scénario"],
         ["RTO", "Temps pour remettre le service en marche.", "51,8 s"]],
        [3.6, 6.9, 6])
saut()

# =================================================================== 4. MODELE DE DONNEES
doc.add_heading("4. Le modèle de données", level=1)
figure("docs/images/mcd.png", 16.5, "Le MCD du projet (11 entités, 14 associations)")

doc.add_heading("4.1 Les 13 tables, par famille", level=2)
tableau([["Famille", "Tables", "Rôle"],
         ["Réseau", "ville, ligne, agence", "Où l'on va, combien ça coûte, où l'on vend"],
         ["Flotte", "bus, siege", "Chaque bus a ses sièges numérotés"],
         ["Planning", "depart", "Un bus sur une ligne, à une date et une heure"],
         ["Clients", "client, liste_attente", "Qui achète ; qui attend une place sur un départ complet"],
         ["Vente", "reservation, paiement", "Le billet et son règlement (au plus 1 paiement par réservation)"],
         ["Après-vente", "annulation, remboursement", "Annuler et rembourser (au plus 1 de chaque par réservation)"],
         ["Traçabilité", "journal_audit", "Historique de chaque changement de statut"]],
        [3, 5.5, 8])
p("**La phrase clé :** une réservation relie **un départ, un siège, un client et une agence**. Son statut évolue : "
  "EN_ATTENTE (non payée) → CONFIRMEE (payée), ou bien ANNULEE / EXPIREE.")

doc.add_heading("4.2 Deux choix que le jury peut contester", level=2)
p("**Pourquoi un prix dans la réservation, alors que la ligne a déjà un prix ?** Ce n'est pas une redondance : "
  "c'est le prix **payé le jour de la vente**. Le tarif de la ligne (`prix_base`) peut changer ensuite ; l'ancien "
  "billet doit garder son prix. Ce sont deux informations différentes.")
p("**Pourquoi pas de colonne « capacité » dans BUS ?** Parce qu'elle se calcule : c'est le nombre de sièges du bus. "
  "La stocker créerait une donnée à tenir à jour (risque d'incohérence). On la calcule avec la vue `v_capacite_bus`.")

doc.add_heading("4.3 La normalisation en trois phrases", level=2)
puces(["**1FN :** chaque case contient une seule valeur (pas de « sièges 12, 13, 14 » dans une colonne).",
       "**2FN :** une seule table a une clé composée, `liste_attente (id_depart, id_client)`, et ses attributs (date "
       "de demande, statut) dépendent bien des deux à la fois.",
       "**3FN :** aucune dépendance transitive. Par exemple, la ville de départ n'est pas recopiée dans `depart` : on "
       "la retrouve par la ligne."])
p("Dans la présentation (diapo 6), on part d'un « cahier du guichet » plat, une ligne par billet avec tout dedans, "
  "et on le découpe étape par étape jusqu'aux tables en 3FN. Savoir refaire ce raisonnement au tableau.")
saut()

# =================================================================== 5. REGLES DE GESTION
doc.add_heading("5. Les règles de gestion", level=1)
p("Chaque règle est imposée **par la base elle-même**. Aucune application, même mal écrite, ne peut la contourner.")
tableau([["Règle", "Contenu", "Mécanisme", "Erreur si violée"],
         ["RG1", "Un siège ne se vend qu'une fois par départ", "UNIQUE (id_depart, siege_actif)", "1062 Duplicate entry"],
         ["RG2", "Le siège doit appartenir au bus du départ", "Trigger avant INSERT", "1644 « RG2 : ... »"],
         ["RG3", "On ne réserve que sur un départ programmé et à venir", "Trigger + procédure", "1644 « RG3 : ... »"],
         ["RG4", "Une réservation non payée expire après 15 minutes", "Procédure + événement chaque minute", "sp_payer refuse"],
         ["RG5", "Le montant payé doit être égal au prix", "Trigger avant INSERT sur paiement", "1644 « RG5 : ... »"],
         ["RG6", "Une réservation ne se supprime jamais, elle s'annule", "Trigger avant DELETE", "1644 « RG6 : ... »"],
         ["RG7", "Remboursement : 90 % si annulé au moins 24 h avant, 50 % sinon, rien si pas payé", "Procédure sp_annuler", "-"],
         ["RG8", "Tout changement de statut est tracé", "Triggers après INSERT et UPDATE", "-"]],
        [1.4, 6.2, 5, 3.9], taille=9.5)

doc.add_heading("5.1 Procédure ou trigger : la différence", level=2)
tableau([["", "Procédure stockée", "Trigger"],
         ["Qui la lance ?", "Nous, avec CALL", "MySQL, automatiquement"],
         ["Attachée à", "Rien (elle a un nom)", "Une table + un événement (INSERT, UPDATE, DELETE)"],
         ["Paramètres", "Oui (IN, OUT)", "Non ; accès à NEW (nouvelle ligne) et OLD (ancienne)"],
         ["Usage chez nous", "Les actions métier : réserver, payer, annuler, expirer", "Les contrôles obligatoires et la traçabilité"]],
        [3, 6.5, 7])
encadre("Si on vous demande « pourquoi pas tout dans des triggers ? »",
        "Les triggers sont invisibles et s'exécutent à chaque ligne. Trop de logique cachée rend la base difficile "
        "à comprendre et plus lente. On les réserve aux contrôles qui doivent être imposés à tout le monde, et on "
        "met les actions métier dans des procédures qu'on appelle clairement.")
p("**Comment ils travaillent ensemble :** `CALL sp_reserver(...)` fait ses vérifications puis un INSERT dans "
  "`reservation`. Cet INSERT réveille le trigger BEFORE INSERT (revérifie RG2 et RG3), puis le trigger AFTER INSERT "
  "(écrit dans `journal_audit`). C'est une double sécurité.")
saut()

# =================================================================== 6. LE COEUR
doc.add_heading("6. Le cœur du projet : empêcher la double vente", level=1)
p("C'est la partie qui rapporte le plus de points et sur laquelle le jury va insister. **Les trois membres doivent "
  "savoir l'expliquer sans notes.**")

doc.add_heading("6.1 Barrière 1 : la colonne siege_actif et la contrainte UNIQUE", level=2)
code("""siege_actif INT GENERATED ALWAYS AS
            (CASE WHEN statut IN ('EN_ATTENTE','CONFIRMEE') THEN id_siege END) STORED,
CONSTRAINT uq_siege_par_depart UNIQUE (id_depart, siege_actif)""")
puces(["Si la réservation est **active** (en attente ou confirmée), `siege_actif` = numéro du siège.",
       "Si elle est **annulée ou expirée**, `siege_actif` = NULL.",
       "MySQL accepte **plusieurs NULL** dans un index UNIQUE. Donc : une seule réservation active par siège et par "
       "départ, mais autant de réservations annulées qu'on veut. **Un siège annulé peut être revendu.**"])
encadre("Pourquoi pas simplement UNIQUE (id_depart, id_siege) ?",
        "Parce qu'un siège annulé ne pourrait plus jamais être revendu sur ce départ : l'ancienne réservation "
        "annulée occuperait la place pour toujours. siege_actif résout ce problème.")

doc.add_heading("6.2 Barrière 2 : le verrou dans sp_reserver", level=2)
p("Ordre des étapes dans la procédure (l'ordre est important, voir 6.4) :")
numeros(["`START TRANSACTION`",
         "**Verrouiller le siège** : `SELECT ... FROM siege WHERE id_siege = ... FOR UPDATE`. Un autre guichet qui veut "
         "le même siège attend ici.",
         "Vérifier le départ : statut PROGRAMME et date future (RG3).",
         "Vérifier que le siège est libre pour ce départ (compte des réservations où `siege_actif` = ce siège).",
         "INSERT de la réservation (les triggers revérifient et tracent), puis `COMMIT`. Le verrou est libéré.",
         "En cas d'erreur : un **EXIT HANDLER** fait `ROLLBACK` et renvoie le message dans le paramètre OUT."])
figure("docs/images/chronologie_concurrence.png", 14.5, "Chronologie du scénario 1 : B attend que A ait fini, puis est refusé")

doc.add_heading("6.3 Pourquoi deux barrières ?", level=2)
p("C'est la **défense en profondeur**. Le verrou donne au guichet un refus propre et compréhensible (« Siège déjà "
  "réservé pour ce départ »). La contrainte UNIQUE protège la base même si un programme oublie le verrou et écrit "
  "directement dans la table : c'est le scénario 2, qui se termine par l'erreur 1062.")

doc.add_heading("6.4 L'histoire du bug (à raconter : c'est un point fort)", level=2)
p("La première version de `sp_reserver` lisait le départ **avant** de verrouiller le siège. En REPEATABLE READ, "
  "la première lecture fixe la « photo » de la transaction. Le deuxième guichet gardait donc une photo prise "
  "**avant** la vente du premier, et ne voyait pas que le siège était pris.")
p("Avec deux fenêtres, on ne voyait rien. **C'est le test de charge à 50 connexions qui l'a révélé :** les refus "
  "venaient de l'erreur UNIQUE (1062) au lieu du contrôle de la procédure. Résultat de la version 1 : 1 vente, 35 "
  "refus par la procédure, 14 refus par UNIQUE. La barrière 1 a sauvé la situation : jamais de doublon.")
p("**Correction :** verrouiller le siège **en premier**. Version corrigée : 1 vente, 49 refus propres, 0 refus par "
  "UNIQUE. L'ancienne version est gardée dans `tests/concurrence/sp_reserver_v1_version_initiale.sql`.")
encadre("À dire au jury",
        "« Ce bug nous a appris concrètement la différence entre une lecture simple, qui lit la photo, et une "
        "lecture verrouillante FOR UPDATE, qui lit la dernière version et bloque les autres. Il montre aussi "
        "pourquoi on a deux barrières. »")

doc.add_heading("6.5 Niveaux d'isolation et interblocage", level=2)
tableau([["Niveau", "Ce qu'on observe (scénario 3)", "Conclusion"],
         ["READ COMMITTED", "A lit 5 places, B vend, A relit : 4", "La valeur change pendant la transaction"],
         ["REPEATABLE READ", "A lit 12, B vend, A relit : 12", "Photo stable ; il faut FOR UPDATE pour voir la vérité"],
         ["SERIALIZABLE", "Les deux lisent puis veulent écrire : ERROR 1213", "Le plus sûr, mais le moins fluide"]],
        [3.4, 7, 6.1])
p("**Notre choix :** on garde REPEATABLE READ (défaut de MySQL) **avec** un verrou ciblé `FOR UPDATE` sur le seul "
  "siège concerné. C'est le meilleur compromis entre sûreté et fluidité. SERIALIZABLE partout bloquerait trop.")
p("**Scénario 4 (interblocage) :** la session 1 verrouille le siège X puis veut Y ; la session 2 verrouille Y puis "
  "veut X. Chacune attend l'autre. InnoDB le détecte, annule l'une des deux (ERROR 1213) et l'écrit dans "
  "`SHOW ENGINE INNODB STATUS` (« WE ROLL BACK TRANSACTION (2) »). **Correction :** toujours verrouiller les "
  "sièges dans le même ordre : `... WHERE id_siege IN (@s, @s2) ORDER BY id_siege FOR UPDATE`.")
saut()

# =================================================================== 7. REQUETES
doc.add_heading("7. Les requêtes avancées (fichier 06)", level=1)
p("Le fichier `sql/06_requetes.sql` contient 18 requêtes (R01 à R18). Chacun doit pouvoir en expliquer **au moins "
  "trois** en détail. Les trois à préparer en priorité :")
tableau([["Requête", "Ce qu'elle fait", "Technique à expliquer"],
         ["R03 Clients fidèles", "Clients avec au moins 160 voyages confirmés (top 10)", "GROUP BY puis HAVING : WHERE filtre les lignes AVANT le regroupement, HAVING filtre les groupes APRÈS"],
         ["R09 Encaissements mensuels", "Total encaissé par mois et évolution en % par rapport au mois précédent", "WITH (CTE) = sous-requête nommée ; LAG() = valeur de la ligne précédente (fonction de fenêtrage)"],
         ["R17 Contrôle d'intégrité", "Cherche un siège vendu deux fois sur un même départ", "GROUP BY + HAVING COUNT(*) > 1. **Doit renvoyer 0 ligne** : c'est la preuve que la solution marche"]],
        [3.4, 5.6, 7.5])
p("Les autres requêtes couvrent ce que demandait la fiche : taux de remplissage, chiffre d'affaires par ligne, "
  "annulations par période, classement des agences (RANK), bus sans départ dans les 7 jours (LEFT JOIN ... IS NULL), etc. "
  "Lisez les commentaires en tête de chaque requête : la technique utilisée y est indiquée.")

# =================================================================== 8. OPTIMISATION
doc.add_heading("8. Optimisation : index et EXPLAIN", level=1)
figure("docs/images/arbre_bplus.png", 14.5, "Un index B+ : on descend de la racine à la bonne feuille au lieu de lire toute la table")
p("**La méthode :** on mesure chaque requête avec `EXPLAIN ANALYZE` (médiane de 7 exécutions), on crée un index, "
  "on remesure. Le script `tests/mesurer_explain.py` refait toutes les mesures.")
tableau([["Requête", "Avant (ms)", "Après (ms)", "Ce qui a changé"],
         ["E1 Réservations à expirer", "49,6", "0,03", "94 149 lignes lues → 1 ; index (statut, date_reservation)"],
         ["E2 Encaissements d'un mois", "55,0", "12,1", "Réécriture SARGable + index (date_paiement, montant)"],
         ["E3 Ventes par agence sur 7 jours", "204", "11,2", "Index couvrant (date_reservation, statut, id_agence)"],
         ["E4 Départs d'une journée", "3,01", "0,77", "Index sur date_heure_depart"],
         ["E5 Historique d'un client", "0,62", "0,54", "Gain faible : la FK avait déjà un index ; le nouveau supprime seulement le tri (esprit critique)"]],
        [4.6, 2, 2, 7.9], taille=9.5)
encadre("À dire au jury",
        "« Un index, c'est le sommaire d'un livre : on va directement à la bonne page. Mais chaque index a un coût : "
        "il prend de la place et ralentit un peu les INSERT. C'est pour ça qu'on n'en a créé que 6, chacun justifié "
        "par une mesure. »")
p("**Question piège sur le partitionnement :** on ne l'a pas utilisé car, dans MySQL, une table partitionnée ne peut "
  "pas avoir de clés étrangères, or nos FK protègent l'intégrité.")

# =================================================================== 9. SECURITE ET SAUVEGARDE
doc.add_heading("9. Sécurité et sauvegarde", level=1)
doc.add_heading("9.1 Les rôles", level=2)
tableau([["Rôle", "Peut faire", "Ne peut pas faire"],
         ["r_guichetier", "Lire les vues ; voir nom et téléphone des clients ; appeler sp_reserver, sp_payer, sp_annuler", "Lire les paiements (1142), lire l'e-mail des clients (1143), modifier une table directement (1142)"],
         ["r_gestionnaire", "Tout lire, statistiques", "Modifier la structure"],
         ["r_admin", "Tout", "-"]],
        [3, 7, 6.5])
p("**Point important :** dans MySQL, une procédure s'exécute par défaut en mode `SQL SECURITY DEFINER`, c'est-à-dire "
  "avec les droits de son créateur. Le guichetier peut donc réserver **uniquement à travers la procédure**, qui applique toutes les règles, "
  "sans avoir le droit d'écrire lui-même dans la table.")
doc.add_heading("9.2 La sauvegarde", level=2)
puces(["`mysqldump --single-transaction` : sauvegarde cohérente **sans bloquer** les ventes (elle lit une photo "
       "REPEATABLE READ de la base).",
       "`--routines --triggers --events` : on sauvegarde aussi les procédures, triggers et l'événement.",
       "**Une sauvegarde non testée ne vaut rien :** `restauration_test.sh` restaure dans une autre base et compare "
       "les 13 tables une par une (0 différence).",
       "**Limite assumée :** pas de restauration à un instant précis (mysqlbinlog absent de l'image Docker). Le RPO "
       "est donc le temps écoulé depuis la dernière sauvegarde."])
saut()

# =================================================================== 10. LA PRESENTATION
doc.add_heading("10. La présentation (15 minutes)", level=1)
p("Chacun présente un bloc de diapositives qui se suivent, environ 5 minutes chacun. Le PowerPoint a des "
  "animations : appuyer sur **Espace** ou **flèche droite** pour faire apparaître chaque élément.")
tableau([["Diapos", "Qui", "Durée", "Message à faire passer"],
         ["1 Titre", "Marc", "0:20", "Se présenter, présenter le groupe et le sujet"],
         ["2 Contexte", "Marc", "0:50", "LittoralExpress vend partout à la fois : agences, relais, en ligne"],
         ["3 Problématique", "Marc", "1:00", "Deux voyageurs, un seul siège. Lire la problématique. Sûreté ET fluidité"],
         ["4 Démarche", "Marc", "0:50", "Cinq étapes, chacune reprend un cours, chaque décision est testée"],
         ["5 Règles de gestion", "Marc", "1:00", "RG1 à RG8 : chaque règle devient un mécanisme de la base"],
         ["6 Normalisation", "Marc", "1:00", "Du cahier du guichet aux tables en 3FN"],
         ["7 MCD", "Marc", "1:00", "Lire le MCD : réservation au centre, cardinalités principales"],
         ["8 MLD et données", "Soter", "1:00", "13 tables, près de 100 000 réservations, données générées et reproductibles"],
         ["9 La solution", "Soter", "1:30", "Les deux barrières : UNIQUE (siege_actif) et FOR UPDATE"],
         ["10 Démonstration", "Soter", "1:00", "Expliquer la chronologie A/B (la démo en direct vient après)"],
         ["11 Isolation et interblocage", "Soter", "1:30", "RC / RR / SERIALIZABLE ; deadlock et sa correction"],
         ["12 Test de charge", "Charles", "1:00", "1 vente / 49 refus ; 50 / 50 en 300 ms : sûr ET fluide"],
         ["13 Optimisation", "Charles", "1:15", "EXPLAIN avant/après, arbre B+, jusqu'à 18 fois plus rapide"],
         ["14 Sécurité et sauvegarde", "Charles", "1:00", "Moindre privilège ; restauration testée ; RPO/RTO"],
         ["15 Bilan", "Charles", "0:55", "Objectif tenu, limites, perspectives ; remercier le jury"]],
        [3.6, 1.6, 1.3, 10], taille=9.5)
p("**Total : environ 14 minutes 30.** On garde 30 secondes de marge. Si on dépasse, raccourcir les diapos 4 et 8.")

doc.add_heading("Conseils pour parler", level=2)
puces(["**Ne pas lire les diapositives.** Elles sont faites pour être lues par le jury ; nous, on explique.",
       "Regarder le jury, pas l'écran. Parler lentement : c'est toujours plus rapide qu'on ne le croit.",
       "Faire des **transitions** entre les membres : « Maintenant que vous avez vu le modèle, Soter va vous montrer "
       "comment on empêche la double vente. »",
       "Toujours revenir à la problématique : « ... et c'est ce qui garantit qu'un siège n'est jamais vendu deux fois. »",
       "Donner les **chiffres** : 1 sur 50, 0 doublon, 18 fois plus rapide, 0 différence. Le jury note les résultats chiffrés.",
       "Celui qui ne parle pas reste attentif et prêt à aider si le jury pose une question sur sa partie."])

# =================================================================== 11. LA DEMONSTRATION
doc.add_heading("11. La démonstration en direct (5 minutes)", level=1)
p("**Matériel :** un ordinateur avec Docker démarré et la base installée le matin. Trois fenêtres déjà ouvertes "
  "**avant** de commencer : deux sessions MySQL côte à côte (A à gauche, B à droite) et un PowerShell. Police "
  "agrandie (Ctrl + molette) pour que le jury puisse lire.")
p("**Qui fait quoi :** Soter tape au clavier pour les étapes 1 et 2, Marc commente à voix haute ; Charles tape et "
  "commente l'étape 3. Ainsi, les trois membres participent à la démonstration.")

doc.add_heading("Étape 1 : deux guichets, le même siège (2 min 30)", level=2)
p("Ouvrir une session MySQL (dans deux fenêtres PowerShell) :")
code("docker exec -it billetterie_mysql mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie")
tableau([["#", "Session A (guichet de Douala)", "Session B (site web)"],
         ["0", "source /projet/tests/concurrence/00_preparation.sql", "source /projet/tests/concurrence/00_preparation.sql"],
         ["1", "START TRANSACTION;", ""],
         ["2", "SELECT * FROM siege WHERE id_siege=@s FOR UPDATE;", ""],
         ["3", "", "CALL sp_reserver(@d,@s,41,1,@id,@msg);\n→ **la fenêtre reste bloquée**"],
         ["4", "INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,40,2,@prix);", "(toujours bloquée)"],
         ["5", "COMMIT;", "se débloque immédiatement"],
         ["6", "", "SELECT @id, @msg;\n→ NULL / Siège déjà réservé pour ce départ"]],
        [0.7, 8.4, 7.4], taille=9)
encadre("Ce que dit Marc pendant ce temps",
        "Étape 0 : « Les deux guichets choisissent le même départ et le même siège. »\n"
        "Étape 2 : « Le guichet A pose un verrou exclusif sur le siège avec FOR UPDATE. »\n"
        "Étape 3 : « Le site web veut le même siège : regardez, il est bloqué, il attend. »\n"
        "Étape 5 : « A valide. Le verrou est libéré, B reprend. »\n"
        "Étape 6 : « B reçoit un refus propre. Il n'y a jamais deux billets pour ce siège. »")
p("**Attention :** ne pas attendre plus de 50 secondes entre l'étape 3 et l'étape 5, sinon B reçoit l'erreur 1205 "
  "(délai d'attente du verrou dépassé). Si ça arrive, ce n'est pas grave : expliquer que c'est le délai de sécurité "
  "d'InnoDB, puis recommencer.")

doc.add_heading("Étape 2 : 50 connexions en même temps (1 min)", level=2)
code("docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh")
p("Montrer à l'écran : **Réussites : 1**, **Refus 'déjà réservé' : 49**, **Réservations actives : 1**, puis "
  "**50 / 50** pour des sièges différents. Dire : « sûr ET fluide : c'est exactement notre problématique. »")

doc.add_heading("Étape 3 : une requête optimisée avec EXPLAIN (1 min 30)", level=2)
p("Dans la session A :")
code("""CALL sp_supprimer_index('reservation','idx_resa_date_statut_agence');
EXPLAIN ANALYZE SELECT id_agence, COUNT(*) FROM reservation
WHERE date_reservation >= NOW() - INTERVAL 7 DAY AND statut='CONFIRMEE' GROUP BY id_agence;

CREATE INDEX idx_resa_date_statut_agence ON reservation (date_reservation, statut, id_agence);
EXPLAIN ANALYZE SELECT id_agence, COUNT(*) FROM reservation
WHERE date_reservation >= NOW() - INTERVAL 7 DAY AND statut='CONFIRMEE' GROUP BY id_agence;""")
p("Montrer : avant, **Table scan** (toute la table, environ 200 ms) ; après, **Covering index range scan** (environ "
  "11 ms). Dire : « MySQL descend dans l'arbre B+ jusqu'à la date de début, lit les feuilles dans l'ordre, et "
  "comme statut et agence sont dans l'index, il ne lit même pas la table. »")
p("Si le jury demande autre chose (sauvegarde, droits, deadlock), les commandes sont dans la fiche mémo (section 15).")
saut()

# =================================================================== 12. PREPARATION TECHNIQUE
doc.add_heading("12. Préparation technique", level=1)
doc.add_heading("12.1 Installer le projet sur son ordinateur (une seule fois)", level=2)
numeros(["Installer **Docker Desktop** (docker.com) et **Git**. Démarrer Docker Desktop et attendre que la "
         "baleine soit stable dans la barre des tâches.",
         "Dans PowerShell, récupérer le projet :"])
code("""git clone https://github.com/MarcDelon/CC-sql2.git
cd CC-sql2""")
numeros(["Démarrer MySQL puis installer la base (environ 1 minute) :"], debut=3)
code("""docker compose up -d
docker exec billetterie_mysql bash /projet/installer.sh""")
p("On doit voir **5 lignes OK** (01 à 05) puis la liste des 13 tables avec leur nombre de lignes. Si le port 3308 "
  "est déjà utilisé sur votre machine, changer `\"3308:3306\"` dans `docker-compose.yml`.")

doc.add_heading("12.2 La veille", level=2)
cases(["Répétition complète chronométrée faite au moins deux fois",
       "L'ordinateur de la démonstration est choisi (et un deuxième prêt en secours)",
       "Docker Desktop se lance sans problème sur ces deux ordinateurs",
       "Le PowerPoint et le rapport PDF sont copiés sur une clé USB **et** sur les deux ordinateurs",
       "Chargeurs, adaptateur HDMI/VGA, souris",
       "Les sorties de secours sont prêtes : dossier `docs/resultats/` (résultats de tous les tests déjà exécutés)",
       "Chacun a relu les sections 6 et 13 de ce guide"])

doc.add_heading("12.3 Le matin de la soutenance", level=2)
p("**Réinstaller la base.** Les dates des départs sont calculées à partir du jour de l'installation : en "
  "réinstallant le matin, on est sûr d'avoir des départs à venir pour la démonstration.")
code("""docker compose up -d
docker exec billetterie_mysql bash /projet/installer.sh
docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh""")
p("Le dernier test sert de vérification : s'il affiche 1 / 49 et 50 / 50, tout fonctionne. Ensuite, ouvrir les "
  "trois fenêtres de la démonstration et ne plus toucher à rien.")

doc.add_heading("12.4 Plan B : si quelque chose ne marche pas", level=2)
tableau([["Problème", "Que faire"],
         ["Docker ne démarre pas", "Passer sur l'ordinateur de secours. Sinon, montrer les sorties enregistrées dans docs/resultats/ et les expliquer : on garde les points de compréhension."],
         ["« Cannot connect » / conteneur arrêté", "`docker compose up -d`, attendre 20 secondes, recommencer"],
         ["Session B bloquée trop longtemps (ERROR 1205)", "Normal après 50 s. Expliquer le délai d'attente d'InnoDB, faire ROLLBACK dans A, recommencer"],
         ["Une fenêtre reste dans une transaction ouverte", "Taper `ROLLBACK;` dans cette fenêtre"],
         ["@d ou @s est NULL", "La base n'a plus de départ à venir : relancer installer.sh (1 minute)"],
         ["sp_supprimer_index n'existe pas", "`source /projet/sql/08_optimisation.sql` puis recommencer"],
         ["Les accents s'affichent mal", "Vérifier `--default-character-set=utf8mb4` dans la commande de connexion"],
         ["On ne sait plus où on en est", "Respirer, le dire calmement au jury, relancer 00_preparation.sql. Un incident bien géré ne coûte rien"]],
        [5.4, 11.1], taille=9.5)

# =================================================================== 13. QUESTIONS
doc.add_heading("13. Les questions probables du jury", level=1)
p("Entraînez-vous à répondre **en 20 à 40 secondes**, avec vos propres mots. Pendant les répétitions, un membre "
  "pose les questions au hasard aux deux autres.")

doc.add_heading("13.1 Choix et problématique", level=2)
tableau([["Question", "Réponse courte"],
         ["Pourquoi MySQL ?", "InnoDB gère les transactions ACID, les verrous de ligne, FOR UPDATE et détecte les interblocages. Gratuit, installé dans nos écoles (Laragon), très documenté. Docker nous donne le même environnement sur toutes les machines."],
         ["Résumez votre solution en une phrase.", "Deux barrières : une contrainte UNIQUE sur les sièges actifs, et un verrou FOR UPDATE sur le seul siège demandé ; sûr et fluide."],
         ["Comment prouvez-vous que ça marche ?", "50 connexions sur le même siège : 1 vente, 49 refus. Et R17 renvoie 0 doublon sur toute la base."],
         ["Où est la fluidité ?", "Le verrou porte sur une seule ligne. 50 ventes de sièges différents passent en 300 ms sans s'attendre."],
         ["Pourquoi ces données sont-elles crédibles ?", "Générées en SQL (CTE récursives) avec des distances calculées entre vraies villes, 25 FCFA/km, des dates relatives au jour de l'installation. Reproductibles à l'identique."]],
        [5, 11.5], taille=9.5)

doc.add_heading("13.2 Modélisation", level=2)
tableau([["Question", "Réponse courte"],
         ["Votre schéma est-il en 3FN ?", "Oui : valeurs atomiques (1FN), pas de dépendance partielle - seule liste_attente a une clé composée et ses attributs dépendent des deux (2FN) - et pas de dépendance transitive (3FN)."],
         ["Le prix dans reservation est-il redondant ?", "Non : c'est le prix payé le jour de la vente ; le tarif de la ligne peut changer ensuite."],
         ["Pourquoi pas de capacité dans bus ?", "Elle se calcule en comptant les sièges ; la stocker créerait une redondance (vue v_capacite_bus)."],
         ["Pourquoi un siège est-il lié au bus et pas au départ ?", "Les sièges sont physiques : ils appartiennent au bus. Un départ utilise un bus, donc ses sièges (vérifié par RG2)."],
         ["Que signifie la cardinalité 1,1 entre réservation et paiement ?", "Côté paiement : un paiement concerne exactement une réservation. Côté réservation : 0,1, car elle peut ne pas être payée. D'où la contrainte UNIQUE sur la FK de paiement."],
         ["Différence entre MCD et MLD ?", "Le MCD décrit les données (entités, associations) sans technique ; le MLD les traduit en tables avec clés primaires et étrangères."]],
        [5, 11.5], taille=9.5)

doc.add_heading("13.3 Concurrence et transactions", level=2)
tableau([["Question", "Réponse courte"],
         ["Pourquoi siege_actif ?", "UNIQUE (id_depart, id_siege) empêcherait de revendre un siège annulé. siege_actif vaut NULL pour une réservation annulée ; MySQL accepte plusieurs NULL dans un UNIQUE."],
         ["FOR UPDATE suffit, pourquoi aussi UNIQUE ?", "Défense en profondeur : si un programme oublie le verrou (scénario 2), le schéma refuse quand même (erreur 1062)."],
         ["Différence RR / RC ?", "REPEATABLE READ garde la même photo toute la transaction ; READ COMMITTED relit la dernière version validée à chaque requête."],
         ["Pourquoi pas SERIALIZABLE partout ?", "Sûr, mais les lectures posent des verrous : plus d'attentes et d'interblocages, donc moins fluide (scénario 3)."],
         ["Qu'est-ce qu'un interblocage ? Comment l'éviter ?", "Deux transactions qui s'attendent mutuellement ; InnoDB annule la moins coûteuse. On l'évite en verrouillant toujours dans le même ordre."],
         ["Que se passe-t-il si le serveur tombe pendant une réservation ?", "Atomicité : la transaction non validée est annulée au redémarrage. Durabilité : ce qui est validé est conservé (journal InnoDB)."],
         ["Qu'avez-vous appris en faisant le projet ?", "L'histoire du bug de la version 1 (section 6.4) : lecture simple contre lecture verrouillante."],
         ["Que fait le paramètre OUT p_message ?", "Il renvoie le résultat au programme appelant : « OK ... » ou le message d'erreur récupéré par GET DIAGNOSTICS dans l'EXIT HANDLER."]],
        [5, 11.5], taille=9.5)

doc.add_heading("13.4 Performances, sécurité, sauvegarde", level=2)
tableau([["Question", "Réponse courte"],
         ["Qu'est-ce qu'un arbre B+ ?", "Arbre équilibré : les nœuds internes guident la recherche, les feuilles contiennent les clés triées et sont chaînées, ce qui permet de lire une plage. Profondeur faible, même pour des millions de lignes."],
         ["Pourquoi pas un index sur chaque colonne ?", "Chaque index prend de la place et ralentit les INSERT/UPDATE. On n'en crée que si une mesure le justifie."],
         ["L'ordre des colonnes d'un index compte-t-il ?", "Oui : l'index est trié par la première colonne, puis la deuxième. Il faut commencer par la colonne filtrée par la requête."],
         ["Requête SARGable ?", "La colonne filtrée n'est pas transformée par une fonction. E2 : DATE_FORMAT(date) remplacé par une plage de dates, l'index devient utilisable."],
         ["Pourquoi E5 n'a presque rien gagné ?", "La clé étrangère sur id_client avait déjà un index ; le nouvel index (id_client, date) évite seulement le tri (filesort). On le dit honnêtement : c'est de l'esprit critique."],
         ["RPO / RTO ?", "RPO : données qu'on accepte de perdre (3 ventes dans notre scénario). RTO : durée de remise en service (51,8 s)."],
         ["Pourquoi --single-transaction ?", "La sauvegarde lit une photo cohérente de la base sans bloquer les ventes en cours."],
         ["Comment le guichetier réserve-t-il sans droit d'écriture ?", "Par défaut, une procédure MySQL est en SQL SECURITY DEFINER : elle s'exécute avec les droits de son créateur. Il ne peut écrire qu'à travers elles."]],
        [5, 11.5], taille=9.5)

doc.add_heading("13.5 Si vous ne connaissez pas la réponse", level=2)
puces(["Ne pas inventer. Dire : « Je ne suis pas sûr ; ce que je sais, c'est que... » puis relier à ce qu'on connaît.",
       "Un camarade peut compléter : « Si vous permettez, j'ajoute que... ». Mais laisser d'abord répondre celui qui est interrogé : les questions individuelles comptent pour sa note.",
       "Si la question porte sur une ligne de code : ouvrir le fichier et l'expliquer à voix haute, ligne par ligne. "
       "C'est mieux qu'une réponse de mémoire approximative.",
       "Une limite reconnue vaut mieux qu'une faiblesse cachée : nos limites sont écrites dans le rapport (section 9.3)."])
saut()

# =================================================================== 14. CODES D'ERREUR
doc.add_heading("14. Les codes d'erreur à reconnaître", level=1)
p("Pendant la démonstration, la plupart des erreurs sont **voulues** : elles prouvent que la base se défend. Il "
  "faut savoir dire immédiatement ce que chaque code signifie.")
tableau([["Code", "Signification", "Quand on le voit"],
         ["1062", "Valeur en double dans un index UNIQUE", "Scénario 2 : deuxième réservation active du même siège"],
         ["1142", "Commande refusée sur une table (droits)", "Le guichetier lit paiement ou fait un UPDATE"],
         ["1143", "Commande refusée sur une colonne (droits)", "Le guichetier lit client.email"],
         ["1205", "Délai d'attente du verrou dépassé (50 s)", "Une session attend trop longtemps un verrou"],
         ["1213", "Interblocage détecté, transaction annulée", "Scénario 3 (SERIALIZABLE) et scénario 4"],
         ["1370", "Droit EXECUTE refusé sur une procédure", "Après REVOKE EXECUTE au guichetier"],
         ["1452", "Clé étrangère : la ligne référencée n'existe pas", "Départ sur une ligne inexistante"],
         ["1644", "Erreur levée par SIGNAL dans un trigger ou une procédure", "RG2, RG3, RG5, RG6"],
         ["3819", "Contrainte CHECK violée", "Ligne Douala-Douala, téléphone mal formé"]],
        [1.5, 7, 8], taille=10)

# =================================================================== AUTO-EVALUATION
doc.add_heading("Auto-évaluation : suis-je prêt ?", level=2)
p("Cochez seulement si vous savez le faire **sans regarder vos notes**.")
cases(["Je sais énoncer la problématique et la solution en deux barrières",
       "Je sais expliquer siege_actif et pourquoi les NULL sont importants",
       "Je sais dérouler le scénario 1 étape par étape, et dire pourquoi B attend",
       "Je sais raconter l'histoire du bug de la version 1",
       "Je sais définir 1FN, 2FN, 3FN et DF transitive, avec un exemple du projet",
       "Je sais lire le MCD et expliquer trois cardinalités",
       "Je sais la différence entre procédure et trigger, avec un exemple de chaque",
       "Je sais comparer READ COMMITTED, REPEATABLE READ et SERIALIZABLE",
       "Je sais ce qu'est un interblocage et comment on l'évite",
       "Je sais expliquer un arbre B+ et un index couvrant",
       "Je sais expliquer R03, R09 et R17",
       "Je sais définir RPO et RTO et donner nos chiffres",
       "Je sais pourquoi le guichetier peut réserver sans droit d'écriture",
       "J'ai fait toute la démonstration seul sur mon ordinateur au moins une fois"])
saut()

# =================================================================== 15. FICHE MEMO
doc.add_heading("15. Fiche mémo des commandes", level=1)
p("À imprimer et garder à côté de l'ordinateur le jour J.")
doc.add_heading("Dans PowerShell", level=3)
code("""docker compose up -d                                                    # démarrer MySQL
docker exec billetterie_mysql bash /projet/installer.sh                 # (ré)installer la base
docker exec -it billetterie_mysql mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie
docker exec -it billetterie_mysql mysql -uguichet_douala -pGuichet#2026 --default-character-set=utf8mb4 billetterie

docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh     # 50 connexions
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario2.sh     # UNIQUE (1062)
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario3.sh     # isolation
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario4.sh     # interblocage
docker exec billetterie_mysql bash /projet/sauvegarde/sauvegarde_complete.sh
docker exec billetterie_mysql bash /projet/sauvegarde/restauration_test.sh""", taille=8)
doc.add_heading("Dans une session MySQL", level=3)
code("""source /projet/tests/concurrence/00_preparation.sql      -- choisit @d (départ), @s et @s2 (sièges), @prix
CALL sp_reserver(@d, @s, 10, 2, @id, @msg);  SELECT @id, @msg;
CALL sp_payer(@id, 'MTN_MOMO', @msg);        SELECT @msg;
CALL sp_annuler(@id, 'Voyage reporté', @rb, @msg);  SELECT @rb, @msg;
SELECT * FROM v_billet WHERE id_reservation = @id\\G
SELECT * FROM journal_audit ORDER BY id_audit DESC LIMIT 3;

DELETE FROM reservation WHERE id_reservation = 1;       -- refusé : RG6
SHOW EVENTS;                                            -- expiration chaque minute (RG4)
SHOW ENGINE INNODB STATUS\\G                             -- dernier interblocage
source /projet/sql/06_requetes.sql                      -- les 18 requêtes
source /projet/sql/07_transactions.sql                  -- COMMIT, ROLLBACK, SAVEPOINT
ROLLBACK;                                               -- si une fenêtre reste bloquée""", taille=8)
doc.add_heading("Où trouver quoi dans le dépôt", level=3)
tableau([["Dossier ou fichier", "Contenu"],
         ["sql/01 à 05", "Schéma, données, vues, procédures et triggers, sécurité (installés par installer.sh)"],
         ["sql/06, 07, 08", "Requêtes, transactions, optimisation"],
         ["tests/concurrence/", "Scénarios 1 à 4 (fiches .md et scripts auto), test de charge, version 1 du bug"],
         ["sauvegarde/", "Sauvegarde, restauration de test, scénario de suppression accidentelle"],
         ["docs/resultats/", "Sorties de tous les tests déjà exécutés (plan B)"],
         ["docs/GUIDE_TESTS_SOUTENANCE.md", "Toutes les démonstrations possibles, en détail"]],
        [5.5, 11], taille=9.5)

doc.save(SORTIE)
print("Guide écrit :", SORTIE)
