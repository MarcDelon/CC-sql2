-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 04 : déclencheurs (triggers), procédures stockées et événement
-- =====================================================================
-- Règles de gestion traduites ici :
--  RG2  le siège réservé doit appartenir au bus du départ      (trigger)
--  RG3  on ne réserve que sur un départ PROGRAMME et à venir   (trigger + procédure)
--  RG4  une réservation non payée expire au bout de 15 minutes (procédure + événement)
--  RG5  le montant payé doit être égal au prix du billet       (trigger)
--  RG6  une réservation ne se supprime jamais, elle s'annule   (trigger)
--  RG7  remboursement : 90 % si annulation >= 24 h avant le départ, 50 % sinon,
--       rien si le billet n'était pas payé                     (procédure)
--  RG8  tout changement de statut est tracé dans journal_audit (trigger)
-- =====================================================================
USE billetterie;

DROP TRIGGER  IF EXISTS trg_reservation_avant_insert;
DROP TRIGGER  IF EXISTS trg_reservation_apres_insert;
DROP TRIGGER  IF EXISTS trg_reservation_apres_update;
DROP TRIGGER  IF EXISTS trg_reservation_avant_delete;
DROP TRIGGER  IF EXISTS trg_paiement_avant_insert;
DROP PROCEDURE IF EXISTS sp_reserver;
DROP PROCEDURE IF EXISTS sp_payer;
DROP PROCEDURE IF EXISTS sp_annuler;
DROP PROCEDURE IF EXISTS sp_expirer_reservations;
DROP EVENT     IF EXISTS ev_expiration_reservations;

DELIMITER $$

-- =====================================================================
-- DECLENCHEURS
-- =====================================================================

-- RG2 + RG3 : contrôles avant toute nouvelle réservation
CREATE TRIGGER trg_reservation_avant_insert
BEFORE INSERT ON reservation
FOR EACH ROW
BEGIN
  DECLARE v_bus_depart INT;
  DECLARE v_bus_siege  INT;
  DECLARE v_statut     VARCHAR(20);

  SELECT id_bus, statut INTO v_bus_depart, v_statut
  FROM depart WHERE id_depart = NEW.id_depart;

  SELECT id_bus INTO v_bus_siege
  FROM siege WHERE id_siege = NEW.id_siege;

  IF v_bus_siege <> v_bus_depart THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RG2 : ce siège n''appartient pas au bus de ce départ';
  END IF;

  IF v_statut <> 'PROGRAMME' THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RG3 : ce départ n''est plus ouvert à la réservation';
  END IF;
END$$

-- RG8 : trace de chaque création de réservation
CREATE TRIGGER trg_reservation_apres_insert
AFTER INSERT ON reservation
FOR EACH ROW
BEGIN
  INSERT INTO journal_audit (table_cible, operation, id_enregistrement,
                             ancienne_valeur, nouvelle_valeur, utilisateur)
  VALUES ('reservation', 'INSERT', NEW.id_reservation, NULL,
          CONCAT('depart=', NEW.id_depart, ' siege=', NEW.id_siege, ' statut=', NEW.statut),
          CURRENT_USER());
END$$

-- RG8 : trace de chaque changement de statut
CREATE TRIGGER trg_reservation_apres_update
AFTER UPDATE ON reservation
FOR EACH ROW
BEGIN
  IF OLD.statut <> NEW.statut THEN
    INSERT INTO journal_audit (table_cible, operation, id_enregistrement,
                               ancienne_valeur, nouvelle_valeur, utilisateur)
    VALUES ('reservation', 'UPDATE', NEW.id_reservation,
            OLD.statut, NEW.statut, CURRENT_USER());
  END IF;
END$$

-- RG6 : interdiction de supprimer une réservation
CREATE TRIGGER trg_reservation_avant_delete
BEFORE DELETE ON reservation
FOR EACH ROW
BEGIN
  SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'RG6 : suppression interdite, utilisez sp_annuler';
END$$

-- RG5 : le montant payé doit correspondre au prix de la réservation
CREATE TRIGGER trg_paiement_avant_insert
BEFORE INSERT ON paiement
FOR EACH ROW
BEGIN
  DECLARE v_prix DECIMAL(8,0);
  SELECT prix INTO v_prix FROM reservation WHERE id_reservation = NEW.id_reservation;
  IF NEW.montant <> v_prix THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RG5 : le montant payé est différent du prix du billet';
  END IF;
END$$

