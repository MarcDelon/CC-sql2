#!/bin/bash
# =====================================================================
# Test de restauration : la dernière sauvegarde est rechargée dans une base
# séparée (billetterie_restauree) puis comparée table par table à l'originale.
#   docker exec billetterie_mysql bash /projet/sauvegarde/restauration_test.sh
# =====================================================================
M="mysql -uroot -proot2026 --default-character-set=utf8mb4"
SRC=/projet/sauvegarde/dumps/derniere_sauvegarde.sql
$M -e "DROP DATABASE IF EXISTS billetterie_restauree; CREATE DATABASE billetterie_restauree;" 2>/dev/null
debut=$(date +%s%N)
# on remplace le nom de la base dans le fichier pour ne pas écraser l'originale
sed -e 's/`billetterie`/`billetterie_restauree`/g' \
    -e 's/^USE `billetterie`/USE `billetterie_restauree`/' $SRC | $M 2>/dev/null
fin=$(date +%s%N)
echo "Restauration terminee en $(( (fin-debut)/1000000 )) ms"
echo ""
echo "Comparaison des volumes (originale / restauree) :"
for T in ville ligne agence client bus siege depart reservation paiement annulation remboursement liste_attente journal_audit; do
  A=$($M -N -s -e "SELECT COUNT(*) FROM billetterie.$T" 2>/dev/null)
  B=$($M -N -s -e "SELECT COUNT(*) FROM billetterie_restauree.$T" 2>/dev/null)
  if [ "$A" = "$B" ]; then ETAT=OK; else ETAT="ECART (modifs apres la sauvegarde ?)"; fi
  printf "  %-15s %8s %8s  %s\n" $T $A $B "$ETAT"
done
echo ""
echo "Objets programmes restaures :"
$M -N -s -e "SELECT CONCAT('  procedures : ', COUNT(*)) FROM information_schema.routines WHERE routine_schema='billetterie_restauree';
             SELECT CONCAT('  triggers   : ', COUNT(*)) FROM information_schema.triggers WHERE trigger_schema='billetterie_restauree';
             SELECT CONCAT('  vues       : ', COUNT(*)) FROM information_schema.views WHERE table_schema='billetterie_restauree';" 2>/dev/null
