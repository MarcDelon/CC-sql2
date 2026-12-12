-- =====================================================================
-- VERSION INITIALE (défectueuse) de la procédure de réservation.
-- Conservée pour la démonstration : le verrou est posé APRES une première
-- lecture simple. En REPEATABLE READ, l'instantané est donc pris trop tôt :
-- une session qui a attendu le verrou ne voit pas la réservation validée
-- par la session précédente, passe le contrôle « siège libre » et c'est la
-- contrainte UNIQUE qui la rejette (erreur 1062).
-- Test :  bash /projet/tests/concurrence/test_charge_50.sh sp_reserver_v1
-- =====================================================================
USE billetterie;
DROP PROCEDURE IF EXISTS sp_reserver_v1;
DELIMITER $$
CREATE PROCEDURE sp_reserver_v1(
  IN p_id_depart INT, IN p_id_siege INT, IN p_id_client INT, IN p_id_agence INT,
  OUT p_id_reservation INT, OUT p_message VARCHAR(200))
BEGIN
  DECLARE v_date_depart DATETIME; DECLARE v_statut VARCHAR(20);
  DECLARE v_prix DECIMAL(8,0);    DECLARE v_bus_siege INT; DECLARE v_occupe INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    GET DIAGNOSTICS CONDITION 1 p_message = MESSAGE_TEXT;
    ROLLBACK; SET p_id_reservation = NULL;
  END;
  START TRANSACTION;
  -- (1) lecture simple : l'instantané REPEATABLE READ est créé ICI
  SELECT d.date_heure_depart, d.statut, l.prix_base INTO v_date_depart, v_statut, v_prix
  FROM depart d JOIN ligne l ON l.id_ligne = d.id_ligne WHERE d.id_depart = p_id_depart;
  IF v_statut <> 'PROGRAMME' OR v_date_depart <= NOW() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RG3 : départ fermé ou déjà parti';
  END IF;
  -- (2) verrou sur le siège : obtenu après l'attente...
  SELECT id_bus INTO v_bus_siege FROM siege WHERE id_siege = p_id_siege FOR UPDATE;
  -- (3) ... mais cette lecture simple utilise l'ancien instantané
  SELECT COUNT(*) INTO v_occupe FROM reservation
  WHERE id_depart = p_id_depart AND siege_actif = p_id_siege;
  IF v_occupe > 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Siège déjà réservé pour ce départ';
  END IF;
  INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix, statut)
  VALUES (p_id_depart, p_id_siege, p_id_client, p_id_agence, v_prix, 'EN_ATTENTE');
  SET p_id_reservation = LAST_INSERT_ID();
  COMMIT;
  SET p_message = CONCAT('OK : réservation ', p_id_reservation);
END$$
DELIMITER ;
