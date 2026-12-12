-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 06 : catalogue de 18 requêtes avancées
-- Chaque requête : besoin métier -> technique utilisée -> requête
-- =====================================================================
USE billetterie;

-- ---------------------------------------------------------------------
-- R01. Taux de remplissage : les 10 lignes les plus remplies
-- Technique : vue (agrégation + jointures), ORDER BY, LIMIT
-- ---------------------------------------------------------------------
SELECT code_ligne, nb_departs, places_offertes, places_vendues, taux_remplissage_pct
FROM v_taux_remplissage_ligne
ORDER BY taux_remplissage_pct DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- R02. Chiffre d'affaires net par ligne (top 10)
-- Technique : jointures multiples (5 tables), LEFT JOIN, SUM, COALESCE
-- ---------------------------------------------------------------------
SELECT l.code_ligne,
       COUNT(p.id_paiement)                           AS billets_payes,
       SUM(p.montant)                                 AS encaisse_fcfa,
       COALESCE(SUM(rb.montant), 0)                   AS rembourse_fcfa,
       SUM(p.montant) - COALESCE(SUM(rb.montant), 0)  AS ca_net_fcfa
FROM paiement p
JOIN reservation r          ON r.id_reservation = p.id_reservation
JOIN depart d               ON d.id_depart = r.id_depart
JOIN ligne l                ON l.id_ligne = d.id_ligne
LEFT JOIN annulation a      ON a.id_reservation = r.id_reservation
LEFT JOIN remboursement rb  ON rb.id_annulation = a.id_annulation
GROUP BY l.code_ligne
ORDER BY ca_net_fcfa DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- R03. Clients fidèles : au moins 160 voyages confirmés (top 10)
-- Technique : GROUP BY + HAVING
-- ---------------------------------------------------------------------
SELECT c.id_client, c.nom, c.prenom,
       COUNT(*)      AS nb_voyages,
       SUM(r.prix)   AS total_depense_fcfa
