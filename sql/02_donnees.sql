-- =====================================================================
-- Projet 8 - Billetterie LittoralExpress
-- Fichier 02 : génération du jeu de données (reproductible)
-- =====================================================================
-- Toutes les données sont FICTIVES.
-- Le jeu est généré uniquement en SQL (CTE récursives + fonction CRC32) :
--   * aucune valeur aléatoire : CRC32 donne toujours le même résultat pour
--     la même entrée, donc deux exécutions produisent les mêmes données ;
--   * les dates sont calculées par rapport au jour du chargement (@ref),
--     de sorte qu'il existe toujours des départs passés ET à venir.
-- Durée indicative : 10 à 30 secondes.
-- =====================================================================
USE billetterie;
SET SESSION cte_max_recursion_depth = 100000;
SET @ref   = CURDATE();                      -- jour du chargement
SET @debut = @ref - INTERVAL 180 DAY;        -- premier jour de départs
SET @nb_jours = 225;                         -- 180 jours passés + 45 à venir

-- ---------------------------------------------------------------------
-- 1. VILLE (12 lignes - table de paramétrage)
-- ---------------------------------------------------------------------
INSERT INTO ville (code_ville, nom_ville, region) VALUES
('DLA','Douala','Littoral'), ('YDE','Yaoundé','Centre'), ('BFS','Bafoussam','Ouest'),
('KRI','Kribi','Sud'), ('LMB','Limbé','Sud-Ouest'), ('BUE','Buea','Sud-Ouest'),
('EDE','Edéa','Littoral'), ('NKS','Nkongsamba','Littoral'), ('DSC','Dschang','Ouest'),
('BDA','Bamenda','Nord-Ouest'), ('EBW','Ebolowa','Sud'), ('BRT','Bertoua','Est');

