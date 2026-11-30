#!/usr/bin/env bash
# backup.sh — архів каталогу з ротацією старих копій.
# Використання: ./backup.sh <що_копіювати> <куди_класти> [скільки_копій_зберігати]
# Приклад:      ./backup.sh /etc /var/backups/etc 7
# Cron (щодня о 02:30):  30 2 * * * /opt/sysadmin-toolkit/scripts/backup.sh /etc /var/backups/etc 7

set -euo pipefail

SRC="${1:?Вкажіть каталог для копіювання}"
DEST="${2:?Вкажіть каталог призначення}"
KEEP="${3:-7}"

[ -d "$SRC" ] || { echo "Помилка: $SRC не існує" >&2; exit 1; }
mkdir -p "$DEST"

name="$(basename "$SRC")-$(date +%Y%m%d-%H%M%S).tar.gz"
tar -czf "$DEST/$name" -C "$(dirname "$SRC")" "$(basename "$SRC")"

# Перевіряємо, що архів читається
tar -tzf "$DEST/$name" >/dev/null
echo "Створено: $DEST/$name ($(du -h "$DEST/$name" | cut -f1))"

# Ротація: лишаємо $KEEP найновіших
ls -1t "$DEST"/"$(basename "$SRC")"-*.tar.gz 2>/dev/null | tail -n +"$((KEEP + 1))" | while read -r old; do
  echo "Видаляю стару копію: $old"
  rm -f -- "$old"
done