FROM client c
JOIN reservation r ON r.id_client = c.id_client
WHERE r.statut = 'CONFIRMEE'
GROUP BY c.id_client, c.nom, c.prenom
HAVING COUNT(*) >= 160
ORDER BY nb_voyages DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- R04. Annulations par mois et taux d'annulation
-- Technique : agrégation conditionnelle (SUM + CASE), DATE_FORMAT
-- ---------------------------------------------------------------------
SELECT DATE_FORMAT(r.date_reservation, '%Y-%m')                  AS mois,
       COUNT(*)                                                   AS reservations,
       SUM(CASE WHEN r.statut = 'ANNULEE' THEN 1 ELSE 0 END)      AS annulations,
       ROUND(100 * SUM(CASE WHEN r.statut = 'ANNULEE' THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                  AS taux_annulation_pct
FROM reservation r
GROUP BY DATE_FORMAT(r.date_reservation, '%Y-%m')
ORDER BY mois;

-- ---------------------------------------------------------------------
-- R05. Guichet : départs Douala -> Yaoundé des 3 prochains jours avec
--      le nombre de places libres
-- Technique : vue + filtre sur plage de dates (SARGable)
-- ---------------------------------------------------------------------
SELECT id_depart, date_heure_depart, prix_base, capacite, places_libres
FROM v_places_disponibles
WHERE ville_depart = 'Douala' AND ville_arrivee = 'Yaoundé'
  AND date_heure_depart >= NOW()
  AND date_heure_depart <  NOW() + INTERVAL 3 DAY
ORDER BY date_heure_depart;

-- ---------------------------------------------------------------------
-- R06. Plan du bus : sièges encore libres pour le prochain Douala-Yaoundé
-- Technique : sous-requête NOT EXISTS (anti-jointure)
-- ---------------------------------------------------------------------
SELECT s.numero_siege
FROM depart d
JOIN siege s ON s.id_bus = d.id_bus
WHERE d.id_depart = (SELECT MIN(d2.id_depart) FROM depart d2
                     WHERE d2.id_ligne = 1 AND d2.statut = 'PROGRAMME')
  AND NOT EXISTS (SELECT 1 FROM reservation r
                  WHERE r.id_depart = d.id_depart
                    AND r.id_siege  = s.id_siege
                    AND r.statut IN ('EN_ATTENTE', 'CONFIRMEE'))
ORDER BY s.numero_siege;

-- ---------------------------------------------------------------------
-- R07. Départs à venir complets et nombre de clients en liste d'attente
-- Technique : sous-requête scalaire corrélée + filtre sur vue
-- ---------------------------------------------------------------------
SELECT v.id_depart, v.code_ligne, v.date_heure_depart, v.capacite,
       (SELECT COUNT(*) FROM liste_attente la
        WHERE la.id_depart = v.id_depart AND la.statut = 'EN_ATTENTE') AS en_attente
FROM v_places_disponibles v
WHERE v.places_libres = 0
ORDER BY v.date_heure_depart
LIMIT 10;

-- ---------------------------------------------------------------------
-- R08. Bus disponibles pour un renfort : aucun départ prévu dans les
--      7 prochains jours (et bus en service)
-- Technique : LEFT JOIN ... IS NULL (TD exercice 7)
-- ---------------------------------------------------------------------
SELECT b.id_bus, b.immatriculation, b.marque, cb.capacite
FROM bus b
JOIN v_capacite_bus cb ON cb.id_bus = b.id_bus
LEFT JOIN depart d ON d.id_bus = b.id_bus
                  AND d.date_heure_depart >= NOW()
                  AND d.date_heure_depart <  NOW() + INTERVAL 7 DAY
WHERE b.etat = 'EN_SERVICE'
  AND d.id_depart IS NULL
ORDER BY cb.capacite DESC, b.id_bus;

-- ---------------------------------------------------------------------
-- R09. Encaissements mensuels et évolution par rapport au mois précédent
--      (le premier mois est partiel : début de l'historique)
-- Technique : CTE (WITH) + fonction de fenêtrage LAG
-- ---------------------------------------------------------------------
WITH ca_mensuel AS (
  SELECT DATE_FORMAT(date_paiement, '%Y-%m') AS mois,
         SUM(montant)                         AS encaisse
  FROM paiement
  GROUP BY DATE_FORMAT(date_paiement, '%Y-%m')
)
SELECT mois, encaisse,
       LAG(encaisse) OVER (ORDER BY mois) AS mois_precedent,
       ROUND(100 * (encaisse - LAG(encaisse) OVER (ORDER BY mois))
                 / LAG(encaisse) OVER (ORDER BY mois), 1) AS evolution_pct
FROM ca_mensuel
ORDER BY mois;

-- ---------------------------------------------------------------------
-- R10. Classement des agences de la compagnie par billets vendus
-- Technique : CTE + RANK() OVER
-- ---------------------------------------------------------------------
WITH ventes AS (
  SELECT a.nom_agence, a.type_point, COUNT(*) AS billets
  FROM reservation r
  JOIN agence a ON a.id_agence = r.id_agence
  WHERE r.statut = 'CONFIRMEE'
    AND a.type_point IN ('AGENCE', 'EN_LIGNE')
  GROUP BY a.nom_agence, a.type_point
)
SELECT RANK() OVER (ORDER BY billets DESC) AS rang,
       nom_agence, type_point, billets
FROM ventes
ORDER BY rang;

-- ---------------------------------------------------------------------
-- R11. Départs effectués mieux remplis que la moyenne de leur ligne
--      (les 10 plus gros écarts)
-- Technique : CTE + sous-requête corrélée sur la CTE
-- ---------------------------------------------------------------------
WITH remplissage AS (
  SELECT d.id_depart, d.id_ligne, COUNT(r.id_reservation) AS vendus
  FROM depart d
  JOIN reservation r ON r.id_depart = d.id_depart AND r.statut = 'CONFIRMEE'
  WHERE d.statut = 'EFFECTUE'
  GROUP BY d.id_depart, d.id_ligne
)
SELECT x.id_depart, l.code_ligne, x.vendus,
       ROUND((SELECT AVG(y.vendus) FROM remplissage y WHERE y.id_ligne = x.id_ligne), 1)
         AS moyenne_ligne
FROM remplissage x
JOIN ligne l ON l.id_ligne = x.id_ligne
WHERE x.vendus > (SELECT AVG(y.vendus) FROM remplissage y WHERE y.id_ligne = x.id_ligne)
ORDER BY x.vendus - (SELECT AVG(y.vendus) FROM remplissage y WHERE y.id_ligne = x.id_ligne) DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- R12. Part de chaque mode de paiement
-- Technique : agrégation + fenêtre SUM() OVER () pour le total général
-- ---------------------------------------------------------------------
SELECT mode_paiement,
       COUNT(*)      AS nb,
       SUM(montant)  AS total_fcfa,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS part_pct
FROM paiement
GROUP BY mode_paiement
ORDER BY nb DESC;

-- ---------------------------------------------------------------------
-- R13. Montants remboursés par motif d'annulation
-- Technique : jointure + GROUP BY + AVG
-- ---------------------------------------------------------------------
SELECT a.motif,
       COUNT(*)                 AS nb_remboursements,
       SUM(rb.montant)          AS total_rembourse,
       ROUND(AVG(rb.montant))   AS remboursement_moyen
FROM annulation a
JOIN remboursement rb ON rb.id_annulation = a.id_annulation
GROUP BY a.motif
ORDER BY total_rembourse DESC;

-- ---------------------------------------------------------------------
-- R14. Anticipation : délai moyen (en heures) entre achat et départ,
--      par canal de vente
-- Technique : TIMESTAMPDIFF + AVG + GROUP BY
-- ---------------------------------------------------------------------
SELECT a.type_point AS canal,
       COUNT(*) AS billets,
       ROUND(AVG(TIMESTAMPDIFF(HOUR, r.date_reservation, d.date_heure_depart)), 1)
         AS delai_moyen_heures
FROM reservation r
JOIN depart d ON d.id_depart = r.id_depart
JOIN agence a ON a.id_agence = r.id_agence
WHERE r.statut = 'CONFIRMEE'
GROUP BY a.type_point;

-- ---------------------------------------------------------------------
-- R15. Heures de départ les plus demandées
-- Technique : HOUR() + GROUP BY + HAVING
-- ---------------------------------------------------------------------
SELECT HOUR(d.date_heure_depart) AS heure_depart,
       COUNT(r.id_reservation)  AS billets_confirmes
FROM depart d
JOIN reservation r ON r.id_depart = d.id_depart AND r.statut = 'CONFIRMEE'
GROUP BY HOUR(d.date_heure_depart)
HAVING COUNT(r.id_reservation) > 1000
ORDER BY billets_confirmes DESC;

-- ---------------------------------------------------------------------
-- R16. Bus les plus sollicités : nombre de départs et kilomètres parcourus
-- Technique : jointure + SUM sur une colonne de la table jointe
-- ---------------------------------------------------------------------
SELECT b.immatriculation, b.marque,
       COUNT(d.id_depart)  AS nb_departs,
       SUM(l.distance_km)  AS km_parcourus
FROM bus b
JOIN depart d ON d.id_bus = b.id_bus AND d.statut = 'EFFECTUE'
JOIN ligne l  ON l.id_ligne = d.id_ligne
GROUP BY b.id_bus, b.immatriculation, b.marque
ORDER BY km_parcourus DESC
LIMIT 5;

-- ---------------------------------------------------------------------
-- R17. CONTROLE D'INTEGRITE : un siège vendu deux fois pour un départ ?
--      Résultat attendu : aucune ligne (0 doublon)
-- Technique : GROUP BY + HAVING COUNT(*) > 1
-- ---------------------------------------------------------------------
SELECT id_depart, id_siege, COUNT(*) AS nb_reservations_actives
FROM reservation
WHERE statut IN ('EN_ATTENTE', 'CONFIRMEE')
GROUP BY id_depart, id_siege
HAVING COUNT(*) > 1;

-- ---------------------------------------------------------------------
-- R18. CONTROLE : réservations confirmées sans paiement
--      Résultat attendu : 0
-- Technique : NOT IN avec sous-requête non corrélée (TD exercice 7)
-- ---------------------------------------------------------------------
SELECT COUNT(*) AS confirmees_sans_paiement
FROM reservation
WHERE statut = 'CONFIRMEE'
  AND id_reservation NOT IN (SELECT id_reservation FROM paiement);
