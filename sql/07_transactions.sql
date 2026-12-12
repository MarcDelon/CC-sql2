-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 07 : transactions illustrées (COMMIT, ROLLBACK, SAVEPOINT)
-- =====================================================================
-- Rappel ACID :
--  A - Atomicité  : tout ou rien
--  C - Cohérence  : la base passe d'un état valide à un autre (contraintes)
--  I - Isolation  : les transactions simultanées ne se gênent pas
--  D - Durabilité : après COMMIT, la donnée survit à une panne
-- =====================================================================
USE billetterie;

-- Préparation : un départ à venir (dans plus de 2 jours) et 3 sièges libres
SELECT MIN(id_depart) INTO @d
FROM v_places_disponibles
WHERE date_heure_depart > NOW() + INTERVAL 2 DAY AND places_libres >= 3;

SELECT MIN(id_siege) INTO @s1 FROM v_sieges_libres WHERE id_depart = @d;
SELECT MIN(id_siege) INTO @s2 FROM v_sieges_libres WHERE id_depart = @d AND id_siege > @s1;
SELECT MIN(id_siege) INTO @s3 FROM v_sieges_libres WHERE id_depart = @d AND id_siege > @s2;
SELECT prix_base INTO @prix FROM ligne JOIN depart USING (id_ligne) WHERE id_depart = @d;
SELECT @d AS depart, @s1 AS siege1, @s2 AS siege2, @s3 AS siege3, @prix AS prix;

-- =====================================================================
-- T1 - COMMIT : vente complète d'un billet au guichet
--   réservation + paiement + confirmation = une seule unité de travail
-- =====================================================================
START TRANSACTION;
  INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix, statut)
  VALUES (@d, @s1, 25, 2, @prix, 'EN_ATTENTE');
  SET @r1 = LAST_INSERT_ID();

  INSERT INTO paiement (id_reservation, montant, mode_paiement, reference)
  VALUES (@r1, @prix, 'ESPECES', CONCAT('PAY', LPAD(@r1, 9, '0')));

  UPDATE reservation SET statut = 'CONFIRMEE' WHERE id_reservation = @r1;
COMMIT;

-- Vérification : la réservation existe, statut CONFIRMEE, avec son paiement
SELECT r.id_reservation, r.statut, p.montant, p.mode_paiement
FROM reservation r JOIN paiement p ON p.id_reservation = r.id_reservation
WHERE r.id_reservation = @r1;

-- =====================================================================
-- T2 - ROLLBACK : le client renonce pendant la saisie
--   la réservation est visible DANS la transaction, puis disparaît
-- =====================================================================
START TRANSACTION;
  INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix, statut)
  VALUES (@d, @s2, 26, 2, @prix, 'EN_ATTENTE');
  SET @r2 = LAST_INSERT_ID();
  SELECT 'avant ROLLBACK' AS moment, COUNT(*) AS trouvee
  FROM reservation WHERE id_reservation = @r2;
ROLLBACK;

SELECT 'apres ROLLBACK' AS moment, COUNT(*) AS trouvee
FROM reservation WHERE id_reservation = @r2;
-- -> 0 : rien n'a été enregistré, le siège @s2 est toujours libre

-- =====================================================================
-- T3 - SAVEPOINT : réservation de groupe (3 sièges)
--   le 3e siège pose problème : on annule seulement ce 3e siège
-- =====================================================================
START TRANSACTION;
  INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix, statut)
  VALUES (@d, @s2, 27, 1, @prix, 'EN_ATTENTE');
  SAVEPOINT apres_siege_2;

  INSERT INTO reservation (id_depart, id_siege, id_client, id_agence, prix, statut)
  VALUES (@d, @s3, 27, 1, @prix, 'EN_ATTENTE');
  -- le client change d'avis pour le 3e siège :
  ROLLBACK TO SAVEPOINT apres_siege_2;
COMMIT;

SELECT id_reservation, id_siege, statut
FROM reservation
WHERE id_depart = @d AND id_client = 27 AND id_siege IN (@s2, @s3);
-- -> une seule ligne (siège @s2) : le siège @s3 n'a pas été réservé

-- =====================================================================
-- T4 - ROLLBACK automatique sur erreur (procédure sp_annuler / sp_payer)
--   tentative de payer un montant faux : le déclencheur RG5 refuse,
--   le gestionnaire d'erreur de la procédure fait ROLLBACK
-- =====================================================================
CALL sp_reserver(@d, @s3, 28, 3, @r4, @msg);
SELECT @r4 AS reservation, @msg AS message;

-- paiement direct avec un montant faux -> erreur RG5 (le script s'arrête
-- ici si on l'exécute en ligne de commande ; le lancer à la main en démo) :
-- INSERT INTO paiement (id_reservation, montant, mode_paiement, reference)
-- VALUES (@r4, 100, 'ESPECES', 'PAYTEST0001');

-- paiement correct par la procédure (transaction interne) :
CALL sp_payer(@r4, 'ORANGE_MONEY', @msg);
SELECT @msg AS message;

-- annulation : annulation + statut + remboursement dans UNE transaction
CALL sp_annuler(@r4, 'Voyage reporté', @rembourse, @msg);
SELECT @rembourse AS rembourse_fcfa, @msg AS message;

-- trace complète dans le journal d'audit
SELECT id_audit, operation, ancienne_valeur, nouvelle_valeur, utilisateur, date_operation
FROM journal_audit
WHERE table_cible = 'reservation' AND id_enregistrement = @r4
ORDER BY id_audit;
