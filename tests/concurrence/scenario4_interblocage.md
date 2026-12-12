# Scénario 4 - Interblocage (deadlock) provoqué, expliqué puis corrigé

Situation : deux réservations de groupe de 2 sièges, prises dans l'ordre inverse.

| Étape | Session A (groupe : sièges @s puis @s2)          | Session B (groupe : sièges @s2 puis @s)          |
|-------|--------------------------------------------------|--------------------------------------------------|
| 0     | préparation                                      | préparation                                      |
| 1     | `START TRANSACTION;`                             | `START TRANSACTION;`                             |
| 2     | `SELECT * FROM siege WHERE id_siege=@s FOR UPDATE;`  |                                              |
| 3     |                                                  | `SELECT * FROM siege WHERE id_siege=@s2 FOR UPDATE;` |
| 4     | `SELECT * FROM siege WHERE id_siege=@s2 FOR UPDATE;` -> **attend B** |                          |
| 5     |                                                  | `SELECT * FROM siege WHERE id_siege=@s FOR UPDATE;` -> `ERROR 1213 (40001): Deadlock found when trying to get lock; try restarting transaction` |
| 6     | le verrou est obtenu, A continue ; `COMMIT;`     | B a été annulée automatiquement (victime)       |

## Diagnostic (journal du SGBD)

```sql
SHOW ENGINE INNODB STATUS\G
```
Section `LATEST DETECTED DEADLOCK` : on y lit la transaction (1) qui détient le
verrou sur @s et attend @s2, la transaction (2) qui détient @s2 et attend @s,
et la ligne `WE ROLL BACK TRANSACTION (2)`.
Le serveur est lancé avec `--innodb-print-all-deadlocks=ON` : chaque
interblocage est aussi écrit dans le journal d'erreurs (`docker logs billetterie_mysql`).

## Correction retenue

Toujours verrouiller les sièges **dans le même ordre** (ordre croissant
d'identifiant), en une seule instruction :

```sql
SELECT * FROM siege WHERE id_siege IN (@s, @s2) ORDER BY id_siege FOR UPDATE;
```
Rejouer le scénario avec cette instruction dans les deux sessions : B attend
simplement la fin de A, il n'y a plus d'interblocage.
