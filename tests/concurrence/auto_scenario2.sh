#!/bin/bash
# Rejoue automatiquement le scénario 2 (code naïf sans verrou, UNIQUE protège)
M="mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie"
PREP="source /projet/tests/concurrence/00_preparation.sql;"
CHECK="SELECT COUNT(*) AS deja_pris FROM reservation WHERE id_depart=@d AND id_siege=@s AND statut IN ('EN_ATTENTE','CONFIRMEE');"
( $M -e "$PREP START TRANSACTION; $CHECK DO SLEEP(1); INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,50,2,@prix); SELECT 'A a insere, attend 3 s avant COMMIT' AS etape; DO SLEEP(3); COMMIT; SELECT 'A COMMIT' AS etape;" 2>&1 | grep -v Warn | sed 's/^/[A] /' ) &
sleep 0.5
( $M -e "$PREP START TRANSACTION; $CHECK DO SLEEP(1.5); SELECT 'B insere (va attendre)' AS etape; INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,51,1,@prix); COMMIT;" 2>&1 | grep -v Warn | sed 's/^/[B] /' ) &
wait
