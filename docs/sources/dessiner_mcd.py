"""
Dessine le MCD (formalisme Merise, présentation inspirée de WinDesign)
et l'exporte en SVG + PNG.

    python docs/sources/dessiner_mcd.py

Produit :
  docs/images/mcd.svg / mcd.png            (version couleur, pour la présentation)
  docs/images/mcd_nb.svg / mcd_nb.png      (version noir et blanc, pour le rapport)
"""
import math

LARGEUR, HAUTEUR = 1800, 1260
W = 240              # largeur d'une entité
H_TITRE = 28         # hauteur du bandeau de titre
H_LIGNE = 19         # hauteur d'une ligne d'attribut

# --- Entités : nom -> (x, y, identifiant, [attributs]) --------------------
ENTITES = {
    "AGENCE": (40, 40, "id_agence", ["nom_agence", "type_point", "telephone", "date_ouverture"]),
    "VILLE": (620, 40, "code_ville", ["nom_ville", "region"]),
    "LIGNE": (1100, 40, "id_ligne", ["code_ligne", "distance_km", "duree_minutes", "prix_base"]),
    "PAIEMENT": (40, 440, "id_paiement", ["montant", "mode_paiement", "reference", "date_paiement"]),
    "RESERVATION": (600, 440, "id_reservation", ["date_reservation", "prix", "statut"]),
    "DEPART": (1060, 440, "id_depart", ["date_heure_depart", "statut"]),
    "BUS": (1530, 440, "id_bus", ["immatriculation", "marque", "date_mise_service", "etat"]),
    "ANNULATION": (40, 820, "id_annulation", ["date_annulation", "motif", "initiateur"]),
    "CLIENT": (900, 780, "id_client", ["nom", "prenom", "telephone", "email",
                                        "date_naissance", "date_inscription"]),
    "REMBOURSEMENT": (40, 1100, "id_remboursement", ["montant", "date_remboursement", "statut"]),
    "SIEGE": (1530, 1000, "id_siege", ["numero_siege"]),
}

# --- Associations : nom -> (cx, cy, [attributs], [(entité, cardinalité)]) --
ASSOCIATIONS = {
    "SITUER": (450, 105, [], [("AGENCE", "1,1"), ("VILLE", "0,n")]),
    "PARTIR_DE": (980, 72, [], [("VILLE", "0,n"), ("LIGNE", "1,1")]),
    "ARRIVER_A": (980, 168, [], [("VILLE", "0,n"), ("LIGNE", "1,1")]),
    "VENDRE": (470, 300, [], [("AGENCE", "0,n"), ("RESERVATION", "1,1")]),
    "REGLER": (440, 510, [], [("PAIEMENT", "1,1"), ("RESERVATION", "0,1")]),
    "ANNULER": (440, 740, [], [("RESERVATION", "0,1"), ("ANNULATION", "1,1")]),
    "DONNER_LIEU": (160, 1020, [], [("ANNULATION", "0,1"), ("REMBOURSEMENT", "1,1")]),
    "EFFECTUER": (870, 683, [], [("RESERVATION", "1,1"), ("CLIENT", "0,n")]),
    "CONCERNER": (950, 492, [], [("RESERVATION", "1,1"), ("DEPART", "0,n")]),
    "DESSERVIR": (1190, 330, [], [("LIGNE", "0,n"), ("DEPART", "1,1")]),
    "AFFECTER": (1415, 492, [], [("DEPART", "1,1"), ("BUS", "0,n")]),
    "COMPORTER": (1650, 800, [], [("BUS", "1,n"), ("SIEGE", "1,1")]),
    "OCCUPER": (780, 1160, [], [("RESERVATION", "1,1"), ("SIEGE", "0,n")]),
    "ATTENDRE": (1330, 690, ["date_demande", "statut"], [("CLIENT", "0,n"), ("DEPART", "0,n")]),
}

# petits décalages manuels de certaines cardinalités (lisibilité)
AJUST = {("VENDRE", "RESERVATION"): (-22, -6)}

STYLES = {
    "couleur": dict(titre_fond="#D6E4F0", corps_fond="#FFFFFF", trait="#1F3A5F",
                    asso_fond="#FFF6D5", asso_trait="#7A5C00", lien="#333333",
                    texte="#000000", card="#B00000"),
    "nb": dict(titre_fond="#E6E6E6", corps_fond="#FFFFFF", trait="#000000",
               asso_fond="#FFFFFF", asso_trait="#000000", lien="#000000",
               texte="#000000", card="#000000"),
}


def boite(nom):
    x, y, ident, attrs = ENTITES[nom]
    h = H_TITRE + (len(attrs) + 1) * H_LIGNE + 10
    return x, y, W, h


def centre(nom):
    x, y, w, h = boite(nom)
    return x + w / 2, y + h / 2


def intersection_rect(cx, cy, tx, ty, x, y, w, h):
    """Point où le segment (centre de l'entité -> cible) sort du rectangle."""
    dx, dy = tx - cx, ty - cy
    t_vals = []
    if dx:
        t_vals += [((x - cx) / dx), ((x + w - cx) / dx)]
    if dy:
        t_vals += [((y - cy) / dy), ((y + h - cy) / dy)]
    t = min(v for v in t_vals if v > 0)
    return cx + dx * t, cy + dy * t


def dimensions_asso(nom, attrs):
    rx = max(62, 6 + 4.6 * max(len(nom), *(len(a) for a in attrs)) if attrs else 6 + 4.9 * len(nom))
    ry = 24 if not attrs else 22 + 10 * len(attrs)
    return rx, ry


