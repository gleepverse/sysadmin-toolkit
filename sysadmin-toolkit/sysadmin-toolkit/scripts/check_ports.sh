#!/usr/bin/env bash
# check_ports.sh — перевірка, чи відкриті TCP-порти на хості (без nmap, лише bash).
# Використання: ./check_ports.sh <хост> <порт> [порт ...]
# Приклад:      ./check_ports.sh 127.0.0.1 22 80 443 27017

set -u
HOST="${1:?Вкажіть хост}"; shift
[ "$#" -gt 0 ] || { echo "Вкажіть хоча б один порт" >&2; exit 2; }

rc=0
for port in "$@"; do
  if timeout 2 bash -c "exec 3<>/dev/tcp/$HOST/$port" 2>/dev/null; then
    echo "OPEN    $HOST:$port"
  else
    echo "CLOSED  $HOST:$port"; rc=1
  fi
done
exit "$rc"
