#!/bin/bash
# Rejoue automatiquement le scénario 4 (interblocage) avec deux sessions
M="mysql -uroot -proot2026 --default-character-set=utf8mb4 billetterie"
PREP="source /projet/tests/concurrence/00_preparation.sql;"
( $M -e "$PREP START TRANSACTION; SELECT * FROM siege WHERE id_siege=@s FOR UPDATE; DO SLEEP(2); SELECT 'A demande @s2' AS etape; SELECT * FROM siege WHERE id_siege=@s2 FOR UPDATE; SELECT 'A obtient @s2' AS etape; COMMIT;" 2>&1 | grep -v Warn | sed 's/^/[A] /' ) &
sleep 1
( $M -e "$PREP START TRANSACTION; SELECT * FROM siege WHERE id_siege=@s2 FOR UPDATE; DO SLEEP(2); SELECT 'B demande @s' AS etape; SELECT * FROM siege WHERE id_siege=@s FOR UPDATE; COMMIT;" 2>&1 | grep -v Warn | sed 's/^/[B] /' ) &
wait
echo "----- extrait de SHOW ENGINE INNODB STATUS -----"
$M -e "SHOW ENGINE INNODB STATUS\G" 2>/dev/null | sed -n '/LATEST DETECTED DEADLOCK/,/WE ROLL BACK/p' | grep -E "DEADLOCK|TRANSACTION \(|WAITING|HOLDS|ROLL BACK|SELECT|index PRIMARY" | head -20
