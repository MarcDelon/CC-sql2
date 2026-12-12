#!/bin/bash
# =====================================================================
# Sauvegarde complète de la base billetterie (mysqldump)
#   docker exec billetterie_mysql bash /projet/sauvegarde/sauvegarde_complete.sh
# --single-transaction : copie cohérente SANS bloquer les ventes (InnoDB)
# --routines --triggers --events : procédures, déclencheurs et événement inclus
# --source-data=2 : note la position du journal binaire (pour la restauration
#                   à un instant donné, voir restauration_instant_donne.sh)
# =====================================================================
DOSSIER=/projet/sauvegarde/dumps
FICHIER=$DOSSIER/billetterie_$(date +%Y%m%d_%H%M%S).sql
mkdir -p $DOSSIER
debut=$(date +%s%N)
mysqldump -uroot -proot2026 --single-transaction --routines --triggers --events \
          --source-data=2 --set-gtid-purged=OFF --default-character-set=utf8mb4 \
          --databases billetterie > $FICHIER 2>/dev/null
fin=$(date +%s%N)
echo "Fichier    : $FICHIER"
echo "Taille     : $(du -h $FICHIER | cut -f1)"
echo "Duree      : $(( (fin-debut)/1000000 )) ms"
cp $FICHIER $DOSSIER/derniere_sauvegarde.sql
