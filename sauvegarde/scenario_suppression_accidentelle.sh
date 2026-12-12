#!/bin/bash
# =====================================================================
# Scénario de panne : suppression accidentelle de tous les paiements
#   docker exec billetterie_mysql bash /projet/sauvegarde/scenario_suppression_accidentelle.sh
# Etapes : sauvegarde complète -> 3 ventes -> ACCIDENT -> restauration
# Mesures : RTO (durée de remise en service) et RPO (données perdues)
# ATTENTION : ce script modifie la base billetterie puis la restaure.
# =====================================================================
M="mysql -uroot -proot2026 --default-character-set=utf8mb4"
Q="$M -N -s billetterie"

echo "1) Sauvegarde complete"
bash /projet/sauvegarde/sauvegarde_complete.sh | sed 's/^/   /'
T_SAUV=$(date +%s)
SAUV=$($Q -e "SELECT COUNT(*) FROM paiement" 2>/dev/null)
echo "   paiements dans la sauvegarde : $SAUV"

echo "2) Activite apres la sauvegarde : 3 ventes payees"
for C in 301 302 303; do
  $Q -e "source /projet/tests/concurrence/00_preparation.sql;
         CALL sp_reserver(@d,@s,$C,1,@r,@m); CALL sp_payer(@r,'MTN_MOMO',@m);" > /dev/null 2>&1
done
AVANT=$($Q -e "SELECT COUNT(*) FROM paiement" 2>/dev/null)
echo "   paiements avant l'accident : $AVANT"

echo "3) ACCIDENT : DELETE FROM paiement (oubli du WHERE)"
$Q -e "DELETE FROM paiement;" 2>/dev/null
T_ACC=$(date +%s)
echo "   paiements apres l'accident : $($Q -e "SELECT COUNT(*) FROM paiement" 2>/dev/null)"

echo "4) Restauration de la derniere sauvegarde complete"
debut=$(date +%s%N)
$M < /projet/sauvegarde/dumps/derniere_sauvegarde.sql 2>/dev/null
fin=$(date +%s%N)
APRES=$($Q -e "SELECT COUNT(*) FROM paiement" 2>/dev/null)
echo "   paiements restaures         : $APRES"
echo "   RTO mesure (duree restauration) : $(( (fin-debut)/1000000 )) ms"
echo "   RPO constate : $((AVANT-APRES)) vente(s) perdue(s), saisies dans les $((T_ACC-T_SAUV)) s entre la sauvegarde et l'accident"
echo "   -> avec une sauvegarde par jour, on peut perdre jusqu'a 24 h de ventes ;"
echo "      le rejeu des journaux binaires (mysqlbinlog) ramenerait le RPO a ~0."
