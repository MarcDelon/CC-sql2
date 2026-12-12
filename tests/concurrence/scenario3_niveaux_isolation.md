# Scénario 3 - Comparaison des niveaux d'isolation

## 3a. READ COMMITTED : lecture non répétable

| Étape | Session A                                                     | Session B                                  |
|-------|---------------------------------------------------------------|--------------------------------------------|
| 0     | préparation + `SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;` | préparation                     |
| 1     | `START TRANSACTION;`                                          |                                            |
| 2     | `SELECT places_libres FROM v_places_disponibles WHERE id_depart=@d;` -> ex. 7 |                            |
| 3     |                                                               | `CALL sp_reserver(@d,@s,60,1,@id,@msg);` (validée) |
| 4     | même SELECT -> **6** : la valeur a changé dans la même transaction |                                       |
| 5     | `COMMIT;`                                                     |                                            |

## 3b. REPEATABLE READ (défaut MySQL) : lecture stable

Même scénario avec `SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;`
(et le siège `@s2` à l'étape 3) : à l'étape 4, A lit **toujours la même valeur**
(instantané pris à la première lecture). Après `COMMIT`, une nouvelle lecture
montre la vraie valeur.

=> REPEATABLE READ seul ne suffit pas à empêcher la double vente : la lecture
est stable mais ne pose pas de verrou. C'est `FOR UPDATE` qui protège.

## 3c. SERIALIZABLE : sûr, mais provoque des interblocages

| Étape | Session A                                                     | Session B                                  |
|-------|---------------------------------------------------------------|--------------------------------------------|
| 0     | préparation + `SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE;` | idem                               |
| 1     | `START TRANSACTION;`                                          | `START TRANSACTION;`                       |
| 2     | `SELECT COUNT(*) FROM reservation WHERE id_depart=@d AND siege_actif=@s;` -> 0 (verrou partagé) | même requête -> 0 (verrou partagé) |
| 3     | `INSERT ... (@d,@s,70,...)` -> **attend** B                    |                                            |
| 4     |                                                               | `INSERT ... (@d,@s,71,...)` -> `ERROR 1213 Deadlock found` (B est annulée) |
| 5     | l'INSERT de A passe ; `COMMIT;`                                |                                            |

Bilan comparatif : voir le rapport, section « Concurrence ».