def svg(style):
    s = STYLES[style]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGEUR}" height="{HAUTEUR}" '
           f'viewBox="0 0 {LARGEUR} {HAUTEUR}" font-family="Arial, Helvetica, sans-serif">',
           f'<rect width="{LARGEUR}" height="{HAUTEUR}" fill="#FFFFFF"/>']
    cartes = []
    # 1) liens + cardinalités (dessinés en premier, sous les boîtes)
    for nom, (ax, ay, attrs, pattes) in ASSOCIATIONS.items():
        for ent, card in pattes:
            cx, cy = centre(ent)
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ax}" y2="{ay}" '
                       f'stroke="{s["lien"]}" stroke-width="1.3"/>')
            px, py = intersection_rect(cx, cy, ax, ay, *boite(ent))
            d = math.hypot(ax - px, ay - py)
            ux, uy = (ax - px) / d, (ay - py) / d
            # position du texte : 16 px le long du lien, décalé perpendiculairement
            sg = -1 if (ux < -0.2 or (uy < -0.5 and ux < 0)) else 1
            lx, ly = px + ux * 22 - sg * uy * 13, py + uy * 22 + sg * ux * 13
            nx, ny = AJUST.get((nom, ent), (0, 0))
            lx, ly = lx + nx, ly + ny
            cartes.append(f'<text x="{lx:.1f}" y="{ly + 4:.1f}" font-size="13" '
                          f'text-anchor="middle" fill="{s["card"]}" stroke="#FFFFFF" '
                          f'stroke-width="3" paint-order="stroke">{card}</text>')
    # 2) entités
    for nom, (x, y, ident, attrs) in ENTITES.items():
        _, _, w, h = boite(nom)
        out.append(f'<rect x="{x + 3}" y="{y + 3}" width="{w}" height="{h}" fill="#BBBBBB"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{s["corps_fond"]}" '
                   f'stroke="{s["trait"]}" stroke-width="1.4"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{H_TITRE}" fill="{s["titre_fond"]}" '
                   f'stroke="{s["trait"]}" stroke-width="1.4"/>')
        out.append(f'<text x="{x + w / 2}" y="{y + 19}" font-size="14" font-weight="bold" '
                   f'text-anchor="middle" fill="{s["texte"]}">{nom}</text>')
        ty = y + H_TITRE + 17
        out.append(f'<text x="{x + 10}" y="{ty}" font-size="13" fill="{s["texte"]}" '
                   f'>{ident}</text>')
        lw = 6.8 * len(ident)
        out.append(f'<line x1="{x + 10}" y1="{ty + 2.5}" x2="{x + 10 + lw:.0f}" y2="{ty + 2.5}" '
                   f'stroke="{s["texte"]}" stroke-width="1"/>')
        for a in attrs:
            ty += H_LIGNE
            out.append(f'<text x="{x + 10}" y="{ty}" font-size="13" fill="{s["texte"]}">{a}</text>')
    # 3) associations (ellipses)
    for nom, (ax, ay, attrs, _) in ASSOCIATIONS.items():
        rx, ry = dimensions_asso(nom, attrs)
        out.append(f'<ellipse cx="{ax + 2}" cy="{ay + 2}" rx="{rx}" ry="{ry}" fill="#CCCCCC"/>')
        out.append(f'<ellipse cx="{ax}" cy="{ay}" rx="{rx}" ry="{ry}" fill="{s["asso_fond"]}" '
                   f'stroke="{s["asso_trait"]}" stroke-width="1.4"/>')
        if attrs:
            top = ay - ry + 22
            out.append(f'<text x="{ax}" y="{top}" font-size="13" font-weight="bold" '
                       f'text-anchor="middle" fill="{s["texte"]}">{nom}</text>')
            out.append(f'<line x1="{ax - rx * 0.86:.1f}" y1="{top + 6}" x2="{ax + rx * 0.86:.1f}" '
                       f'y2="{top + 6}" stroke="{s["asso_trait"]}" stroke-width="1"/>')
            for i, a in enumerate(attrs):
                out.append(f'<text x="{ax}" y="{top + 23 + i * 17}" font-size="12.5" '
                           f'text-anchor="middle" fill="{s["texte"]}">{a}</text>')
        else:
            out.append(f'<text x="{ax}" y="{ay + 5}" font-size="13" font-weight="bold" '
                       f'text-anchor="middle" fill="{s["texte"]}">{nom}</text>')
    out += cartes  # cardinalités par-dessus les boîtes
    # cartouche
    out.append(f'<text x="{LARGEUR - 20}" y="{HAUTEUR - 18}" font-size="12" text-anchor="end" '
               f'fill="#444444">MCD - Billetterie LittoralExpress - formalisme Merise</text>')
    out.append('</svg>')
    return "\n".join(out)


EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def exporter(nom_fichier, contenu, zoom=2):
    """Écrit le SVG puis le convertit en PNG avec Edge sans interface (police Arial)."""
    import os
    import subprocess
    chemin_svg = os.path.abspath(f"docs/images/{nom_fichier}.svg")
    open(chemin_svg, "w", encoding="utf-8").write(contenu)
    subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars",
                    f"--force-device-scale-factor={zoom}",
                    f"--window-size={LARGEUR},{HAUTEUR}",
                    f"--screenshot={os.path.abspath(f'docs/images/{nom_fichier}.png')}",
                    "file:///" + chemin_svg.replace(os.sep, "/")],
                   check=True, capture_output=True)


if __name__ == "__main__":
    exporter("mcd", svg("couleur"))
    exporter("mcd_nb", svg("nb"))
    print("MCD exporté dans docs/images/")
