-- =====================================================================
-- A exécuter dans CHAQUE session (A et B) AVANT de commencer un scénario.
-- Choisit un départ à venir et un siège libre : les deux sessions
-- obtiennent donc exactement le même départ (@d) et le même siège (@s).
-- =====================================================================
USE billetterie;
SELECT MIN(id_depart) INTO @d FROM v_places_disponibles
WHERE date_heure_depart > NOW() + INTERVAL 2 DAY AND places_libres >= 2;
SELECT MIN(id_siege) INTO @s  FROM v_sieges_libres WHERE id_depart = @d;
SELECT MIN(id_siege) INTO @s2 FROM v_sieges_libres WHERE id_depart = @d AND id_siege > @s;
SELECT prix_base INTO @prix FROM depart JOIN ligne USING (id_ligne) WHERE id_depart = @d;
SELECT @d AS depart, @s AS siege, @s2 AS siege2, @prix AS prix,
       @@transaction_isolation AS isolation;
