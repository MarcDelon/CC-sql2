"""
Figures complémentaires du rapport (noir et blanc) :
  - arbre B+ de l'index idx_resa_statut_date
  - chronologie du scénario de concurrence n°1 (deux guichets, un siège)

    python docs/sources/dessiner_figures.py
"""
import os
import subprocess

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
POLICE = 'font-family="Arial, Helvetica, sans-serif"'


def exporter(nom, svg, w, h, zoom=2):
    chemin = os.path.abspath(f"docs/images/{nom}.svg")
    open(chemin, "w", encoding="utf-8").write(svg)
    subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars",
                    f"--force-device-scale-factor={zoom}", f"--window-size={w},{h}",
                    f"--screenshot={os.path.abspath(f'docs/images/{nom}.png')}",
                    "file:///" + chemin.replace(os.sep, "/")], check=True, capture_output=True)


def noeud(x, y, cles, largeur_case=118, h=34, gras=False):
    out = []
    for i, c in enumerate(cles):
        out.append(f'<rect x="{x + i * largeur_case}" y="{y}" width="{largeur_case}" height="{h}" '
                   f'fill="#FFFFFF" stroke="#000" stroke-width="1.3"/>')
        out.append(f'<text x="{x + i * largeur_case + largeur_case / 2}" y="{y + 22}" font-size="13" '
                   f'text-anchor="middle"{" font-weight=\"bold\"" if gras else ""}>{c}</text>')
    return out


def arbre_bplus():
    W, H = 1300, 560
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" {POLICE}>',
         f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
         '<defs><marker id="f" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
         '<path d="M0,0 L10,4 L0,8 z" fill="#000"/></marker></defs>']
    # racine
    o += noeud(530, 30, ["(CONFIRMEE, 15/09)"], 240)
    o.append('<text x="790" y="52" font-size="13">racine</text>')
    # noeuds internes
    o += noeud(170, 150, ["(ANNULEE, 20/08)"], 200)
    o += noeud(890, 150, ["(EXPIREE, 01/11)"], 200)
    o.append('<text x="1100" y="172" font-size="13">noeuds internes</text>')
    for x2 in (270, 990):
        o.append(f'<line x1="650" y1="64" x2="{x2}" y2="150" stroke="#000" stroke-width="1.2" marker-end="url(#f)"/>')
    # feuilles
    feuilles = [
        (20, ["ANNULEE 02/06", "ANNULEE 19/08"]),
        (330, ["ANNULEE 21/08", "CONFIRMEE 03/06"]),
        (660, ["EN_ATTENTE 12/12", "EXPIREE 03/06"]),
        (970, ["EXPIREE 02/11", "EXPIREE 11/12"]),
    ]
    for (x, cles) in feuilles:
        o += noeud(x, 300, cles, 140)
    parents = [(270, 0), (270, 1), (990, 2), (990, 3)]
    for (px, i) in parents:
        fx = feuilles[i][0] + 140
        o.append(f'<line x1="{px}" y1="184" x2="{fx}" y2="300" stroke="#000" stroke-width="1.2" marker-end="url(#f)"/>')
    # chaînage des feuilles
    for i in range(3):
        x1 = feuilles[i][0] + 280
        x2 = feuilles[i + 1][0]
        o.append(f'<line x1="{x1}" y1="317" x2="{x2}" y2="317" stroke="#000" stroke-width="1.2" '
                 f'stroke-dasharray="5,3" marker-end="url(#f)"/>')
    o.append('<text x="20" y="360" font-size="13">feuilles chaînées et triées : (statut, date_reservation) + identifiant de la réservation</text>')
    # flèche de recherche
    o.append('<text x="20" y="420" font-size="14" font-weight="bold">Requête E1 : statut = \'EN_ATTENTE\' AND date_reservation &lt; NOW() - 15 min</text>')
    o.append('<text x="20" y="446" font-size="13">1. Racine : (EN_ATTENTE, ...) &gt; (CONFIRMEE, 15/09) dans l\'ordre de l\'index : on descend à droite.</text>')
    o.append('<text x="20" y="470" font-size="13">2. Nœud interne : (EN_ATTENTE, ...) &lt; (EXPIREE, 01/11) : on suit le pointeur de gauche.</text>')
    o.append('<text x="20" y="494" font-size="13">3. Feuille : on lit les entrées EN_ATTENTE dans l\'ordre et on s\'arrête dès que le statut change.</text>')
    o.append('<text x="20" y="518" font-size="13">Coût : 3 pages lues au lieu de 94 000 lignes parcourues (balayage complet sans index).</text>')
    o.append('</svg>')
    exporter("arbre_bplus", "\n".join(o), W, H)


def chronologie():
    W, H = 1200, 520
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" {POLICE}>',
         f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
         '<defs><marker id="f" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
         '<path d="M0,0 L10,4 L0,8 z" fill="#000"/></marker></defs>']
    o.append('<text x="300" y="30" font-size="16" font-weight="bold" text-anchor="middle">Session A - guichet Douala</text>')
    o.append('<text x="900" y="30" font-size="16" font-weight="bold" text-anchor="middle">Session B - vente en ligne</text>')
    o.append('<line x1="80" y1="50" x2="80" y2="490" stroke="#000" stroke-width="1.5" marker-end="url(#f)"/>')
    o.append('<text x="40" y="500" font-size="13">temps</text>')
    etapes = [
        (80, "A", "START TRANSACTION"),
        (130, "A", "SELECT ... FROM siege WHERE id_siege = 4824 FOR UPDATE   (verrou X obtenu)"),
        (190, "B", "CALL sp_reserver(...) : FOR UPDATE sur le même siège"),
        (230, "B", "en attente du verrou ..."),
        (290, "A", "INSERT INTO reservation (...)"),
        (340, "A", "COMMIT   (verrou libéré)"),
        (390, "B", "verrou obtenu, contrôle : siège déjà pris"),
        (440, "B", "ROLLBACK -> message « Siège déjà réservé pour ce départ »"),
    ]
    for y, s, t in etapes:
        x = 110 if s == "A" else 610
        o.append(f'<line x1="76" y1="{y - 5}" x2="84" y2="{y - 5}" stroke="#000"/>')
        o.append(f'<rect x="{x}" y="{y - 24}" width="{560 if s == "A" else 560}" height="32" fill="#FFFFFF" '
                 f'stroke="#000" stroke-width="1"{" stroke-dasharray=\"4,3\"" if "attente" in t else ""}/>')
        o.append(f'<text x="{x + 10}" y="{y - 3}" font-size="13">{t}</text>')
    o.append('<line x1="595" y1="214" x2="595" y2="370" stroke="#000" stroke-width="2" stroke-dasharray="6,4"/>')
    o.append('</svg>')
    exporter("chronologie_concurrence", "\n".join(o), W, H)


if __name__ == "__main__":
    arbre_bplus()
    chronologie()
    print("Figures exportées")
