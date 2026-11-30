# service-monitor

Легкий монітор доступності сервісів на Python (лише стандартна бібліотека).

- перевірки **HTTP** (код відповіді, таймаут) і **TCP** (відкритий порт);
- час відгуку в мілісекундах;
- сповіщення **лише при зміні стану** — «впав» і «піднявся», без спаму;
- опційно сповіщення в **Telegram**;
- у режимі `--once` повертає код 1, якщо щось не працює — зручно для cron та CI.

## Використання

```bash
cp config.example.json config.json     # впишіть свої сервіси
python3 monitor.py config.json --once
python3 monitor.py config.json --interval 30
```

Telegram (необов'язково):

```bash
export TELEGRAM_BOT_TOKEN="токен від @BotFather"
export TELEGRAM_CHAT_ID="ваш chat id"
```

## Тести

```bash
python3 -m unittest -v
```
Тести піднімають локальний HTTP-сервер і перевіряють успішні та невдалі сценарії, а також логіку сповіщень.

## Запуск як сервіс (systemd)
Приклад юніта: `ExecStart=/usr/bin/python3 /opt/service-monitor/monitor.py /opt/service-monitor/config.json`, `Restart=always`.
