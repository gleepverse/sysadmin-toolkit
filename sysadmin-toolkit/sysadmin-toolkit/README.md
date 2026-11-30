# sysadmin-toolkit

Невеликий набір скриптів і конфігів, якими я користуюсь у роботі з Linux-серверами.
Усе просте, без залежностей, окрім bash і стандартних утиліт.

## Вміст

| Файл | Що робить |
|---|---|
| `scripts/healthcheck.sh` | Звіт про стан сервера: CPU, пам'ять, диски, збійні сервіси, топ процесів. Повертає код 1 при проблемах — можна підключати до cron чи моніторингу |
| `scripts/backup.sh` | Архівує каталог, перевіряє архів і видаляє старі копії (ротація) |
| `scripts/check_ports.sh` | Перевіряє, чи відкриті TCP-порти, без nmap |
| `docker/docker-compose.yml` | Nginx + MongoDB з healthcheck, томами та портом БД лише на localhost |
| `docs/linux-server-setup.md` | Чекліст базового налаштування й захисту нового сервера |

## Швидкий старт

```bash
git clone <посилання на цей репозиторій>
cd sysadmin-toolkit
chmod +x scripts/*.sh

./scripts/healthcheck.sh            # пороги за замовчуванням: диск 85%, RAM 90%
./scripts/healthcheck.sh 70 80      # свої пороги
./scripts/backup.sh /etc /tmp/backups 5
./scripts/check_ports.sh 127.0.0.1 22 80 443

cd docker && cp .env.example .env   # змініть пароль!
docker compose up -d && docker compose ps
```

## Примітки
- `.env` із паролями не потрапляє в git (див. `.gitignore`).