-- ---------------------------------------------------------------------
-- 2. LIGNE (132 lignes : tous les couples de villes, dans les deux sens)
--    distance = distance à vol d'oiseau x 1,3 ; prix = 25 FCFA / km
-- ---------------------------------------------------------------------
INSERT INTO ligne (code_ligne, ville_depart, ville_arrivee, distance_km, duree_minutes, prix_base) VALUES
('DLA-YDE','DLA','YDE',265,260,6500),
('DLA-BFS','DLA','BFS',230,225,6000),
('DLA-KRI','DLA','KRI',165,165,4000),
('DLA-LMB','DLA','LMB',70,80,2000),
('DLA-BUE','DLA','BUE',70,80,2000),
('DLA-EDE','DLA','EDE',70,80,2000),
('DLA-NKS','DLA','NKS',135,140,3500),
('DLA-DSC','DLA','DSC',210,210,5000),
('DLA-BDA','DLA','BDA',285,280,7000),
('DLA-EBW','DLA','EBW',265,260,6500),
('DLA-BRT','DLA','BRT',580,550,14500),
('YDE-DLA','YDE','DLA',265,260,6500),
('YDE-BFS','YDE','BFS',280,275,7000),
('YDE-KRI','YDE','KRI',270,265,7000),
('YDE-LMB','YDE','LMB',335,325,8500),
('YDE-BUE','YDE','BUE',330,320,8000),
('YDE-EDE','YDE','EDE',200,200,5000),
('YDE-NKS','YDE','NKS',275,270,7000),
('YDE-DSC','YDE','DSC',310,300,8000),
('YDE-BDA','YDE','BDA',360,345,9000),
('YDE-EBW','YDE','EBW',150,155,4000),
('YDE-BRT','YDE','BRT',330,320,8000),
('BFS-DLA','BFS','DLA',230,225,6000),
('BFS-YDE','BFS','YDE',280,275,7000),
('BFS-KRI','BFS','KRI',375,360,9500),
('BFS-LMB','BFS','LMB',275,270,7000),
('BFS-BUE','BFS','BUE',255,250,6500),
('BFS-EDE','BFS','EDE',245,240,6000),
('BFS-NKS','BFS','NKS',105,110,2500),
('BFS-DSC','BFS','DSC',55,65,1500),
('BFS-BDA','BFS','BDA',80,90,2000),
('BFS-EBW','BFS','EBW',390,375,10000),
('BFS-BRT','BFS','BRT',485,465,12000),
('KRI-DLA','KRI','DLA',165,165,4000),
('KRI-YDE','KRI','YDE',270,265,7000),
('KRI-BFS','KRI','BFS',375,360,9500),
('KRI-LMB','KRI','LMB',185,185,4500),
('KRI-BUE','KRI','BUE',200,200,5000),
('KRI-EDE','KRI','EDE',130,135,3000),
('KRI-NKS','KRI','NKS',290,285,7000),
('KRI-DSC','KRI','DSC',365,350,9000),
('KRI-BDA','KRI','BDA',440,420,11000),
('KRI-EBW','KRI','EBW',180,180,4500),
('KRI-BRT','KRI','BRT',595,565,15000),
('LMB-DLA','LMB','DLA',70,80,2000),
('LMB-YDE','LMB','YDE',335,325,8500),
('LMB-BFS','LMB','BFS',275,270,7000),
('LMB-KRI','LMB','KRI',185,185,4500),
('LMB-BUE','LMB','BUE',30,45,1500),
('LMB-EDE','LMB','EDE',135,140,3500),
('LMB-NKS','LMB','NKS',170,170,4000),
('LMB-DSC','LMB','DSC',240,235,6000),
('LMB-BDA','LMB','BDA',310,300,8000),
('LMB-EBW','LMB','EBW',325,315,8000),
('LMB-BRT','LMB','BRT',650,615,16000),
('BUE-DLA','BUE','DLA',70,80,2000),
('BUE-YDE','BUE','YDE',330,320,8000),
('BUE-BFS','BUE','BFS',255,250,6500),
('BUE-KRI','BUE','KRI',200,200,5000),
('BUE-LMB','BUE','LMB',30,45,1500),
('BUE-EDE','BUE','EDE',140,145,3500),
('BUE-NKS','BUE','NKS',150,155,4000),
('BUE-DSC','BUE','DSC',220,220,5500),
('BUE-BDA','BUE','BDA',290,285,7000),
('BUE-EBW','BUE','EBW',330,320,8000),
('BUE-BRT','BUE','BRT',645,610,16000),
('EDE-DLA','EDE','DLA',70,80,2000),
('EDE-YDE','EDE','YDE',200,200,5000),
('EDE-BFS','EDE','BFS',245,240,6000),
('EDE-KRI','EDE','KRI',130,135,3000),
('EDE-LMB','EDE','LMB',135,140,3500),
('EDE-BUE','EDE','BUE',140,145,3500),
('EDE-NKS','EDE','NKS',170,170,4000),
('EDE-DSC','EDE','DSC',240,235,6000),
('EDE-BDA','EDE','BDA',310,300,8000),
('EDE-EBW','EDE','EBW',195,195,5000),
('EDE-BRT','EDE','BRT',525,500,13000),
('NKS-DLA','NKS','DLA',135,140,3500),
('NKS-YDE','NKS','YDE',275,270,7000),
('NKS-BFS','NKS','BFS',105,110,2500),
('NKS-KRI','NKS','KRI',290,285,7000),
('NKS-LMB','NKS','LMB',170,170,4000),
('NKS-BUE','NKS','BUE',150,155,4000),
('NKS-EDE','NKS','EDE',170,170,4000),
('NKS-DSC','NKS','DSC',75,85,2000),
('NKS-BDA','NKS','BDA',150,155,4000),
('NKS-EBW','NKS','EBW',345,335,8500),
('NKS-BRT','NKS','BRT',540,515,13500),
('DSC-DLA','DSC','DLA',210,210,5000),
('DSC-YDE','DSC','YDE',310,300,8000),
('DSC-BFS','DSC','BFS',55,65,1500),
('DSC-KRI','DSC','KRI',365,350,9000),
('DSC-LMB','DSC','LMB',240,235,6000),
('DSC-BUE','DSC','BUE',220,220,5500),
('DSC-EDE','DSC','EDE',240,235,6000),
('DSC-NKS','DSC','NKS',75,85,2000),
('DSC-BDA','DSC','BDA',75,85,2000),
('DSC-EBW','DSC','EBW',400,385,10000),
('DSC-BRT','DSC','BRT',540,515,13500),
('BDA-DLA','BDA','DLA',285,280,7000),
('BDA-YDE','BDA','YDE',360,345,9000),
('BDA-BFS','BDA','BFS',80,90,2000),
('BDA-KRI','BDA','KRI',440,420,11000),
('BDA-LMB','BDA','LMB',310,300,8000),
('BDA-BUE','BDA','BUE',290,285,7000),
('BDA-EDE','BDA','EDE',310,300,8000),
('BDA-NKS','BDA','NKS',150,155,4000),
('BDA-DSC','BDA','DSC',75,85,2000),
('BDA-EBW','BDA','EBW',465,445,11500),
('BDA-BRT','BDA','BRT',545,520,13500),
('EBW-DLA','EBW','DLA',265,260,6500),
('EBW-YDE','EBW','YDE',150,155,4000),
('EBW-BFS','EBW','BFS',390,375,10000),
('EBW-KRI','EBW','KRI',180,180,4500),
('EBW-LMB','EBW','LMB',325,315,8000),
('EBW-BUE','EBW','BUE',330,320,8000),
('EBW-EDE','EBW','EDE',195,195,5000),
('EBW-NKS','EBW','NKS',345,335,8500),
('EBW-DSC','EBW','DSC',400,385,10000),
('EBW-BDA','EBW','BDA',465,445,11500),
('EBW-BRT','EBW','BRT',440,420,11000),
('BRT-DLA','BRT','DLA',580,550,14500),
('BRT-YDE','BRT','YDE',330,320,8000),
('BRT-BFS','BRT','BFS',485,465,12000),
('BRT-KRI','BRT','KRI',595,565,15000),
('BRT-LMB','BRT','LMB',650,615,16000),
('BRT-BUE','BRT','BUE',645,610,16000),
('BRT-EDE','BRT','EDE',525,500,13000),
('BRT-NKS','BRT','NKS',540,515,13500),
('BRT-DSC','BRT','DSC',540,515,13500),
('BRT-BDA','BRT','BDA',545,520,13500),
('BRT-EBW','BRT','EBW',440,420,11000);

