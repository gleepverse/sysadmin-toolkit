#!/usr/bin/env bash
# healthcheck.sh — швидка перевірка стану Linux-сервера.
# Використання: ./healthcheck.sh [поріг_диска_%] [поріг_пам'яті_%]
# Код виходу: 0 — усе гаразд, 1 — є попередження (зручно для cron/моніторингу).

set -u
DISK_LIMIT="${1:-85}"
MEM_LIMIT="${2:-90}"
warn=0

echo "=== $(hostname) | $(date '+%F %T') | uptime: $(uptime -p) ==="

# Навантаження CPU відносно кількості ядер
cores=$(nproc)
load=$(cut -d' ' -f1 /proc/loadavg)
echo "[CPU] load(1m)=$load, ядер=$cores"
if awk -v l="$load" -v c="$cores" 'BEGIN{exit !(l > c)}'; then
  echo "  ! Навантаження вище за кількість ядер"; warn=1
fi

# Пам'ять
read -r total avail < <(awk '/MemTotal/{t=$2} /MemAvailable/{a=$2} END{print t, a}' /proc/meminfo)
used_pct=$(( (total - avail) * 100 / total ))
echo "[RAM] використано ${used_pct}%"
if [ "$used_pct" -ge "$MEM_LIMIT" ]; then
  echo "  ! Пам'яті залишилось мало (поріг ${MEM_LIMIT}%)"; warn=1
fi

# Диски
echo "[DISK]"
while read -r fs size used pct mount; do
  p=${pct%\%}
  flag=""
  if [ "$p" -ge "$DISK_LIMIT" ]; then flag="  ! ПЕРЕПОВНЕНО"; warn=1; fi
  printf "  %-20s %5s зайнято (%s з %s)%s\n" "$mount" "$pct" "$used" "$size" "$flag"
done < <(df -hP -x tmpfs -x devtmpfs -x overlay 2>/dev/null | awk 'NR>1{print $1,$2,$3,$5,$6}')

# Збійні systemd-сервіси (якщо systemd є)
if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
  failed=$(systemctl --failed --no-legend 2>/dev/null | awk '{print $2}')
  if [ -n "$failed" ]; then
    echo "[SERVICES] збійні юніти:"; echo "$failed" | sed 's/^/  ! /'; warn=1
  else
    echo "[SERVICES] збійних юнітів немає"
  fi
fi

# Топ-5 процесів за пам'яттю
echo "[TOP-5 за пам'яттю]"
ps -eo pid,comm,%mem,%cpu --sort=-%mem | head -n 6 | sed 's/^/  /'

exit "$warn"
