#!/bin/bash
# Rejoue automatiquement le scénario 3 : READ COMMITTED vs REPEATABLE READ vs SERIALIZABLE
M="mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie"
PREP="source /projet/tests/concurrence/00_preparation.sql;"
LIRE="SELECT places_libres FROM v_places_disponibles WHERE id_depart=@d;"
for NIV in "READ COMMITTED" "REPEATABLE READ"; do
  echo "===== $NIV ====="
  ( $M -e "$PREP SET SESSION TRANSACTION ISOLATION LEVEL $NIV; START TRANSACTION; SELECT 'lecture 1' AS etape; $LIRE DO SLEEP(5); SELECT 'lecture 2 (apres la vente de B)' AS etape; $LIRE COMMIT;" 2>&1 | grep -v Warn | grep -v "depart\|^[0-9]*	[0-9]" | sed 's/^/[A] /' ) &
  sleep 1
  $M -e "$PREP CALL sp_reserver(@d,@s,60,1,@id,@msg); SELECT @msg AS vente_B;" 2>&1 | grep -v Warn | grep -v "depart\|^[0-9]*	[0-9]" | sed 's/^/[B] /'
  wait
done
echo "===== SERIALIZABLE ====="
REQ="SELECT COUNT(*) AS occupe FROM reservation WHERE id_depart=@d AND siege_actif=@s;"
( $M -e "$PREP SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE; START TRANSACTION; $REQ DO SLEEP(1.5); SELECT 'A insere' AS etape; INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,70,1,@prix); SELECT 'A insertion reussie' AS etape; COMMIT;" 2>&1 | grep -v Warn | grep -v "depart\|^[0-9]*	[0-9]*	" | sed 's/^/[A] /' ) &
sleep 0.5
( $M -e "$PREP SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE; START TRANSACTION; $REQ DO SLEEP(2); SELECT 'B insere' AS etape; INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,71,1,@prix); COMMIT;" 2>&1 | grep -v Warn | grep -v "depart\|^[0-9]*	[0-9]*	" | sed 's/^/[B] /' ) &
wait