-- ---------------------------------------------------------------------
-- 3. AGENCE (101 lignes) : 1 canal en ligne, 12 agences, 88 points relais
-- ---------------------------------------------------------------------
INSERT INTO agence (id_agence, nom_agence, type_point, code_ville, telephone, date_ouverture)
VALUES (1, 'LittoralExpress - Vente en ligne', 'EN_LIGNE', 'DLA', '+237233400001', '2020-01-15');

INSERT INTO agence (id_agence, nom_agence, type_point, code_ville, telephone, date_ouverture)
SELECT 1 + ROW_NUMBER() OVER (ORDER BY v.code_ville), CONCAT('Agence LittoralExpress ', v.nom_ville), 'AGENCE', v.code_ville,
       CONCAT('+2372334', LPAD(ROW_NUMBER() OVER (ORDER BY v.code_ville) + 10, 5, '0')),
       '2015-03-01' + INTERVAL (ROW_NUMBER() OVER (ORDER BY v.code_ville)) * 60 DAY
FROM ville v;

INSERT INTO agence (id_agence, nom_agence, type_point, code_ville, telephone, date_ouverture)
WITH RECURSIVE seq (n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 88)
SELECT 13 + s.n, CONCAT('Point relais ', v.nom_ville, ' ', LPAD(s.n, 3, '0')),
       'RELAIS', v.code_ville,
       CONCAT('+2372335', LPAD(s.n, 5, '0')),
       '2018-01-01' + INTERVAL MOD(s.n * 53, 2000) DAY
FROM seq s
JOIN (SELECT code_ville, nom_ville, ROW_NUMBER() OVER (ORDER BY code_ville) - 1 AS rang FROM ville) v
  ON v.rang = MOD(s.n, 12);

-- ---------------------------------------------------------------------
-- 4. CLIENT (600 lignes) - noms et numéros fictifs, e-mails en .test
-- ---------------------------------------------------------------------
INSERT INTO client (id_client, nom, prenom, telephone, email, date_naissance, date_inscription)
WITH RECURSIVE seq (n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 600),
noms AS (
  SELECT n,
    ELT(1 + MOD(n * 7, 30), 'MBARGA','NGONO','ETOA','FOTSO','KAMGA','TCHOUA','NANA','ATANGANA',
        'ESSOMBA','MBALLA','NJOYA','MOUSSA','ABENA','BELLO','EKANI','NDONGO','OWONA','TAMO',
        'WAMBA','YOMBI','DJOMO','KENFACK','MBIDA','NKOULOU','ONANA','SIME','TALLA','ZANGA',
        'EBOA','NGUEMA') AS nom,
    ELT(1 + MOD(n * 11, 30), 'Jean','Marie','Paul','Aline','Joseph','Brigitte','Samuel','Esther',
        'Didier','Carine','Hugues','Sandrine','Patrick','Nadia','Eric','Ruth','Serge','Mireille',
        'Alain','Grace','Boris','Linda','Franck','Sylvie','Yannick','Clarisse','Arnaud','Laure',
        'Cyrille','Prisca') AS prenom
  FROM seq)
