#!/bin/bash
# =====================================================================
# Installe la base complète, dans l'ordre, en mesurant chaque étape.
#   docker exec billetterie_mysql bash /projet/installer.sh
# =====================================================================
M="mysql -uroot -proot2026 --default-character-set=utf8mb4"
for F in 01_schema 02_donnees 03_vues 04_procedures_triggers 05_securite; do
  debut=$(date +%s%N)
  $M < /projet/sql/$F.sql > /tmp/$F.log 2>&1
  code=$?
  fin=$(date +%s%N)
  if [ $code -ne 0 ]; then
    echo "ECHEC dans $F.sql :"; grep -v Warning /tmp/$F.log; exit 1
  fi
  printf "%-28s OK  (%6d ms)\n" "$F.sql" $(( (fin-debut)/1000000 ))
done
echo ""
$M -t billetterie -e "SELECT table_name AS table_creee, table_rows AS lignes_estimees FROM information_schema.tables WHERE table_schema='billetterie' AND table_type='BASE TABLE' ORDER BY table_name;" 2>/dev/null
