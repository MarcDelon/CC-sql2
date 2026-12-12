-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 05 : sécurité - rôles, utilisateurs, GRANT / REVOKE
-- =====================================================================
-- 3 profils :
--   r_guichetier   : consulte les départs et vend des billets UNIQUEMENT
--                    via les procédures (pas d'INSERT/UPDATE direct)
--   r_gestionnaire : lit toutes les tables (statistiques) et gère les
--                    départs, mais ne touche pas aux réservations
--   r_admin        : tous les droits sur la base
-- Les mots de passe ci-dessous sont des mots de passe de TEST (projet
-- local). En production ils seraient différents et stockés à part.
-- =====================================================================
USE billetterie;

DROP USER IF EXISTS 'guichet_douala'@'%', 'gestionnaire'@'%', 'admin_billet'@'%';
DROP ROLE IF EXISTS 'r_guichetier', 'r_gestionnaire', 'r_admin';

CREATE ROLE 'r_guichetier', 'r_gestionnaire', 'r_admin';

-- ----- Rôle guichetier ------------------------------------------------
GRANT SELECT ON billetterie.v_places_disponibles TO 'r_guichetier';
GRANT SELECT ON billetterie.v_sieges_libres      TO 'r_guichetier';
GRANT SELECT ON billetterie.v_billet             TO 'r_guichetier';
GRANT SELECT (id_client, nom, prenom, telephone) ON billetterie.client TO 'r_guichetier';
GRANT EXECUTE ON PROCEDURE billetterie.sp_reserver TO 'r_guichetier';
GRANT EXECUTE ON PROCEDURE billetterie.sp_payer    TO 'r_guichetier';
GRANT EXECUTE ON PROCEDURE billetterie.sp_annuler  TO 'r_guichetier';

-- ----- Rôle gestionnaire ----------------------------------------------
GRANT SELECT ON billetterie.* TO 'r_gestionnaire';
GRANT INSERT, UPDATE ON billetterie.depart TO 'r_gestionnaire';
GRANT INSERT, UPDATE ON billetterie.ligne  TO 'r_gestionnaire';
GRANT INSERT, UPDATE ON billetterie.bus    TO 'r_gestionnaire';
GRANT INSERT ON billetterie.siege          TO 'r_gestionnaire';

-- ----- Rôle administrateur --------------------------------------------
GRANT ALL PRIVILEGES ON billetterie.* TO 'r_admin';

-- ----- Utilisateurs ---------------------------------------------------
CREATE USER 'guichet_douala'@'%' IDENTIFIED BY 'Guichet#2026';
CREATE USER 'gestionnaire'@'%'   IDENTIFIED BY 'Gestion#2026';
CREATE USER 'admin_billet'@'%'   IDENTIFIED BY 'Admin#2026';

GRANT 'r_guichetier'   TO 'guichet_douala'@'%';
GRANT 'r_gestionnaire' TO 'gestionnaire'@'%';
GRANT 'r_admin'        TO 'admin_billet'@'%';

-- Le rôle est actif automatiquement à la connexion
SET DEFAULT ROLE ALL TO 'guichet_douala'@'%', 'gestionnaire'@'%', 'admin_billet'@'%';

-- ----- Contrôle -------------------------------------------------------
SHOW GRANTS FOR 'r_guichetier';
SHOW GRANTS FOR 'r_gestionnaire';

-- ----- Démonstration REVOKE (à jouer en soutenance) --------------------
-- 1) le guichetier perd le droit d'annuler :
--      REVOKE EXECUTE ON PROCEDURE billetterie.sp_annuler FROM 'r_guichetier';
-- 2) connecté en guichet_douala, CALL sp_annuler(...) renvoie l'erreur 1370
--    "execute command denied"
-- 3) on rend le droit :
--      GRANT EXECUTE ON PROCEDURE billetterie.sp_annuler TO 'r_guichetier';