SELECT n, nom, prenom,
       CONCAT('+2376', LPAD(MOD(n * 7919 + 50000000, 100000000), 8, '0')),
       CASE WHEN MOD(n, 10) = 0 THEN NULL
            ELSE LOWER(CONCAT(prenom, '.', nom, n, '@mail.test')) END,
       CASE WHEN MOD(n, 15) = 0 THEN NULL
            ELSE '1960-01-01' + INTERVAL MOD(n * 373, 15000) DAY END,
       (@ref - INTERVAL (210 + MOD(n * 37, 900)) DAY) + INTERVAL MOD(n * 61, 600) MINUTE
FROM noms;

-- ---------------------------------------------------------------------
-- 5. BUS (100 lignes) et SIEGE (environ 5 000 lignes)
--    capacité selon le modèle : 70, 55, 50, 45 ou 30 places
-- ---------------------------------------------------------------------
INSERT INTO bus (id_bus, immatriculation, marque, date_mise_service, etat)
WITH RECURSIVE seq (n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 100)
SELECT n, CONCAT(ELT(1 + MOD(n, 4), 'LT','CE','OU','SU'), '-', LPAD(n, 3, '0'), '-',
              CHAR(65 + MOD(n * 7, 26)), CHAR(65 + MOD(n * 3, 26))),
       ELT(1 + MOD(n, 5), 'Yutong', 'King Long', 'Mercedes-Benz', 'Higer', 'Toyota Coaster'),
       '2015-01-01' + INTERVAL MOD(n * 97, 3000) DAY,
       CASE WHEN MOD(n, 20) = 0 THEN 'EN_MAINTENANCE' ELSE 'EN_SERVICE' END
FROM seq;

INSERT INTO siege (id_siege, id_bus, numero_siege)
WITH RECURSIVE num (k) AS (SELECT 1 UNION ALL SELECT k + 1 FROM num WHERE k < 70)
SELECT ROW_NUMBER() OVER (ORDER BY b.id_bus, num.k), b.id_bus, num.k
FROM bus b
JOIN num ON num.k <= ELT(1 + MOD(b.id_bus, 5), 70, 55, 50, 45, 30)
ORDER BY b.id_bus, num.k;

-- ---------------------------------------------------------------------
-- 6. DEPART (2 700 lignes) : 12 départs par jour pendant 225 jours
--    créneaux de 05h00 à 18h45 ; les lignes 1 et 12 (Douala <-> Yaoundé)
--    ont un départ chaque jour ; un bus fait au plus un départ par jour
-- ---------------------------------------------------------------------
INSERT INTO depart (id_depart, id_ligne, id_bus, date_heure_depart, statut)
WITH RECURSIVE jour (i) AS (SELECT 0 UNION ALL SELECT i + 1 FROM jour WHERE i < @nb_jours - 1),
creneau (k) AS (SELECT 0 UNION ALL SELECT k + 1 FROM creneau WHERE k < 11)
SELECT 1 + i * 12 + k,
       CASE k WHEN 0 THEN 1 WHEN 1 THEN 12 ELSE 1 + MOD(i * 17 + k * 11, 132) END,
       1 + MOD(i * 12 + k, 100),
       (@debut + INTERVAL i DAY) + INTERVAL (300 + k * 75) MINUTE,
       CASE WHEN (@debut + INTERVAL i DAY) + INTERVAL (300 + k * 75) MINUTE < NOW()
            THEN 'EFFECTUE' ELSE 'PROGRAMME' END
FROM jour CROSS JOIN creneau
ORDER BY i, k;

