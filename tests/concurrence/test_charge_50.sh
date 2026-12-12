#!/bin/bash
# =====================================================================
# Test de charge : 50 connexions simultanées
# A lancer depuis la machine :
#   docker exec billetterie_mysql bash /projet/tests/concurrence/test_charge_50.sh
# =====================================================================
MDP=root2026
PROC=${1:-sp_reserver}   # nom de la procédure testée (par défaut la version corrigée)
SQL="mysql -uroot -p$MDP --default-character-set=utf8mb4 billetterie -N -s"
LOG=/tmp/charge_50
rm -rf $LOG && mkdir -p $LOG

# Départ à venir avec au moins 50 sièges libres
D=$($SQL -e "SELECT MIN(id_depart) FROM v_places_disponibles WHERE date_heure_depart > NOW() + INTERVAL 2 DAY AND places_libres >= 50" 2>/dev/null)
S=$($SQL -e "SELECT MIN(id_siege) FROM v_sieges_libres WHERE id_depart=$D" 2>/dev/null)
echo "Procedure testee : $PROC"
echo "Depart choisi : $D   Siege dispute : $S"

echo ""
echo "=== TEST A : 50 guichets veulent LE MEME siege au meme instant ==="
debut=$(date +%s%N)
for i in $(seq 1 50); do
  $SQL -e "CALL $PROC($D, $S, $((100+i)), 1, @id, @m); SELECT @m;" > $LOG/a_$i.txt 2>/dev/null &
done
wait
fin=$(date +%s%N)
echo "Reussites            : $(grep -l '^OK' $LOG/a_*.txt | wc -l)"
echo "Refus 'deja reserve' : $(grep -l 'déjà réservé' $LOG/a_*.txt | wc -l)"
echo "Refus par UNIQUE     : $(grep -l 'Duplicate entry' $LOG/a_*.txt | wc -l)"
echo "Duree totale         : $(( (fin-debut)/1000000 )) ms"
echo "Reservations actives sur ce siege :" \
     $($SQL -e "SELECT COUNT(*) FROM reservation WHERE id_depart=$D AND id_siege=$S AND statut IN ('EN_ATTENTE','CONFIRMEE')" 2>/dev/null)

echo ""
echo "=== TEST B : 50 clients reservent 50 sieges DIFFERENTS du meme depart ==="
D2=$($SQL -e "SELECT MIN(id_depart) FROM v_places_disponibles WHERE date_heure_depart > NOW() + INTERVAL 2 DAY AND places_libres >= 50" 2>/dev/null)
$SQL -e "SELECT id_siege FROM v_sieges_libres WHERE id_depart=$D2 ORDER BY id_siege LIMIT 50" 2>/dev/null > $LOG/sieges.txt
echo "Depart choisi : $D2"
debut=$(date +%s%N)
i=0
while read SIEGE; do
  i=$((i+1))
  $SQL -e "CALL $PROC($D2, $SIEGE, $((200+i)), 1, @id, @m); SELECT @m;" > $LOG/b_$i.txt 2>/dev/null &
done < $LOG/sieges.txt
wait
fin=$(date +%s%N)
echo "Reussites : $(grep -l '^OK' $LOG/b_*.txt | wc -l) / $(wc -l < $LOG/sieges.txt)"
echo "Duree totale : $(( (fin-debut)/1000000 )) ms"
