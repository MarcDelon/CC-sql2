# Guide des tests pour la soutenance

Ce guide explique, étape par étape, **quoi taper**, **ce qu'on doit voir** et **quoi dire au jury**.
Entraînez-vous au moins deux fois avant le jour J, chacun sur son ordinateur.

---

## 0. Avant la soutenance (la veille)

1. Installer **Docker Desktop** et le démarrer (icône de la baleine en bas à droite).
2. Ouvrir un terminal (PowerShell) dans le dossier du projet `billetterie-littoralexpress`.
3. Démarrer MySQL :

```powershell
docker compose up -d
```

4. Installer la base (≈ 1 minute) :

```powershell
docker exec billetterie_mysql bash /projet/installer.sh
```

On doit voir 5 lignes `OK` puis la liste des 13 tables.

5. **Le jour J, réinstallez la base le matin** : les dates du jeu de données sont calculées à partir
   du jour du chargement, il y aura donc toujours des départs à venir.

### Ouvrir une session SQL (à faire dans 2 fenêtres pour les tests de concurrence)

```powershell
docker exec -it billetterie_mysql mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie
```

Astuce : mettez les deux fenêtres côte à côte (session **A** à gauche, session **B** à droite)
et agrandissez la police (Ctrl + molette) pour que le jury lise.

---

## 1. Vérifier la structure (30 secondes)

```sql
SHOW TABLES;
SELECT COUNT(*) FROM reservation;
SHOW CREATE TABLE reservation\G
```