-- ---------------------------------------------------------------------
-- 7. RESERVATION (environ 90 000 lignes)
--    Pour chaque couple (départ, siège) on décide par CRC32 si le siège est
--    vendu : un couple n'est donc jamais généré deux fois (règle respectée).
--    Taux de remplissage : 55 à 95 % pour le passé, décroissant pour le
--    futur ; un départ futur sur 25 est complet (100 %).
--    Les réservations EN_ATTENTE générées sont anciennes : elles seront
--    expirées par la procédure sp_expirer_reservations (fichier 04).
-- ---------------------------------------------------------------------
INSERT INTO reservation (id_reservation, id_depart, id_siege, id_client, id_agence, date_reservation, prix, statut)
SELECT ROW_NUMBER() OVER (ORDER BY x.date_reservation, x.id_depart, x.id_siege), x.id_depart, x.id_siege, x.id_client,
       CASE WHEN x.b_agence < 40 THEN 1
            WHEN x.b_agence < 75 THEN x.agence_ville
            ELSE 14 + MOD(x.h_agence, 88) END,
       x.date_reservation, x.prix_base,
       CASE WHEN x.complet = 1 OR x.b_statut < 84 THEN 'CONFIRMEE'
            WHEN x.b_statut < 93 THEN 'ANNULEE'
            ELSE 'EN_ATTENTE' END
FROM (
  SELECT d.id_depart, s.id_siege, l.prix_base, ag.id_agence AS agence_ville,
         1 + MOD(CRC32(CONCAT('c', d.id_depart, '-', s.numero_siege)), 600)       AS id_client,
         MOD(CRC32(CONCAT('a', d.id_depart, '-', s.numero_siege)), 100)           AS b_agence,
         CRC32(CONCAT('h', d.id_depart, '-', s.numero_siege))                     AS h_agence,
         MOD(CRC32(CONCAT('s', d.id_depart, '-', s.numero_siege)), 100)           AS b_statut,
         LEAST(d.date_heure_depart - INTERVAL (60 + MOD(CRC32(CONCAT('t', d.id_depart, '-', s.numero_siege)), 28800)) MINUTE,
               NOW() - INTERVAL (60 + MOD(CRC32(CONCAT('u', d.id_depart, '-', s.numero_siege)), 5000)) MINUTE)
                                                                                   AS date_reservation,
         CASE WHEN d.date_heure_depart >= NOW() AND MOD(d.id_depart, 25) = 0 THEN 1 ELSE 0 END AS complet,
         CASE WHEN d.date_heure_depart < NOW()
              THEN 55 + MOD(CRC32(CONCAT('f', d.id_depart)), 41)
              WHEN MOD(d.id_depart, 25) = 0 THEN 100
              ELSE GREATEST(5, 85 - 2 * DATEDIFF(d.date_heure_depart, NOW()))
                   + MOD(CRC32(CONCAT('f', d.id_depart)), 10) END                 AS taux
  FROM depart d
  JOIN ligne l  ON l.id_ligne = d.id_ligne
  JOIN siege s  ON s.id_bus = d.id_bus
  JOIN agence ag ON ag.type_point = 'AGENCE' AND ag.code_ville = l.ville_depart
) AS x
WHERE MOD(CRC32(CONCAT('r', x.id_depart, '-', x.id_siege)), 100) < x.taux
ORDER BY x.date_reservation, x.id_depart, x.id_siege;

-- ---------------------------------------------------------------------
-- 8. PAIEMENT : toutes les réservations confirmées + 70 % des annulées
--    (paiement effectué moins de 15 minutes après la réservation)
-- ---------------------------------------------------------------------
INSERT INTO paiement (id_reservation, montant, mode_paiement, reference, date_paiement)
SELECT r.id_reservation, r.prix,
       CASE WHEN r.id_agence = 1
            THEN ELT(1 + MOD(CRC32(CONCAT('m', r.id_reservation)), 3), 'ORANGE_MONEY', 'MTN_MOMO', 'CARTE')
            ELSE ELT(1 + MOD(CRC32(CONCAT('m', r.id_reservation)), 5), 'ESPECES', 'ESPECES', 'ORANGE_MONEY', 'MTN_MOMO', 'CARTE')
       END,
       CONCAT('PAY', LPAD(r.id_reservation, 9, '0')),
       r.date_reservation + INTERVAL (1 + MOD(r.id_reservation, 13)) MINUTE
FROM reservation r
WHERE r.statut = 'CONFIRMEE'
   OR (r.statut = 'ANNULEE' AND MOD(CRC32(CONCAT('p', r.id_reservation)), 10) < 7)
ORDER BY r.id_reservation;

