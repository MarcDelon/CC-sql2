# Scénario 1 - Deux guichets vendent le même siège en même temps

But : montrer que la procédure `sp_reserver` (verrou `SELECT ... FOR UPDATE`)
empêche la double vente. La session B **attend** puis reçoit un refus propre.

| Étape | Session A (guichet Douala)                          | Session B (site web)                              |
|-------|-----------------------------------------------------|---------------------------------------------------|
| 0     | `source /projet/tests/concurrence/00_preparation.sql` | `source /projet/tests/concurrence/00_preparation.sql` |
| 1     | `START TRANSACTION;`                                |                                                   |
| 2     | `SELECT * FROM siege WHERE id_siege=@s FOR UPDATE;` (verrou posé) |                                     |
| 3     |                                                     | `CALL sp_reserver(@d,@s,41,1,@id,@msg);` -> **bloquée, elle attend** |
| 4     | `INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,40,2,@prix);` |      |
| 5     | `COMMIT;` (le verrou est libéré)                    | la procédure reprend                              |
| 6     |                                                     | `SELECT @id, @msg;` -> `NULL`, `Siège déjà réservé pour ce départ` |
| 7     | `SELECT * FROM reservation WHERE id_depart=@d AND id_siege=@s;` -> **une seule** réservation active |   |

Conclusion : le verrou exclusif sérialise uniquement les ventes **du même siège** ;
les autres sièges restent vendables en parallèle (voir test de charge).
