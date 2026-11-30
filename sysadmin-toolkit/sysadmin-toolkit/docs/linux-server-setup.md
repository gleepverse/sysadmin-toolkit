# Базове налаштування Linux-сервера (Ubuntu/Debian)

Чекліст, який я проходжу на новому сервері.

## 1. Оновлення
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y unattended-upgrades   # автоматичні оновлення безпеки
```

## 2. Окремий користувач замість root
```bash
sudo adduser deploy
sudo usermod -aG sudo deploy
```

## 3. SSH за ключами
На своєму комп'ютері: `ssh-keygen -t ed25519`, потім `ssh-copy-id deploy@<сервер>`.
У `/etc/ssh/sshd_config`:
```
PermitRootLogin no
PasswordAuthentication no
```
Перевірити конфіг і перезапустити: `sudo sshd -t && sudo systemctl restart ssh`.
**Не закривайте поточну сесію**, доки не переконаєтесь, що новий вхід працює.

## 4. Файрвол
```bash
sudo ufw default deny incoming
sudo ufw allow OpenSSH
sudo ufw allow 80,443/tcp
sudo ufw enable
```

## 5. Захист від підбору паролів
```bash
sudo apt install -y fail2ban
sudo systemctl enable --now fail2ban
```

## 6. Моніторинг і логи
- `journalctl -u <сервіс> -f` — логи сервісу наживо
- `ss -tulpn` — які порти слухає система
- `df -h`, `free -h`, `top` — диск, пам'ять, процеси
- `scripts/healthcheck.sh` із цього репозиторію — все разом

## 7. Резервні копії
Див. `scripts/backup.sh` і приклад cron у ньому. Копію, яку жодного разу не відновлювали, копією вважати не можна — тестуйте відновлення.