-- ---------------------------------------------------------------------
-- 9. ANNULATION : une ligne par réservation ANNULEE
-- ---------------------------------------------------------------------
INSERT INTO annulation (id_reservation, date_annulation, motif, initiateur)
SELECT r.id_reservation,
       LEAST(r.date_reservation + INTERVAL (20 + MOD(CRC32(CONCAT('d', r.id_reservation)), 14400)) MINUTE,
             d.date_heure_depart - INTERVAL 30 MINUTE,
             NOW() - INTERVAL 5 MINUTE),
       ELT(1 + MOD(r.id_reservation, 5), 'Changement de programme', 'Voyage reporté',
           'Problème de santé', 'Erreur de réservation', 'Raison familiale'),
       'CLIENT'
FROM reservation r
JOIN depart d ON d.id_depart = r.id_depart
WHERE r.statut = 'ANNULEE'
ORDER BY r.id_reservation;

-- ---------------------------------------------------------------------
-- 10. REMBOURSEMENT : uniquement si la réservation annulée avait été payée
--     90 % du prix si l'annulation a lieu 24 h ou plus avant le départ,
--     50 % sinon (règle de gestion RG7)
-- ---------------------------------------------------------------------
INSERT INTO remboursement (id_annulation, montant, date_remboursement, statut)
SELECT a.id_annulation,
       ROUND(p.montant * CASE WHEN TIMESTAMPDIFF(HOUR, a.date_annulation, d.date_heure_depart) >= 24
                              THEN 0.90 ELSE 0.50 END),
       LEAST(a.date_annulation + INTERVAL 1 DAY, NOW()),
       CASE WHEN a.date_annulation + INTERVAL 1 DAY < NOW() THEN 'EFFECTUE' ELSE 'EN_COURS' END
FROM annulation a
JOIN reservation r ON r.id_reservation = a.id_reservation
JOIN paiement p    ON p.id_reservation = r.id_reservation
JOIN depart d      ON d.id_depart = r.id_depart
ORDER BY a.id_annulation;

-- ---------------------------------------------------------------------
-- 11. LISTE_ATTENTE
--     - départs passés (1 sur 10) : 3 demandes servies ou abandonnées
--     - départs futurs complets   : 4 demandes encore en attente
-- ---------------------------------------------------------------------
INSERT INTO liste_attente (id_depart, id_client, date_demande, statut)
WITH RECURSIVE k (n) AS (SELECT 0 UNION ALL SELECT n + 1 FROM k WHERE n < 3)
SELECT d.id_depart,
       1 + MOD(d.id_depart * 7 + k.n * 131, 600),
       LEAST(d.date_heure_depart - INTERVAL (k.n + 1) DAY, NOW() - INTERVAL (k.n + 1) HOUR),
       CASE WHEN d.date_heure_depart >= NOW() THEN 'EN_ATTENTE'
            WHEN MOD(d.id_depart + k.n, 3) = 0 THEN 'SERVIE'
            ELSE 'ABANDONNEE' END
FROM depart d
JOIN k ON (d.date_heure_depart <  NOW() AND MOD(d.id_depart, 10) = 0 AND k.n < 3)
       OR (d.date_heure_depart >= NOW() AND MOD(d.id_depart, 25) = 0)
ORDER BY d.id_depart, k.n;

-- ---------------------------------------------------------------------
-- Statistiques à jour pour l'optimiseur, puis contrôle des volumes
-- ---------------------------------------------------------------------
ANALYZE TABLE ville, agence, bus, siege, ligne, depart, client, reservation,
              paiement, annulation, remboursement, liste_attente;

SELECT 'ville' AS table_name, COUNT(*) AS nb_lignes FROM ville
UNION ALL SELECT 'ligne', COUNT(*) FROM ligne
UNION ALL SELECT 'agence', COUNT(*) FROM agence
UNION ALL SELECT 'client', COUNT(*) FROM client
UNION ALL SELECT 'bus', COUNT(*) FROM bus
UNION ALL SELECT 'siege', COUNT(*) FROM siege
UNION ALL SELECT 'depart', COUNT(*) FROM depart
UNION ALL SELECT 'reservation', COUNT(*) FROM reservation
UNION ALL SELECT 'paiement', COUNT(*) FROM paiement
UNION ALL SELECT 'annulation', COUNT(*) FROM annulation
UNION ALL SELECT 'remboursement', COUNT(*) FROM remboursement
UNION ALL SELECT 'liste_attente', COUNT(*) FROM liste_attente;