**À dire** : « 13 tables, dont une table de paramétrage (ville) et une table technique (journal
d'audit). La table réservation contient la colonne calculée `siege_actif` et la contrainte
`UNIQUE (id_depart, siege_actif)` : c'est le cœur de notre solution. »

---

## 2. Test des contraintes (règles de gestion)

Tapez chaque commande : **chacune doit échouer**, c'est le but.

```sql
-- CHECK : une ligne ne peut pas aller d'une ville vers elle-même
INSERT INTO ligne (code_ligne, ville_depart, ville_arrivee, distance_km, duree_minutes, prix_base)
VALUES ('DLA-DLA','DLA','DLA',10,10,1000);
-- -> ERROR 3819 Check constraint 'ck_ligne_villes' is violated

-- CHECK : téléphone au format camerounais +2376XXXXXXXX
INSERT INTO client (nom, prenom, telephone) VALUES ('TEST','Jury','0612');
-- -> ERROR 3819 Check constraint 'ck_client_tel' is violated

-- UNIQUE : deux clients ne peuvent pas avoir le même téléphone
INSERT INTO client (nom, prenom, telephone) SELECT 'TEST','Jury', telephone FROM client LIMIT 1;
-- -> ERROR 1062 Duplicate entry

-- FOREIGN KEY : départ sur une ligne inexistante
INSERT INTO depart (id_ligne, id_bus, date_heure_depart) VALUES (9999, 1, NOW() + INTERVAL 5 DAY);
-- -> ERROR 1452 foreign key constraint fails

-- DECLENCHEUR RG6 : on ne supprime jamais une réservation
DELETE FROM reservation WHERE id_reservation = 1;
-- -> ERROR 1644 RG6 : suppression interdite, utilisez sp_annuler

-- DECLENCHEUR RG2 : siège d'un autre bus
SELECT id_depart INTO @d FROM depart WHERE statut='PROGRAMME' LIMIT 1;
INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix) VALUES (@d, 1, 1, 1, 5000);
-- -> ERROR 1644 RG2 : ce siège n'appartient pas au bus de ce départ
```

---

## 3. Cycle de vie d'un billet (procédures)

```sql
source /projet/tests/concurrence/00_preparation.sql
CALL sp_reserver(@d, @s, 10, 2, @id, @msg);   SELECT @id, @msg;
CALL sp_payer(@id, 'MTN_MOMO', @msg);         SELECT @msg;
SELECT * FROM v_billet WHERE id_reservation = @id\G
CALL sp_annuler(@id, 'Voyage reporté', @rb, @msg); SELECT @rb, @msg;
SELECT * FROM journal_audit ORDER BY id_audit DESC LIMIT 3;
```

Résultats attendus : `OK : réservation … à payer avant HH:MM`, puis `OK : billet … payé`,
puis `remboursement de … FCFA` (90 % si le départ est dans plus de 24 h), et 3 lignes
dans le journal d'audit (INSERT, EN_ATTENTE→CONFIRMEE, CONFIRMEE→ANNULEE).

**Expiration automatique (RG4)** :

```sql
SHOW EVENTS;      -- ev_expiration_reservations, toutes les minutes
SELECT statut, COUNT(*) FROM reservation GROUP BY statut;
```

---

## 4. Les transactions (fichier 07)

```sql
source /projet/sql/07_transactions.sql
```

Montrer et expliquer à l'écran :
- **T1 COMMIT** : réservation + paiement + confirmation validés ensemble.
- **T2 ROLLBACK** : `avant ROLLBACK : 1` puis `apres ROLLBACK : 0`.
- **T3 SAVEPOINT** : réservation de groupe, seul le 3e siège est annulé.
- **T4** : procédures avec ROLLBACK automatique en cas d'erreur.

**Phrase clé (ACID)** : « Atomicité : tout ou rien. Si le courant coupe entre la réservation et le
paiement, MySQL annule la transaction incomplète au redémarrage. »

---

## 5. LA DEMONSTRATION PRINCIPALE : la concurrence (5 minutes devant le jury)

### Scénario 1 — deux guichets, le même siège (à faire en direct avec 2 fenêtres)

| # | Session A (guichet Douala) | Session B (site web) |
|---|---|---|
| 0 | `source /projet/tests/concurrence/00_preparation.sql` | `source /projet/tests/concurrence/00_preparation.sql` |
| 1 | `START TRANSACTION;` | |
| 2 | `SELECT * FROM siege WHERE id_siege=@s FOR UPDATE;` | |
| 3 | | `CALL sp_reserver(@d,@s,41,1,@id,@msg);` → **la fenêtre reste bloquée** |
| 4 | `INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,40,2,@prix);` | (toujours bloquée) |
| 5 | `COMMIT;` | se débloque immédiatement |
| 6 | | `SELECT @id, @msg;` → `NULL` / `Siège déjà réservé pour ce départ` |

**À dire** : « A a posé un verrou exclusif sur le siège avec `FOR UPDATE`. B attend. Quand A
valide, B voit que le siège est pris et reçoit un refus propre. Il n'y a jamais deux billets. »

Les fiches détaillées sont dans `tests/concurrence/scenario1…4.md`.

### Scénario 2 — code sans verrou : la contrainte UNIQUE protège

Version automatique (une seule commande, dans PowerShell) :

```powershell
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario2.sh
```

On voit : A et B lisent tous les deux `deja_pris = 0`, puis B reçoit
`ERROR 1062 Duplicate entry … for key 'reservation.uq_siege_par_depart'`.

### Scénario 3 — niveaux d'isolation

```powershell
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario3.sh
```

- READ COMMITTED : A lit 5 puis 4 places (la valeur change pendant sa transaction).
- REPEATABLE READ : A lit la même valeur deux fois (instantané).
- SERIALIZABLE : les deux sessions lisent, puis l'une reçoit `ERROR 1213 Deadlock`.

### Scénario 4 — interblocage provoqué, expliqué, corrigé

```powershell
docker exec billetterie_mysql bash /projet/tests/concurrence/auto_scenario4.sh
```

On voit `ERROR 1213 Deadlock found` puis l'extrait de `SHOW ENGINE INNODB STATUS` :
la transaction (1) détient le siège X et attend Y, la (2) détient Y et attend X,
`WE ROLL BACK TRANSACTION (2)`.
**Correction** : verrouiller les sièges toujours dans le même ordre :
`SELECT * FROM siege WHERE id_siege IN (@s,@s2) ORDER BY id_siege FOR UPDATE;`

### Test de charge — 50 connexions en parallèle

```powershell
docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh
```

Résultat attendu :
- Test A (50 guichets, **même** siège) : `Reussites : 1`, `Refus 'deja reserve' : 49`, 1 seule réservation active.
- Test B (50 clients, **sièges différents**) : `Reussites : 50 / 50` en quelques centaines de ms
  → le système reste fluide : le verrou ne bloque que le siège concerné.

**Pour aller plus loin (montre l'esprit critique)** : la première version de la procédure avait un
défaut, visible avec :

```powershell
docker exec -i billetterie_mysql mysql -uroot -proot2026 billetterie -e "source /projet/tests/concurrence/sp_reserver_v1_version_initiale.sql"
docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh sp_reserver_v1
```

Une partie des refus vient alors de l'erreur 1062 (UNIQUE) et non du contrôle de la procédure :
l'instantané REPEATABLE READ était pris **avant** le verrou. Correction : poser le verrou en premier.

---

## 6. Requêtes avancées (fichier 06)

```sql
source /projet/sql/06_requetes.sql
```

Préparez 3 requêtes à commenter en détail (une par membre) :
- **R03** clients fidèles → `GROUP BY` + `HAVING`.
- **R09** encaissements mensuels → `WITH` (CTE) + fonction de fenêtrage `LAG`.
- **R17** contrôle d'intégrité → doit renvoyer **0 ligne** (aucun siège vendu deux fois).

---

## 7. Optimisation avec EXPLAIN

Montrer une requête avant / après :

```sql
CALL sp_supprimer_index('reservation','idx_resa_date_statut_agence');
EXPLAIN ANALYZE SELECT id_agence, COUNT(*) FROM reservation
WHERE date_reservation >= NOW() - INTERVAL 7 DAY AND statut='CONFIRMEE' GROUP BY id_agence;
-- -> balayage complet, ~200 ms

CREATE INDEX idx_resa_date_statut_agence ON reservation (date_reservation, statut, id_agence);
EXPLAIN ANALYZE SELECT id_agence, COUNT(*) FROM reservation
WHERE date_reservation >= NOW() - INTERVAL 7 DAY AND statut='CONFIRMEE' GROUP BY id_agence;
-- -> "Covering index range scan", ~11 ms
```

(Si `sp_supprimer_index` n'existe pas encore, lancer d'abord `source /projet/sql/08_optimisation.sql`.)

**À dire** : « L'index est un arbre B+ : MySQL descend de la racine jusqu'à la première feuille
de la plage de dates puis lit les feuilles chaînées dans l'ordre. Comme statut et agence sont
dans l'index, il n'a même pas besoin de lire la table : c'est un index couvrant. »

Tableau complet : `docs/mesures_explain.md` (régénéré par `python tests/mesurer_explain.py`).

---

## 8. Droits d'accès (GRANT / REVOKE)

Ouvrir une session en tant que guichetier :

```powershell
docker exec -it billetterie_mysql mysql -uguichet_douala -pGuichet#2026 --default-character-set=utf8mb4 billetterie
```

```sql
SELECT COUNT(*) FROM v_places_disponibles;            -- OK
SELECT * FROM paiement LIMIT 1;                       -- ERROR 1142 SELECT command denied
SELECT email FROM client LIMIT 1;                     -- ERROR 1143 (colonne interdite)
UPDATE reservation SET statut='CONFIRMEE' WHERE id_reservation=1;  -- ERROR 1142
```

Puis, en root, retirer un droit et montrer l'effet :

```sql
REVOKE EXECUTE ON PROCEDURE billetterie.sp_annuler FROM 'r_guichetier';
-- (le guichetier se reconnecte) CALL sp_annuler(...) -> ERROR 1370 execute command denied
GRANT EXECUTE ON PROCEDURE billetterie.sp_annuler TO 'r_guichetier';
```

---

## 9. Sauvegarde et restauration

```powershell
docker exec billetterie_mysql bash /projet/sauvegarde/sauvegarde_complete.sh
docker exec billetterie_mysql bash /projet/sauvegarde/restauration_test.sh
```

On voit la durée de la sauvegarde (~5 s, fichier ~13 Mo), la durée de restauration (~30 à 80 s
selon la machine) et la comparaison table par table : tout doit être `OK`.

Scénario de panne (optionnel, ~1 min) :

```powershell
docker exec billetterie_mysql bash /projet/sauvegarde/scenario_suppression_accidentelle.sh
```

---

## 10. Questions probables du jury (et réponses courtes)

| Question | Réponse |
|---|---|
| Pourquoi MySQL ? | InnoDB gère transactions ACID, verrous de ligne, `FOR UPDATE`, détection d'interblocage ; gratuit, installé dans nos écoles (Laragon), très documenté. |
| Pourquoi une colonne `siege_actif` ? | Un `UNIQUE(id_depart, id_siege)` simple empêcherait de revendre un siège annulé. `siege_actif` vaut NULL quand la réservation est annulée/expirée, et MySQL accepte plusieurs NULL dans un UNIQUE. |
| `FOR UPDATE` suffit, pourquoi aussi UNIQUE ? | Défense en profondeur : si un programme oublie le verrou (scénario 2), le schéma refuse quand même. |
| Différence REPEATABLE READ / READ COMMITTED ? | RR garde le même instantané pendant toute la transaction ; RC relit la dernière version validée à chaque requête. |
| Pourquoi pas SERIALIZABLE partout ? | Sûr mais transforme les lectures en verrous partagés : plus d'attentes et d'interblocages (scénario 3c), donc moins fluide. |
| Qu'est-ce qu'un interblocage ? | Deux transactions qui s'attendent mutuellement. InnoDB le détecte et annule la moins coûteuse. On l'évite en verrouillant toujours dans le même ordre. |
| Le prix dans `reservation` n'est-il pas une redondance ? | Non : c'est le prix payé le jour de la vente (valeur historique). Le prix de la ligne peut changer ensuite. |
| Pourquoi pas de colonne capacité dans `bus` ? | Elle se déduit du nombre de sièges (`COUNT`) : la stocker créerait une redondance (vue `v_capacite_bus`). |
| Votre schéma est-il en 3FN ? | Oui : attributs atomiques (1FN), aucune dépendance partielle — seule `liste_attente` a une clé composée et ses attributs dépendent des deux (2FN) —, aucune dépendance transitive (3FN). |
| Qu'est-ce qu'un arbre B+ ? | Arbre équilibré : nœuds internes pour guider la recherche, feuilles chaînées triées pour lire une plage de clés. Profondeur faible même pour des millions de lignes. |
| Requête SARGable ? | Requête où la colonne filtrée n'est pas transformée par une fonction, ce qui permet d'utiliser l'index (E2 : `DATE_FORMAT(date)` → plage de dates). |
| RPO / RTO ? | RPO = quantité de données qu'on accepte de perdre ; RTO = durée pour remettre le service. Mesurés : RTO ≈ 30 à 50 s, RPO = temps depuis la dernière sauvegarde. |

---

## 11. Répartition de la parole (proposition, 15 minutes)

| Membre | Partie |
|---|---|
| NZENANG TCHOUANTCHEU Marc Delon | Contexte, problématique, MCD/MLD, normalisation, démo concurrence (scénario 1) |
| YOUP YOUP Soter Auton | Implémentation : contraintes, déclencheurs, procédures, transactions, test de charge |
| NYEMECK Charles Stéphane | Requêtes avancées, EXPLAIN et index B+, sécurité, sauvegarde, bilan |

Chacun doit pouvoir expliquer **n'importe quelle ligne** de code : relisez tous les fichiers `sql/`.
