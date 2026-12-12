# Mesures EXPLAIN ANALYZE avant / après optimisation

Médiane de 7 exécutions, MySQL 8.0, ~94 000 réservations.

| Requête | Temps avant (ms) | Temps après (ms) | Gain | Lignes lues avant | Lignes lues après |
|---|---:|---:|---:|---:|---:|
| E1 Réservations à expirer | 49.60 | 0.03 | x1810 | 94149 | 1 |
| E2 Encaissements du mois précédent | 55.00 | 12.10 | x5 | 85163 | 12262 |
| E3 Ventes par point de vente (7 jours) | 204.00 | 11.20 | x18 | 94149 | 11301 |
| E4 Remplissage des départs de demain | 3.01 | 0.77 | x4 | 3212 | 465 |
| E5 Historique d'un client (tri) | 0.62 | 0.54 | x1 | 166 | 20 |

## Plans (EXPLAIN classique)

### E1 Réservations à expirer
- Avant : table `reservation`, type `ALL`, index `NULL`, lignes estimées 94033, Extra : Using where
- Après : table `reservation`, type `range`, index `idx_resa_statut_date`, lignes estimées 1, Extra : Using where; Using index

### E2 Encaissements du mois précédent
- Avant : table `paiement`, type `ALL`, index `NULL`, lignes estimées 85068, Extra : Using where
- Après : table `paiement`, type `range`, index `idx_paiement_date_montant`, lignes estimées 23102, Extra : Using where; Using index

### E3 Ventes par point de vente (7 jours)
- Avant : table `reservation`, type `index`, index `fk_reservation_agence`, lignes estimées 94033, Extra : Using where
- Après : table `reservation`, type `range`, index `idx_resa_date_statut_agence`, lignes estimées 20716, Extra : Using where; Using index; Using temporary

### E4 Remplissage des départs de demain
- Avant : table `d`, type `index`, index `uq_depart_bus_date`, lignes estimées 2700, Extra : Using where; Using index; Using temporary
- Avant : table `r`, type `ref`, index `uq_siege_par_depart`, lignes estimées 35, Extra : Using where
- Après : table `d`, type `range`, index `idx_depart_date`, lignes estimées 12, Extra : Using where; Using index; Using temporary
- Après : table `r`, type `ref`, index `idx_resa_depart_statut`, lignes estimées 12, Extra : Using where; Using index

### E5 Historique d'un client (tri)
- Avant : table `reservation`, type `ref`, index `fk_reservation_client`, lignes estimées 166, Extra : Using filesort
- Après : table `reservation`, type `ref`, index `idx_resa_client_date`, lignes estimées 166, Extra : Backward index scan
