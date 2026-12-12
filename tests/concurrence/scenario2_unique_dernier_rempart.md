# Scénario 2 - Code « naïf » sans verrou : la contrainte UNIQUE protège quand même

But : deux programmes mal écrits font « je vérifie que le siège est libre, puis
j'insère » **sans** `FOR UPDATE`. Les deux voient le siège libre.
La contrainte `UNIQUE (id_depart, siege_actif)` bloque la seconde vente.

| Étape | Session A                                           | Session B                                         |
|-------|-----------------------------------------------------|---------------------------------------------------|
| 0     | `source /projet/tests/concurrence/00_preparation.sql` | `source /projet/tests/concurrence/00_preparation.sql` |
| 1     | `START TRANSACTION;`                                | `START TRANSACTION;`                              |
| 2     | `SELECT COUNT(*) FROM reservation WHERE id_depart=@d AND id_siege=@s AND statut IN ('EN_ATTENTE','CONFIRMEE');` -> 0 | même requête -> 0 (les deux pensent que c'est libre) |
| 3     | `INSERT INTO reservation (id_depart,id_siege,id_client,id_agence,prix) VALUES (@d,@s,50,2,@prix);` -> OK |  |
| 4     |                                                     | même INSERT avec client 51 -> **bloquée** (verrou de l'index unique) |
| 5     | `COMMIT;`                                           | -> `ERROR 1062 (23000): Duplicate entry ... for key 'reservation.uq_siege_par_depart'` |
| 6     |                                                     | `ROLLBACK;`                                       |

Conclusion : même si le code applicatif est faux, **le schéma lui-même**
garantit l'unicité du siège par départ.
