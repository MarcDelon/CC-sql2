-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 01 : création de la base, des tables et des contraintes
-- SGBD : MySQL 8.0 (moteur InnoDB : transactions + verrous de ligne)
-- =====================================================================
-- Ordre d'exécution : 01 -> 02 -> 03 -> 04 -> 05 (voir README.md)
-- Ce script peut être rejoué : il supprime puis recrée la base.
-- =====================================================================

DROP DATABASE IF EXISTS billetterie;
CREATE DATABASE billetterie
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
USE billetterie;

-- ---------------------------------------------------------------------
-- VILLE (table de paramétrage) : les villes desservies
-- DF : code_ville -> nom_ville, region
-- ---------------------------------------------------------------------
CREATE TABLE ville (
  code_ville  CHAR(3)     NOT NULL,
  nom_ville   VARCHAR(50) NOT NULL,
  region      VARCHAR(30) NOT NULL,
  CONSTRAINT pk_ville      PRIMARY KEY (code_ville),
  CONSTRAINT uq_ville_nom  UNIQUE (nom_ville),
  CONSTRAINT ck_ville_code CHECK (code_ville = UPPER(code_ville))
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- AGENCE : guichets de la compagnie, points relais et canal en ligne
-- DF : id_agence -> nom_agence, type_point, code_ville, telephone, date_ouverture
-- ---------------------------------------------------------------------
CREATE TABLE agence (
  id_agence       INT          NOT NULL AUTO_INCREMENT,
  nom_agence      VARCHAR(80)  NOT NULL,
  type_point      ENUM('AGENCE','RELAIS','EN_LIGNE') NOT NULL DEFAULT 'AGENCE',
  code_ville      CHAR(3)      NOT NULL,
  telephone       VARCHAR(13)  NOT NULL,
  date_ouverture  DATE         NOT NULL DEFAULT (CURRENT_DATE),
  CONSTRAINT pk_agence       PRIMARY KEY (id_agence),
  CONSTRAINT uq_agence_nom   UNIQUE (nom_agence),
  CONSTRAINT uq_agence_tel   UNIQUE (telephone),
  CONSTRAINT fk_agence_ville FOREIGN KEY (code_ville) REFERENCES ville (code_ville)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- BUS : la flotte de véhicules
-- DF : id_bus -> immatriculation, marque, date_mise_service, etat
-- (la capacité n'est pas stockée : elle se calcule par COUNT des sièges)
-- ---------------------------------------------------------------------
CREATE TABLE bus (
  id_bus             INT         NOT NULL AUTO_INCREMENT,
  immatriculation    VARCHAR(12) NOT NULL,
  marque             VARCHAR(30) NOT NULL,
  date_mise_service  DATE        NOT NULL,
  etat               ENUM('EN_SERVICE','EN_MAINTENANCE','REFORME') NOT NULL DEFAULT 'EN_SERVICE',
  CONSTRAINT pk_bus        PRIMARY KEY (id_bus),
  CONSTRAINT uq_bus_immat  UNIQUE (immatriculation)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- SIEGE : chaque siège physique d'un bus
-- DF : id_siege -> id_bus, numero_siege ;  (id_bus, numero_siege) -> id_siege
-- ---------------------------------------------------------------------
CREATE TABLE siege (
  id_siege      INT               NOT NULL AUTO_INCREMENT,
  id_bus        INT               NOT NULL,
  numero_siege  TINYINT UNSIGNED  NOT NULL,
  CONSTRAINT pk_siege         PRIMARY KEY (id_siege),
  CONSTRAINT uq_siege_bus_num UNIQUE (id_bus, numero_siege),
  CONSTRAINT fk_siege_bus     FOREIGN KEY (id_bus) REFERENCES bus (id_bus),
  CONSTRAINT ck_siege_numero  CHECK (numero_siege BETWEEN 1 AND 70)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- LIGNE : liaison entre une ville de départ et une ville d'arrivée
-- DF : id_ligne -> code_ligne, ville_depart, ville_arrivee, distance_km,
--                  duree_minutes, prix_base
-- ---------------------------------------------------------------------
CREATE TABLE ligne (
  id_ligne       INT                NOT NULL AUTO_INCREMENT,
  code_ligne     VARCHAR(7)         NOT NULL,
  ville_depart   CHAR(3)            NOT NULL,
  ville_arrivee  CHAR(3)            NOT NULL,
  distance_km    SMALLINT UNSIGNED  NOT NULL,
  duree_minutes  SMALLINT UNSIGNED  NOT NULL,
  prix_base      DECIMAL(8,0)       NOT NULL,          -- en FCFA
  CONSTRAINT pk_ligne           PRIMARY KEY (id_ligne),
  CONSTRAINT uq_ligne_code      UNIQUE (code_ligne),
  CONSTRAINT uq_ligne_trajet    UNIQUE (ville_depart, ville_arrivee),
  CONSTRAINT fk_ligne_vdep      FOREIGN KEY (ville_depart)  REFERENCES ville (code_ville),
  CONSTRAINT fk_ligne_varr      FOREIGN KEY (ville_arrivee) REFERENCES ville (code_ville),
  CONSTRAINT ck_ligne_villes    CHECK (ville_depart <> ville_arrivee),
  CONSTRAINT ck_ligne_distance  CHECK (distance_km > 0),
  CONSTRAINT ck_ligne_duree     CHECK (duree_minutes > 0),
  CONSTRAINT ck_ligne_prix      CHECK (prix_base >= 500)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- DEPART : un voyage précis (une ligne, un bus, une date et une heure)
-- DF : id_depart -> id_ligne, id_bus, date_heure_depart, statut
-- Règle : un bus ne peut pas avoir deux départs à la même date/heure
-- ---------------------------------------------------------------------
CREATE TABLE depart (
  id_depart          INT       NOT NULL AUTO_INCREMENT,
  id_ligne           INT       NOT NULL,
  id_bus             INT       NOT NULL,
  date_heure_depart  DATETIME  NOT NULL,
  statut             ENUM('PROGRAMME','EFFECTUE','ANNULE') NOT NULL DEFAULT 'PROGRAMME',
  CONSTRAINT pk_depart          PRIMARY KEY (id_depart),
  CONSTRAINT uq_depart_bus_date UNIQUE (id_bus, date_heure_depart),
  CONSTRAINT fk_depart_ligne    FOREIGN KEY (id_ligne) REFERENCES ligne (id_ligne),
  CONSTRAINT fk_depart_bus      FOREIGN KEY (id_bus)   REFERENCES bus (id_bus)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- CLIENT : les voyageurs (données FICTIVES uniquement)
-- DF : id_client -> nom, prenom, telephone, email, date_naissance, date_inscription
-- ---------------------------------------------------------------------
CREATE TABLE client (
  id_client         INT           NOT NULL AUTO_INCREMENT,
  nom               VARCHAR(50)   NOT NULL,
  prenom            VARCHAR(50)   NOT NULL,
  telephone         VARCHAR(13)   NOT NULL,
  email             VARCHAR(100)  NULL,
  date_naissance    DATE          NULL,
  date_inscription  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_client        PRIMARY KEY (id_client),
  CONSTRAINT uq_client_tel    UNIQUE (telephone),
  CONSTRAINT uq_client_email  UNIQUE (email),
  CONSTRAINT ck_client_tel    CHECK (telephone REGEXP '^\\+2376[0-9]{8}$'),
  CONSTRAINT ck_client_email  CHECK (email IS NULL OR email LIKE '%_@_%._%')
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- RESERVATION : un siège d'un départ attribué à un client
-- DF : id_reservation -> id_depart, id_siege, id_client, id_agence,
--                        date_reservation, prix, statut
-- prix = prix payé au moment de la vente (valeur historique, voir rapport)
--
-- REGLE CLE DU PROJET : un même siège ne peut être vendu qu'une seule fois
-- pour un même départ.  La colonne calculée siege_actif vaut id_siege tant
-- que la réservation est active (EN_ATTENTE ou CONFIRMEE) et NULL sinon.
-- La contrainte UNIQUE (id_depart, siege_actif) interdit donc deux
-- réservations actives sur le même siège, tout en permettant de revendre
-- un siège annulé ou expiré (MySQL accepte plusieurs NULL dans un UNIQUE).
-- ---------------------------------------------------------------------
CREATE TABLE reservation (
  id_reservation    INT           NOT NULL AUTO_INCREMENT,
  id_depart         INT           NOT NULL,
  id_siege          INT           NOT NULL,
  id_client         INT           NOT NULL,
  id_agence         INT           NOT NULL,
  date_reservation  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  prix              DECIMAL(8,0)  NOT NULL,
  statut            ENUM('EN_ATTENTE','CONFIRMEE','ANNULEE','EXPIREE') NOT NULL DEFAULT 'EN_ATTENTE',
  siege_actif       INT GENERATED ALWAYS AS
                    (CASE WHEN statut IN ('EN_ATTENTE','CONFIRMEE') THEN id_siege END) STORED,
  CONSTRAINT pk_reservation        PRIMARY KEY (id_reservation),
  CONSTRAINT uq_siege_par_depart   UNIQUE (id_depart, siege_actif),
  CONSTRAINT fk_reservation_depart FOREIGN KEY (id_depart) REFERENCES depart (id_depart),
  CONSTRAINT fk_reservation_siege  FOREIGN KEY (id_siege)  REFERENCES siege (id_siege),
  CONSTRAINT fk_reservation_client FOREIGN KEY (id_client) REFERENCES client (id_client),
  CONSTRAINT fk_reservation_agence FOREIGN KEY (id_agence) REFERENCES agence (id_agence),
  CONSTRAINT ck_reservation_prix   CHECK (prix > 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- PAIEMENT : au plus un paiement par réservation
-- DF : id_paiement -> id_reservation, montant, mode_paiement, reference, date_paiement
-- ---------------------------------------------------------------------
CREATE TABLE paiement (
  id_paiement     INT           NOT NULL AUTO_INCREMENT,
  id_reservation  INT           NOT NULL,
  montant         DECIMAL(8,0)  NOT NULL,
  mode_paiement   ENUM('ESPECES','ORANGE_MONEY','MTN_MOMO','CARTE') NOT NULL,
  reference       VARCHAR(20)   NOT NULL,
  date_paiement   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_paiement              PRIMARY KEY (id_paiement),
  CONSTRAINT uq_paiement_reservation  UNIQUE (id_reservation),
  CONSTRAINT uq_paiement_reference    UNIQUE (reference),
  CONSTRAINT fk_paiement_reservation  FOREIGN KEY (id_reservation) REFERENCES reservation (id_reservation),
  CONSTRAINT ck_paiement_montant      CHECK (montant > 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- ANNULATION : au plus une annulation par réservation
-- DF : id_annulation -> id_reservation, date_annulation, motif, initiateur
-- ---------------------------------------------------------------------
CREATE TABLE annulation (
  id_annulation    INT           NOT NULL AUTO_INCREMENT,
  id_reservation   INT           NOT NULL,
  date_annulation  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  motif            VARCHAR(150)  NOT NULL,
  initiateur       ENUM('CLIENT','COMPAGNIE') NOT NULL DEFAULT 'CLIENT',
  CONSTRAINT pk_annulation              PRIMARY KEY (id_annulation),
  CONSTRAINT uq_annulation_reservation  UNIQUE (id_reservation),
  CONSTRAINT fk_annulation_reservation  FOREIGN KEY (id_reservation) REFERENCES reservation (id_reservation)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- REMBOURSEMENT : au plus un remboursement par annulation
-- DF : id_remboursement -> id_annulation, montant, date_remboursement, statut
-- ---------------------------------------------------------------------
CREATE TABLE remboursement (
  id_remboursement    INT           NOT NULL AUTO_INCREMENT,
  id_annulation       INT           NOT NULL,
  montant             DECIMAL(8,0)  NOT NULL,
  date_remboursement  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  statut              ENUM('EN_COURS','EFFECTUE') NOT NULL DEFAULT 'EN_COURS',
  CONSTRAINT pk_remboursement             PRIMARY KEY (id_remboursement),
  CONSTRAINT uq_remboursement_annulation  UNIQUE (id_annulation),
  CONSTRAINT fk_remboursement_annulation  FOREIGN KEY (id_annulation) REFERENCES annulation (id_annulation),
  CONSTRAINT ck_remboursement_montant     CHECK (montant >= 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- LISTE_ATTENTE : association porteuse de données entre CLIENT et DEPART
-- Clé composée (id_depart, id_client) : un client ne s'inscrit qu'une fois
-- DF : (id_depart, id_client) -> date_demande, statut
-- ---------------------------------------------------------------------
CREATE TABLE liste_attente (
  id_depart     INT       NOT NULL,
  id_client     INT       NOT NULL,
  date_demande  DATETIME  NOT NULL DEFAULT CURRENT_TIMESTAMP,
  statut        ENUM('EN_ATTENTE','SERVIE','ABANDONNEE') NOT NULL DEFAULT 'EN_ATTENTE',
  CONSTRAINT pk_liste_attente PRIMARY KEY (id_depart, id_client),
  CONSTRAINT fk_attente_depart FOREIGN KEY (id_depart) REFERENCES depart (id_depart),
  CONSTRAINT fk_attente_client FOREIGN KEY (id_client) REFERENCES client (id_client)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- JOURNAL_AUDIT : table technique alimentée uniquement par les déclencheurs
-- ---------------------------------------------------------------------
CREATE TABLE journal_audit (
  id_audit          BIGINT        NOT NULL AUTO_INCREMENT,
  table_cible       VARCHAR(30)   NOT NULL,
  operation         ENUM('INSERT','UPDATE','DELETE') NOT NULL,
  id_enregistrement INT           NOT NULL,
  ancienne_valeur   VARCHAR(100)  NULL,
  nouvelle_valeur   VARCHAR(100)  NULL,
  utilisateur       VARCHAR(100)  NOT NULL,
  date_operation    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_journal_audit PRIMARY KEY (id_audit)
) ENGINE = InnoDB;

-- Vérification rapide : 13 tables attendues
SELECT COUNT(*) AS nb_tables
FROM information_schema.tables
WHERE table_schema = 'billetterie';
