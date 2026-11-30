#!/usr/bin/env python3
"""tcp-throughput-test — вимірювання швидкості передачі великих масивів даних по TCP
з перевіркою цілісності (SHA-256).

На одному вузлі:     python3 throughput.py server --port 5001
На іншому вузлі:     python3 throughput.py client --host 192.168.1.10 --port 5001 --size-mb 200 --chunks 4096,65536,1048576

Протокол: клієнт шле 8 байт (розмір даних), далі самі дані; сервер рахує SHA-256 і
повертає 32 байти хешу. Клієнт порівнює зі своїм — так видно, що дані не пошкоджені.
"""
import argparse
import hashlib
import os
import socket
import struct
import sys
import time

READ_BUF = 1 << 20  # 1 МіБ


def recv_exact(conn, n):
    buf = bytearray()
    while len(buf) < n:
        part = conn.recv(n - len(buf))
        if not part:
            raise ConnectionError("з'єднання закрито раніше, ніж отримано всі дані")
        buf += part
    return bytes(buf)


def handle_connection(conn):
    """Приймає одну передачу, відповідає SHA-256. Повертає кількість отриманих байтів."""
    total = struct.unpack("!Q", recv_exact(conn, 8))[0]
    h, remaining = hashlib.sha256(), total
    while remaining > 0:
        data = conn.recv(min(READ_BUF, remaining))
        if not data:
            raise ConnectionError("клієнт обірвав передачу")
        h.update(data)
        remaining -= len(data)
    conn.sendall(h.digest())
    return total


def serve(host, port, once=False):
    with socket.create_server((host, port)) as srv:
        print(f"Слухаю {host}:{port} ...")
        while True:
            conn, addr = srv.accept()
            with conn:
                t0 = time.perf_counter()
                try:
                    n = handle_connection(conn)
                except ConnectionError as e:
                    print(f"{addr[0]}: помилка — {e}")
                else:
                    dt = time.perf_counter() - t0
                    print(f"{addr[0]}: отримано {n / 1e6:.1f} МБ за {dt:.2f} с")
            if once:
                return


def send(host, port, total_bytes, chunk_size):
    """Передає total_bytes блоками chunk_size. Повертає (секунди, цілісність_ок)."""
    block = os.urandom(chunk_size)
    with socket.create_connection((host, port)) as s:
        t0 = time.perf_counter()
        s.sendall(struct.pack("!Q", total_bytes))
        sent = 0
        while sent < total_bytes:
            n = min(chunk_size, total_bytes - sent)
            s.sendall(block[:n] if n < chunk_size else block)
            sent += n
        remote_digest = recv_exact(s, 32)
        elapsed = time.perf_counter() - t0
    # Хеш локально рахуємо вже після вимірювання, щоб не псувати результат
    h, left = hashlib.sha256(), total_bytes
    while left > 0:
        n = min(chunk_size, left)
        h.update(block[:n]); left -= n
    return elapsed, remote_digest == h.digest()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Тест пропускної здатності TCP з перевіркою цілісності")
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("server")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--port", type=int, default=5001)
    s.add_argument("--once", action="store_true")
    c = sub.add_parser("client")
    c.add_argument("--host", required=True)
    c.add_argument("--port", type=int, default=5001)
    c.add_argument("--size-mb", type=int, default=100)
    c.add_argument("--chunks", default="4096,65536,1048576", help="розміри блоків у байтах через кому")
    args = ap.parse_args(argv)

    if args.mode == "server":
        try:
            serve(args.host, args.port, args.once)
        except KeyboardInterrupt:
            print("\nЗупинено.")
        return 0

    total = args.size_mb * 1_000_000
    print(f"Передаю {args.size_mb} МБ на {args.host}:{args.port}\n")
    print(f"{'Блок, байт':>12} {'Час, с':>8} {'МБ/с':>9} {'Мбіт/с':>9}  Цілісність")
    bad = False
    for chunk in (int(x) for x in args.chunks.split(",")):
        sec, ok = send(args.host, args.port, total, chunk)
        mbps = total / 1e6 / sec
        print(f"{chunk:>12} {sec:>8.2f} {mbps:>9.1f} {mbps * 8:>9.0f}  {'OK' if ok else 'ПОМИЛКА'}")
        bad |= not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
