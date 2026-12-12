-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 03 : vues
-- =====================================================================
-- Une vue est une requête enregistrée sous un nom. Elle simplifie les
-- requêtes fréquentes et permet de donner des droits limités (fichier 05).
-- =====================================================================
USE billetterie;

-- ---------------------------------------------------------------------
-- V1. Capacité de chaque bus (nombre de sièges)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_capacite_bus AS
SELECT b.id_bus, b.immatriculation, b.marque, b.etat,
       COUNT(s.id_siege) AS capacite
FROM bus b
LEFT JOIN siege s ON s.id_bus = b.id_bus
GROUP BY b.id_bus, b.immatriculation, b.marque, b.etat;

-- ---------------------------------------------------------------------
-- V2. Places disponibles par départ programmé (utilisée au guichet)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_places_disponibles AS
SELECT d.id_depart,
       l.code_ligne,
       vd.nom_ville AS ville_depart,
       va.nom_ville AS ville_arrivee,
       d.date_heure_depart,
       l.prix_base,
       cb.capacite,
       COUNT(r.id_reservation)               AS places_vendues,
       cb.capacite - COUNT(r.id_reservation) AS places_libres
FROM depart d
JOIN ligne l           ON l.id_ligne = d.id_ligne
JOIN ville vd          ON vd.code_ville = l.ville_depart
JOIN ville va          ON va.code_ville = l.ville_arrivee
JOIN v_capacite_bus cb ON cb.id_bus = d.id_bus
LEFT JOIN reservation r ON r.id_depart = d.id_depart
                       AND r.statut IN ('EN_ATTENTE', 'CONFIRMEE')
WHERE d.statut = 'PROGRAMME'
GROUP BY d.id_depart, l.code_ligne, vd.nom_ville, va.nom_ville,
         d.date_heure_depart, l.prix_base, cb.capacite;

-- ---------------------------------------------------------------------
-- V3. Sièges libres d'un départ (liste détaillée)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_sieges_libres AS
SELECT d.id_depart, s.id_siege, s.numero_siege
FROM depart d
JOIN siege s ON s.id_bus = d.id_bus
WHERE d.statut = 'PROGRAMME'
  AND NOT EXISTS (SELECT 1
                  FROM reservation r
                  WHERE r.id_depart = d.id_depart
                    AND r.id_siege  = s.id_siege
                    AND r.statut IN ('EN_ATTENTE', 'CONFIRMEE'));

-- ---------------------------------------------------------------------
-- V4. Billet : détail lisible d'une réservation (sans e-mail ni date de
--     naissance : données personnelles non nécessaires au guichet)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_billet AS
SELECT r.id_reservation, r.statut, r.date_reservation, r.prix,
       c.nom, c.prenom, c.telephone,
       l.code_ligne, d.date_heure_depart, s.numero_siege,
       b.immatriculation, a.nom_agence
FROM reservation r
JOIN client c ON c.id_client = r.id_client
JOIN depart d ON d.id_depart = r.id_depart
JOIN ligne  l ON l.id_ligne  = d.id_ligne
JOIN siege  s ON s.id_siege  = r.id_siege
JOIN bus    b ON b.id_bus    = s.id_bus
JOIN agence a ON a.id_agence = r.id_agence;

-- ---------------------------------------------------------------------
-- V5. Taux de remplissage des départs effectués, par ligne
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_taux_remplissage_ligne AS
SELECT l.code_ligne,
       COUNT(DISTINCT d.id_depart)                         AS nb_departs,
       SUM(cb.capacite)                                     AS places_offertes,
       SUM(occ.nb_confirmees)                               AS places_vendues,
       ROUND(100 * SUM(occ.nb_confirmees) / SUM(cb.capacite), 1) AS taux_remplissage_pct
FROM depart d
JOIN ligne l           ON l.id_ligne = d.id_ligne
JOIN v_capacite_bus cb ON cb.id_bus  = d.id_bus
JOIN (SELECT id_depart, COUNT(*) AS nb_confirmees
      FROM reservation
      WHERE statut = 'CONFIRMEE'
      GROUP BY id_depart) occ ON occ.id_depart = d.id_depart
WHERE d.statut = 'EFFECTUE'
GROUP BY l.code_ligne;

-- ---------------------------------------------------------------------
-- V6. Chiffre d'affaires net par ligne (paiements - remboursements)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_ca_par_ligne AS
SELECT l.code_ligne,
       COUNT(p.id_paiement)                     AS nb_billets_payes,
       SUM(p.montant)                           AS encaissements,
       COALESCE(SUM(rb.montant), 0)             AS remboursements,
       SUM(p.montant) - COALESCE(SUM(rb.montant), 0) AS ca_net
FROM paiement p
JOIN reservation r       ON r.id_reservation = p.id_reservation
JOIN depart d            ON d.id_depart = r.id_depart
JOIN ligne l             ON l.id_ligne = d.id_ligne
LEFT JOIN annulation a   ON a.id_reservation = r.id_reservation
LEFT JOIN remboursement rb ON rb.id_annulation = a.id_annulation
GROUP BY l.code_ligne;

SELECT table_name AS vue_creee
FROM information_schema.views
WHERE table_schema = 'billetterie'
ORDER BY table_name;
