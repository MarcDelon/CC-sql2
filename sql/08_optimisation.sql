-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 08 : optimisation - EXPLAIN avant / après index
-- =====================================================================
-- Méthode (cours « Optimiser un SGBD ») :
--   1. mesurer l'état initial avec EXPLAIN (plan estimé) et
--      EXPLAIN ANALYZE (plan réellement exécuté, temps réels) ;
--   2. repérer les balayages complets (type = ALL / "Table scan"),
--      les tris coûteux ("Using filesort") et les prédicats non SARGables ;
--   3. créer l'index (arbre B+) adapté au filtre / à la jointure / au tri ;
--   4. mesurer de nouveau et comparer (tableau dans le rapport).
-- Le fichier est rejouable : il supprime d'abord les index d'optimisation.
-- Les temps mesurés sont produits par tests/mesurer_explain.py
-- =====================================================================
USE billetterie;

-- Utilitaire : supprimer un index s'il existe (MySQL n'a pas DROP INDEX IF EXISTS)
DROP PROCEDURE IF EXISTS sp_supprimer_index;
DELIMITER $$
CREATE PROCEDURE sp_supprimer_index(IN p_table VARCHAR(64), IN p_index VARCHAR(64))
BEGIN
  -- Cas particulier : quand idx_resa_client_date est créé, MySQL supprime
  -- l'index automatique de la clé étrangère client (devenu redondant). Il
  -- faut donc le recréer avant de pouvoir supprimer l'index composite.
  IF p_index = 'idx_resa_client_date' AND NOT EXISTS (
       SELECT 1 FROM information_schema.statistics
       WHERE table_schema = DATABASE() AND table_name = 'reservation'
         AND index_name = 'fk_reservation_client') THEN
    CREATE INDEX fk_reservation_client ON reservation (id_client);
  END IF;
  IF EXISTS (SELECT 1 FROM information_schema.statistics
             WHERE table_schema = DATABASE() AND table_name = p_table
               AND index_name = p_index) THEN
    SET @sql = CONCAT('DROP INDEX ', p_index, ' ON ', p_table);
    PREPARE st FROM @sql; EXECUTE st; DEALLOCATE PREPARE st;
  END IF;
END$$
DELIMITER ;

CALL sp_supprimer_index('reservation', 'idx_resa_statut_date');
CALL sp_supprimer_index('paiement',    'idx_paiement_date_montant');
CALL sp_supprimer_index('reservation', 'idx_resa_date_statut_agence');
CALL sp_supprimer_index('depart',      'idx_depart_date');
CALL sp_supprimer_index('reservation', 'idx_resa_depart_statut');
CALL sp_supprimer_index('reservation', 'idx_resa_client_date');

-- =====================================================================
-- PARTIE A : ETAT INITIAL (seulement les index des clés PK / UNIQUE / FK)
-- =====================================================================

-- E1. Recherche des réservations à expirer (lancée chaque minute)
EXPLAIN
SELECT id_reservation FROM reservation
WHERE statut = 'EN_ATTENTE' AND date_reservation < NOW() - INTERVAL 15 MINUTE;

-- E2. Encaissements du mois précédent - version NON SARGable
--     (la fonction appliquée à la colonne empêche l'usage d'un index)
EXPLAIN
SELECT SUM(montant) FROM paiement
WHERE DATE_FORMAT(date_paiement, '%Y-%m') = DATE_FORMAT(CURDATE() - INTERVAL 1 MONTH, '%Y-%m');

-- E3. Billets confirmés par point de vente sur les 7 derniers jours
EXPLAIN
SELECT id_agence, COUNT(*) AS billets
FROM reservation
WHERE date_reservation >= NOW() - INTERVAL 7 DAY AND statut = 'CONFIRMEE'
GROUP BY id_agence;

-- E4. Remplissage des départs de demain (écran du chef d'agence)
EXPLAIN
SELECT d.id_depart, d.date_heure_depart, COUNT(r.id_reservation) AS vendus
FROM depart d
LEFT JOIN reservation r ON r.id_depart = d.id_depart AND r.statut = 'CONFIRMEE'
WHERE d.date_heure_depart >= CURDATE() + INTERVAL 1 DAY
  AND d.date_heure_depart <  CURDATE() + INTERVAL 2 DAY
GROUP BY d.id_depart, d.date_heure_depart;

-- E5. Historique des 20 derniers billets d'un client (tri)
EXPLAIN
SELECT id_reservation, id_depart, date_reservation, statut
FROM reservation
WHERE id_client = 123
ORDER BY date_reservation DESC
LIMIT 20;

-- =====================================================================
-- PARTIE B : CREATION DES INDEX (arbres B+ InnoDB)
-- =====================================================================
-- E1 : égalité sur statut puis plage sur date -> index composite dans cet ordre
CREATE INDEX idx_resa_statut_date        ON reservation (statut, date_reservation);
-- E2 : réécriture SARGable (plage de dates) + index couvrant (date, montant)
CREATE INDEX idx_paiement_date_montant   ON paiement (date_paiement, montant);
-- E3 : plage sur date ; statut et agence inclus -> index couvrant
CREATE INDEX idx_resa_date_statut_agence ON reservation (date_reservation, statut, id_agence);
-- E4 : plage de dates sur depart + jointure (id_depart, statut) couvrante
CREATE INDEX idx_depart_date             ON depart (date_heure_depart);
CREATE INDEX idx_resa_depart_statut      ON reservation (id_depart, statut);
-- E5 : égalité sur client + tri par date -> l'index rend les lignes déjà triées
CREATE INDEX idx_resa_client_date        ON reservation (id_client, date_reservation);

ANALYZE TABLE reservation, paiement, depart;

-- =====================================================================
-- PARTIE C : APRES OPTIMISATION
-- =====================================================================
EXPLAIN
SELECT id_reservation FROM reservation
WHERE statut = 'EN_ATTENTE' AND date_reservation < NOW() - INTERVAL 15 MINUTE;

-- E2 réécrite : la colonne reste « nue », on compare à une plage
EXPLAIN
SELECT SUM(montant) FROM paiement
WHERE date_paiement >= DATE_FORMAT(CURDATE() - INTERVAL 1 MONTH, '%Y-%m-01')
  AND date_paiement <  DATE_FORMAT(CURDATE(), '%Y-%m-01');

EXPLAIN
SELECT id_agence, COUNT(*) AS billets
FROM reservation
WHERE date_reservation >= NOW() - INTERVAL 7 DAY AND statut = 'CONFIRMEE'
GROUP BY id_agence;

EXPLAIN
SELECT d.id_depart, d.date_heure_depart, COUNT(r.id_reservation) AS vendus
FROM depart d
LEFT JOIN reservation r ON r.id_depart = d.id_depart AND r.statut = 'CONFIRMEE'
WHERE d.date_heure_depart >= CURDATE() + INTERVAL 1 DAY
  AND d.date_heure_depart <  CURDATE() + INTERVAL 2 DAY
GROUP BY d.id_depart, d.date_heure_depart;

EXPLAIN
SELECT id_reservation, id_depart, date_reservation, statut
FROM reservation
WHERE id_client = 123
ORDER BY date_reservation DESC
LIMIT 20;

-- Pour voir les temps réels, remplacer EXPLAIN par EXPLAIN ANALYZE.
-- Exemple :
EXPLAIN ANALYZE
SELECT id_reservation FROM reservation
WHERE statut = 'EN_ATTENTE' AND date_reservation < NOW() - INTERVAL 15 MINUTE;
