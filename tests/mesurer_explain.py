"""
Mesure des 5 requêtes E1..E5 avant / après création des index.

Usage (depuis la racine du projet, le conteneur Docker étant démarré) :
    python tests/mesurer_explain.py

Pour chaque requête :
  - EXPLAIN classique : type d'accès, index utilisé, lignes estimées, Extra ;
  - EXPLAIN ANALYZE exécuté 7 fois : on garde la MEDIANE du temps réel ;
  - nombre de lignes lues par InnoDB (compteur Innodb_rows_read).
Le résultat est écrit dans docs/mesures_explain.md (tableau du rapport).
"""
import re
import statistics
import subprocess

CONTENEUR = "billetterie_mysql"
MYSQL = ["docker", "exec", "-i", CONTENEUR, "mysql", "-uroot", "-proot2026",
         "--default-character-set=utf8mb4", "billetterie", "-N", "-s", "-r"]
REPETITIONS = 7

REQUETES = {
    "E1 Réservations à expirer": (
        "SELECT id_reservation FROM reservation WHERE statut = 'EN_ATTENTE' "
        "AND date_reservation < NOW() - INTERVAL 15 MINUTE",
        None),
    "E2 Encaissements du mois précédent": (
        "SELECT SUM(montant) FROM paiement WHERE DATE_FORMAT(date_paiement, '%Y-%m') "
        "= DATE_FORMAT(CURDATE() - INTERVAL 1 MONTH, '%Y-%m')",
        "SELECT SUM(montant) FROM paiement WHERE date_paiement >= "
        "DATE_FORMAT(CURDATE() - INTERVAL 1 MONTH, '%Y-%m-01') "
        "AND date_paiement < DATE_FORMAT(CURDATE(), '%Y-%m-01')"),
    "E3 Ventes par point de vente (7 jours)": (
        "SELECT id_agence, COUNT(*) FROM reservation WHERE date_reservation >= "
        "NOW() - INTERVAL 7 DAY AND statut = 'CONFIRMEE' GROUP BY id_agence",
        None),
    "E4 Remplissage des départs de demain": (
        "SELECT d.id_depart, d.date_heure_depart, COUNT(r.id_reservation) FROM depart d "
        "LEFT JOIN reservation r ON r.id_depart = d.id_depart AND r.statut = 'CONFIRMEE' "
        "WHERE d.date_heure_depart >= CURDATE() + INTERVAL 1 DAY AND d.date_heure_depart "
        "< CURDATE() + INTERVAL 2 DAY GROUP BY d.id_depart, d.date_heure_depart",
        None),
    "E5 Historique d'un client (tri)": (
        "SELECT id_reservation, id_depart, date_reservation, statut FROM reservation "
        "WHERE id_client = 123 ORDER BY date_reservation DESC LIMIT 20",
        None),
}

INDEX = [
    ("reservation", "idx_resa_statut_date", "(statut, date_reservation)"),
    ("paiement", "idx_paiement_date_montant", "(date_paiement, montant)"),
    ("reservation", "idx_resa_date_statut_agence", "(date_reservation, statut, id_agence)"),
    ("depart", "idx_depart_date", "(date_heure_depart)"),
    ("reservation", "idx_resa_depart_statut", "(id_depart, statut)"),
    ("reservation", "idx_resa_client_date", "(id_client, date_reservation)"),
]


def sql(texte):
    r = subprocess.run(MYSQL, input=texte, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout


def explain_classique(requete):
    sortie = subprocess.run(
        ["docker", "exec", "-i", CONTENEUR, "mysql", "-uroot", "-proot2026",
         "--default-character-set=utf8mb4", "billetterie", "-B"],
        input="EXPLAIN " + requete + ";", capture_output=True, text=True,
        encoding="utf-8").stdout.strip().splitlines()
    entetes = sortie[0].split("\t")
    lignes = [dict(zip(entetes, l.split("\t"))) for l in sortie[1:]]
    return [(l["table"], l["type"], l["key"], l["rows"], l["Extra"]) for l in lignes]


def mesurer(requete):
    temps = []
    for _ in range(REPETITIONS):
        sortie = sql("EXPLAIN ANALYZE " + requete + ";")
        m = re.search(r"actual time=[\d.]+\.\.([\d.]+)", sortie)
        temps.append(float(m.group(1)))
    lus = sql(
        "SELECT variable_value FROM performance_schema.session_status "
        "WHERE variable_name='Innodb_rows_read' INTO @a; "
        + requete + ";"
        "SELECT variable_value - @a FROM performance_schema.session_status "
        "WHERE variable_name='Innodb_rows_read';").strip().splitlines()[-1]
    return statistics.median(temps), int(float(lus))


def index_present():
    for table, nom, _ in INDEX:
        sql(f"CALL sp_supprimer_index('{table}', '{nom}');")


def main():
    # crée la procédure sp_supprimer_index (et les index) si le fichier 08 n'a pas été joué
    sql(open("sql/08_optimisation.sql", encoding="utf-8").read())
    index_present()
    sql("ANALYZE TABLE reservation, paiement, depart;")
    avant = {}
    for nom, (req, _) in REQUETES.items():
        avant[nom] = (mesurer(req), explain_classique(req))
    for table, nom, cols in INDEX:
        sql(f"CREATE INDEX {nom} ON {table} {cols};")
    sql("ANALYZE TABLE reservation, paiement, depart;")
    apres = {}
    for nom, (req, reecrite) in REQUETES.items():
        r = reecrite or req
        apres[nom] = (mesurer(r), explain_classique(r))

    lignes = ["# Mesures EXPLAIN ANALYZE avant / après optimisation", "",
              f"Médiane de {REPETITIONS} exécutions, MySQL 8.0, ~94 000 réservations.", "",
              "| Requête | Temps avant (ms) | Temps après (ms) | Gain | Lignes lues avant | Lignes lues après |",
              "|---|---:|---:|---:|---:|---:|"]
    for nom in REQUETES:
        (ta, la), _ = avant[nom]
        (tp, lp), _ = apres[nom]
        gain = f"x{ta / tp:.0f}" if tp > 0 else "-"
        lignes.append(f"| {nom} | {ta:.2f} | {tp:.2f} | {gain} | {la} | {lp} |")
    lignes += ["", "## Plans (EXPLAIN classique)", ""]
    for nom in REQUETES:
        lignes.append(f"### {nom}")
        for titre, plan in (("Avant", avant[nom][1]), ("Après", apres[nom][1])):
            for t, typ, key, rows, extra in plan:
                lignes.append(f"- {titre} : table `{t}`, type `{typ}`, index `{key}`, "
                              f"lignes estimées {rows}, Extra : {extra}")
        lignes.append("")
    open("docs/mesures_explain.md", "w", encoding="utf-8").write("\n".join(lignes))
    print("\n".join(lignes))


if __name__ == "__main__":
    main()
