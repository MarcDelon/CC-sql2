# Billetterie LittoralExpress — Projet 8 (Base de données)

Projet d'évaluation du cours **Base de données relationnelles, langage SQL et structure de données II**
Keyce Informatique et IA — IUGEE, campus de Douala-Bonapriso — Enseignant : **M. TOBOU Patrick**
Dépôt GitHub : https://github.com/MarcDelon/CC-SQL

Groupe :
- NZENANG TCHOUANTCHEU Marc Delon
- YOUP YOUP Soter Auton
- NYEMECK Charles Stéphane

## Problématique

> Comment empêcher la vente simultanée d'un même siège par plusieurs guichets ou canaux,
> tout en conservant un système fluide capable de traiter de nombreuses réservations en parallèle ?

La compagnie fictive LittoralExpress vend des billets de bus (Douala, Yaoundé, Bafoussam, Kribi…)
dans ses agences, dans des points relais et en ligne. Toutes les données sont **fictives**.

## Contenu du dépôt

| Dossier / fichier | Rôle |
|---|---|
| `docker-compose.yml` | Serveur MySQL 8.0 prêt à l'emploi (port **3308**) |
| `installer.sh` | Installe la base dans l'ordre (01 → 05) en mesurant chaque étape |
| `sql/01_schema.sql` | Base, 13 tables, clés, UNIQUE, CHECK, NOT NULL, DEFAULT |
| `sql/02_donnees.sql` | Jeu de données reproductible généré en SQL (≈ 94 000 réservations) |
| `sql/03_vues.sql` | 6 vues (places disponibles, billet, taux de remplissage, CA…) |
| `sql/04_procedures_triggers.sql` | 5 déclencheurs, 4 procédures (réserver, payer, annuler, expirer), 1 événement |
| `sql/05_securite.sql` | 3 rôles, 3 utilisateurs, GRANT / REVOKE |
| `sql/06_requetes.sql` | Catalogue de 18 requêtes avancées commentées |
| `sql/07_transactions.sql` | Transactions COMMIT / ROLLBACK / SAVEPOINT |
| `sql/08_optimisation.sql` | EXPLAIN avant / après création des index |
| `tests/concurrence/` | Scénarios à deux sessions, interblocage, test de charge à 50 connexions |
| `tests/mesurer_explain.py` | Mesure automatique EXPLAIN ANALYZE avant / après |
| `sauvegarde/` | Sauvegarde complète, test de restauration, scénario de suppression accidentelle |
| `docs/` | Rapport PDF, présentation PPTX, MCD / MLD, guide des tests, résultats bruts |

## Installation (Windows, avec Docker Desktop)

1. Démarrer Docker Desktop.
2. Dans un terminal ouvert dans ce dossier :

```powershell
docker compose up -d
```

3. Attendre ~30 secondes (premier démarrage de MySQL), puis installer la base :

```powershell
docker exec billetterie_mysql bash /projet/installer.sh
```

4. Ouvrir une console SQL :

```powershell
docker exec -it billetterie_mysql mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie
```

Connexion avec un outil graphique (HeidiSQL, MySQL Workbench, DBeaver) :
hôte `127.0.0.1`, port `3308`, utilisateur `root`, mot de passe `root2026`.

> Les mots de passe de ce dépôt sont des mots de passe de **test**, pour un serveur local.

## Ordre d'exécution des scripts

| Ordre | Script | Obligatoire |
|---|---|---|
| 1 | `01_schema.sql` | oui |
| 2 | `02_donnees.sql` | oui |
| 3 | `03_vues.sql` | oui |
| 4 | `04_procedures_triggers.sql` | oui |
| 5 | `05_securite.sql` | oui |
| 6 | `06_requetes.sql` | démonstration |
| 7 | `07_transactions.sql` | démonstration |
| 8 | `08_optimisation.sql` | démonstration (crée les index) |

Le guide pas à pas pour la soutenance est dans [`docs/GUIDE_TESTS_SOUTENANCE.md`](docs/GUIDE_TESTS_SOUTENANCE.md).

## Déclaration d'usage de l'IA

Un assistant d'IA générative (Claude, Anthropic) a été utilisé comme aide pour proposer une
première version des scripts et des documents. Le groupe a relu chaque script, l'a exécuté sur
MySQL 8.0 et a vérifié les résultats (voir `docs/resultats/`). Le détail figure dans le rapport.