-- =====================================================================
-- PROCEDURE 1 : réserver un siège (transaction atomique + verrou)
-- ---------------------------------------------------------------------
-- Principe anti double-vente :
--   1) SELECT ... FOR UPDATE pose un verrou exclusif sur la ligne du siège ;
--      une 2e session qui veut le même siège ATTEND la fin de la 1re ;
--   2) on contrôle le départ (programmé, pas encore parti) ;
--   3) on vérifie que le siège est libre pour ce départ ;
--   4) en dernier recours, la contrainte UNIQUE uq_siege_par_depart
--      rejette toute double réservation (erreur 1062).
-- =====================================================================
CREATE PROCEDURE sp_reserver(
  IN  p_id_depart      INT,
  IN  p_id_siege       INT,
  IN  p_id_client      INT,
  IN  p_id_agence      INT,
  OUT p_id_reservation INT,
  OUT p_message        VARCHAR(200))
BEGIN
  DECLARE v_date_depart DATETIME;
  DECLARE v_statut      VARCHAR(20);
  DECLARE v_prix        DECIMAL(8,0);
  DECLARE v_bus_siege   INT;
  DECLARE v_occupe      INT DEFAULT 0;

  -- En cas d'erreur (y compris SIGNAL) : on annule tout et on renvoie le message
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    GET DIAGNOSTICS CONDITION 1 p_message = MESSAGE_TEXT;
    ROLLBACK;
    SET p_id_reservation = NULL;
  END;

  START TRANSACTION;

  -- 1) VERROU EXCLUSIF SUR LE SIEGE, EN PREMIER.
  --    Les autres sessions qui veulent ce siège attendent ici.
  --    Important : il doit précéder toute lecture simple. En REPEATABLE READ,
  --    l'instantané (snapshot) de la transaction est pris à la première
  --    lecture non verrouillante ; s'il était pris avant d'obtenir le verrou,
  --    la session ne verrait pas la réservation validée entre-temps par la
  --    session qui la bloquait (problème constaté lors du test de charge).
  SELECT id_bus INTO v_bus_siege
  FROM siege
  WHERE id_siege = p_id_siege
  FOR UPDATE;

  IF v_bus_siege IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Siège inconnu';
  END IF;

  -- 2) Contrôles sur le départ
  SELECT d.date_heure_depart, d.statut, l.prix_base
    INTO v_date_depart, v_statut, v_prix
  FROM depart d JOIN ligne l ON l.id_ligne = d.id_ligne
  WHERE d.id_depart = p_id_depart;

  IF v_statut IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Départ inconnu';
  END IF;
  IF v_statut <> 'PROGRAMME' OR v_date_depart <= NOW() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RG3 : départ fermé ou déjà parti';
  END IF;

  -- 3) Le siège est-il déjà pris pour ce départ ? (utilise l'index unique)
  SELECT COUNT(*) INTO v_occupe
  FROM reservation
  WHERE id_depart = p_id_depart
    AND siege_actif = p_id_siege;

  IF v_occupe > 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Siège déjà réservé pour ce départ';
  END IF;

  -- 4) Enregistrement (le déclencheur vérifie encore RG2 et RG3,
  --    la contrainte UNIQUE reste le dernier rempart)
  INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix, statut)
  VALUES (p_id_depart, p_id_siege, p_id_client, p_id_agence, v_prix, 'EN_ATTENTE');

  SET p_id_reservation = LAST_INSERT_ID();
  COMMIT;
  SET p_message = CONCAT('OK : réservation ', p_id_reservation,
                         ' à payer avant ', DATE_FORMAT(NOW() + INTERVAL 15 MINUTE, '%H:%i'));
END$$

-- =====================================================================
-- PROCEDURE 2 : payer une réservation (EN_ATTENTE -> CONFIRMEE)
-- =====================================================================
CREATE PROCEDURE sp_payer(
  IN  p_id_reservation INT,
  IN  p_mode           VARCHAR(20),
  OUT p_message        VARCHAR(200))
proc: BEGIN
  DECLARE v_statut VARCHAR(20);
  DECLARE v_prix   DECIMAL(8,0);
  DECLARE v_date   DATETIME;

  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    GET DIAGNOSTICS CONDITION 1 p_message = MESSAGE_TEXT;
    ROLLBACK;
  END;

  START TRANSACTION;

  -- Verrou sur la réservation : personne ne peut la payer/annuler en même temps
  SELECT statut, prix, date_reservation INTO v_statut, v_prix, v_date
  FROM reservation
  WHERE id_reservation = p_id_reservation
  FOR UPDATE;

  IF v_statut IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Réservation inconnue';
  END IF;
  IF v_statut <> 'EN_ATTENTE' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Seule une réservation EN_ATTENTE peut être payée';
  END IF;

  -- RG4 : délai de 15 minutes dépassé -> la réservation expire
  IF v_date < NOW() - INTERVAL 15 MINUTE THEN
    UPDATE reservation SET statut = 'EXPIREE' WHERE id_reservation = p_id_reservation;
    COMMIT;
    SET p_message = 'Délai de 15 minutes dépassé : réservation expirée, siège libéré';
    LEAVE proc;
  END IF;

  INSERT INTO paiement (id_reservation, montant, mode_paiement, reference)
  VALUES (p_id_reservation, v_prix, p_mode,
          CONCAT('PAY', LPAD(p_id_reservation, 9, '0')));

  UPDATE reservation SET statut = 'CONFIRMEE' WHERE id_reservation = p_id_reservation;

  COMMIT;
  SET p_message = CONCAT('OK : billet ', p_id_reservation, ' payé (', v_prix, ' FCFA)');
