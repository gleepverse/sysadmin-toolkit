#!/usr/bin/env python3
"""service-monitor — перевірка доступності HTTP-сервісів і TCP-портів.

Сповіщає лише про ЗМІНУ стану (впав / піднявся), щоб не засипати повідомленнями.
Якщо задані змінні TELEGRAM_BOT_TOKEN і TELEGRAM_CHAT_ID — шле сповіщення в Telegram,
інакше просто друкує в консоль.

    python3 monitor.py config.example.json --once       # одна перевірка, код 1 якщо щось лежить
    python3 monitor.py config.example.json --interval 30  # постійний моніторинг
"""
import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def check_http(url, expected_status=200, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            status = resp.status
    except urllib.error.HTTPError as e:   # 4xx/5xx — сервер відповів, просто з помилкою
        status = e.code
    return status == expected_status, f"HTTP {status} (очікували {expected_status})"


def check_tcp(host, port, timeout=5):
    with socket.create_connection((host, port), timeout=timeout):
        return True, f"порт {port} відкритий"


def run_check(check):
    start = time.monotonic()
    try:
        if check["type"] == "http":
            ok, detail = check_http(check["url"], check.get("expected_status", 200), check.get("timeout", 5))
        elif check["type"] == "tcp":
            ok, detail = check_tcp(check["host"], check["port"], check.get("timeout", 5))
        else:
            ok, detail = False, f"невідомий тип перевірки: {check['type']}"
    except Exception as e:  # таймаут, відмова з'єднання, DNS тощо
        ok, detail = False, f"{type(e).__name__}: {e}"
    return {"name": check["name"], "ok": ok, "detail": detail,
            "ms": round((time.monotonic() - start) * 1000)}


def notify(text):
    print(f"[ALERT] {text}")
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if token and chat:
        data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
        try:
            urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=10)
        except Exception as e:
            print(f"[WARN] не вдалося надіслати в Telegram: {e}", file=sys.stderr)


def cycle(checks, state, notify_fn=notify):
    """Один прохід по всіх перевірках. state — словник {назва: був_ok}. Повертає список результатів."""
    results = [run_check(c) for c in checks]
    for r in results:
        prev = state.get(r["name"])
        if prev != r["ok"] and not (prev is None and r["ok"]):
            icon, word = ("✅", "ПІДНЯВСЯ") if r["ok"] else ("🔴", "НЕ ПРАЦЮЄ")
            notify_fn(f"{icon} {r['name']} {word}: {r['detail']}")
        state[r["name"]] = r["ok"]
    return results


def print_results(results):
    for r in results:
        print(f"{'OK  ' if r['ok'] else 'DOWN'}  {r['name']:<25} {r['ms']:>5} мс  {r['detail']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Моніторинг HTTP/TCP сервісів")
    ap.add_argument("config")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=int, default=30)
    args = ap.parse_args(argv)
    with open(args.config, encoding="utf-8") as f:
        checks = json.load(f)["checks"]

    state = {}
    if args.once:
        results = cycle(checks, state)
        print_results(results)
        return 0 if all(r["ok"] for r in results) else 1
    try:
        while True:
            print(time.strftime("--- %F %T ---"))
            print_results(cycle(checks, state))
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nЗупинено.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
