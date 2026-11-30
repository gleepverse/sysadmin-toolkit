#!/usr/bin/env python3
"""log-analyzer — розбір логів Nginx та SSH (auth.log) без зовнішніх залежностей.

Приклади:
    python3 loganalyzer.py access samples/access.log --threshold 10
    python3 loganalyzer.py ssh samples/auth.log --threshold 5
"""
import argparse
import re
import sys
from collections import Counter

# Формат "combined" у Nginx/Apache
ACCESS_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+)[^"]*" (?P<status>\d{3}) (?P<size>\S+)'
)
# Невдалий вхід по SSH
SSH_FAIL_RE = re.compile(
    r'Failed password for (?:invalid user )?(?P<user>\S+) '
    r'from (?P<ip>\d{1,3}(?:\.\d{1,3}){3})'
)
SUSPICIOUS_STATUSES = ("401", "403", "404")


def analyze_access(lines, threshold=20):
    """Статистика по access-логу. Підозрілі IP — ті, що мають >= threshold відповідей 401/403/404."""
    ips, paths, statuses, bad_by_ip = Counter(), Counter(), Counter(), Counter()
    total = skipped = 0
    for line in lines:
        m = ACCESS_RE.match(line)
        if not m:
            skipped += 1
            continue
        total += 1
        ip, status = m["ip"], m["status"]
        ips[ip] += 1
        statuses[status] += 1
        paths[m["path"].split("?")[0]] += 1
        if status in SUSPICIOUS_STATUSES:
            bad_by_ip[ip] += 1
    suspicious = {ip: c for ip, c in bad_by_ip.items() if c >= threshold}
    return {
        "total": total,
        "skipped": skipped,
        "statuses": statuses,
        "top_ips": ips.most_common(5),
        "top_paths": paths.most_common(5),
        "server_errors": sum(c for s, c in statuses.items() if s.startswith("5")),
        "suspicious": dict(sorted(suspicious.items(), key=lambda kv: -kv[1])),
    }


def analyze_ssh(lines, threshold=5):
    """Невдалі входи по SSH: за IP та за іменем користувача."""
    by_ip, by_user = Counter(), Counter()
    for line in lines:
        m = SSH_FAIL_RE.search(line)
        if m:
            by_ip[m["ip"]] += 1
            by_user[m["user"]] += 1
    attackers = {ip: c for ip, c in by_ip.items() if c >= threshold}
    return {
        "failed_total": sum(by_ip.values()),
        "top_ips": by_ip.most_common(5),
        "top_users": by_user.most_common(5),
        "attackers": dict(sorted(attackers.items(), key=lambda kv: -kv[1])),
    }


def print_access(r, threshold):
    print(f"Запитів: {r['total']} (пропущено нерозпізнаних рядків: {r['skipped']})")
    print("Коди відповідей:", ", ".join(f"{k}={v}" for k, v in sorted(r["statuses"].items())))
    print(f"Помилок 5xx: {r['server_errors']}")
    print("Топ IP:   ", r["top_ips"])
    print("Топ шляхів:", r["top_paths"])
    if r["suspicious"]:
        print(f"\n! Підозрілі IP (>= {threshold} відповідей 401/403/404):")
        for ip, c in r["suspicious"].items():
            print(f"   {ip}: {c}")
    else:
        print("\nПідозрілих IP не знайдено.")


def print_ssh(r, threshold):
    print(f"Невдалих входів: {r['failed_total']}")
    print("Топ IP:          ", r["top_ips"])
    print("Топ імен (спроби):", r["top_users"])
    if r["attackers"]:
        print(f"\n! IP з >= {threshold} невдалими спробами (кандидати на блокування):")
        for ip, c in r["attackers"].items():
            print(f"   {ip}: {c}   ->  sudo ufw deny from {ip}")
    else:
        print("\nПідозрілих IP не знайдено.")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Аналіз логів Nginx та SSH")
    sub = ap.add_subparsers(dest="mode", required=True)
    for name, default in (("access", 20), ("ssh", 5)):
        sp = sub.add_parser(name)
        sp.add_argument("file")
        sp.add_argument("--threshold", type=int, default=default)
    args = ap.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except OSError as e:
        print(f"Не вдалося відкрити файл: {e}", file=sys.stderr)
        return 2

    if args.mode == "access":
        print_access(analyze_access(lines, args.threshold), args.threshold)
    else:
        print_ssh(analyze_ssh(lines, args.threshold), args.threshold)
    return 0


if __name__ == "__main__":
    sys.exit(main())