END$$

-- =====================================================================
-- PROCEDURE 3 : annuler une réservation (+ remboursement éventuel)
-- Annulation, changement de statut et remboursement forment UNE seule
-- transaction : tout est validé ensemble ou rien ne l'est.
-- =====================================================================
CREATE PROCEDURE sp_annuler(
  IN  p_id_reservation INT,
  IN  p_motif          VARCHAR(150),
  OUT p_montant_rembourse DECIMAL(8,0),
  OUT p_message        VARCHAR(200))
BEGIN
  DECLARE v_statut      VARCHAR(20);
  DECLARE v_date_depart DATETIME;
  DECLARE v_paye        DECIMAL(8,0);
  DECLARE v_id_annul    INT;

  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    GET DIAGNOSTICS CONDITION 1 p_message = MESSAGE_TEXT;
    ROLLBACK;
    SET p_montant_rembourse = NULL;
  END;

  START TRANSACTION;

  SELECT r.statut, d.date_heure_depart INTO v_statut, v_date_depart
  FROM reservation r JOIN depart d ON d.id_depart = r.id_depart
  WHERE r.id_reservation = p_id_reservation
  FOR UPDATE;

  IF v_statut IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Réservation inconnue';
  END IF;
  IF v_statut NOT IN ('EN_ATTENTE', 'CONFIRMEE') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Réservation déjà annulée ou expirée';
  END IF;
  IF v_date_depart <= NOW() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Impossible d''annuler : le bus est déjà parti';
  END IF;

  INSERT INTO annulation (id_reservation, motif, initiateur)
  VALUES (p_id_reservation, p_motif, 'CLIENT');
  SET v_id_annul = LAST_INSERT_ID();

  UPDATE reservation SET statut = 'ANNULEE' WHERE id_reservation = p_id_reservation;

  -- RG7 : remboursement seulement si le billet a été payé
  SELECT montant INTO v_paye FROM paiement WHERE id_reservation = p_id_reservation;
  IF v_paye IS NOT NULL THEN
    SET p_montant_rembourse = ROUND(v_paye *
        CASE WHEN TIMESTAMPDIFF(HOUR, NOW(), v_date_depart) >= 24 THEN 0.90 ELSE 0.50 END);
    INSERT INTO remboursement (id_annulation, montant, statut)
    VALUES (v_id_annul, p_montant_rembourse, 'EN_COURS');
  ELSE
    SET p_montant_rembourse = 0;
  END IF;

  COMMIT;
  SET p_message = CONCAT('OK : réservation annulée, remboursement de ',
                         p_montant_rembourse, ' FCFA');
END$$

-- =====================================================================
-- PROCEDURE 4 : expiration automatique des réservations non payées (RG4)
-- =====================================================================
CREATE PROCEDURE sp_expirer_reservations(OUT p_nb_expirees INT)
BEGIN
  UPDATE reservation
  SET statut = 'EXPIREE'
  WHERE statut = 'EN_ATTENTE'
    AND date_reservation < NOW() - INTERVAL 15 MINUTE;
  SET p_nb_expirees = ROW_COUNT();
END$$

-- Evénement : le planificateur MySQL lance l'expiration chaque minute
CREATE EVENT ev_expiration_reservations
ON SCHEDULE EVERY 1 MINUTE
DO CALL sp_expirer_reservations(@nb)$$

DELIMITER ;

-- Premier passage : expire les réservations EN_ATTENTE anciennes du jeu de données
CALL sp_expirer_reservations(@nb);
SELECT @nb AS reservations_expirees;

SELECT routine_type, routine_name
FROM information_schema.routines
WHERE routine_schema = 'billetterie'
ORDER BY routine_type, routine_name;

SELECT trigger_name, action_timing, event_manipulation, event_object_table
FROM information_schema.triggers
WHERE trigger_schema = 'billetterie';
