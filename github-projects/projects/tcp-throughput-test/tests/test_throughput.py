import os, socket, sys, threading, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import throughput

def start_server(times=1):
    srv = socket.create_server(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    def run():
        with srv:
            for _ in range(times):
                conn, _ = srv.accept()
                with conn:
                    try: throughput.handle_connection(conn)
                    except ConnectionError: pass
    t = threading.Thread(target=run, daemon=True); t.start()
    return port, t

class ThroughputTests(unittest.TestCase):
    def test_transfer_integrity(self):
        port, t = start_server()
        sec, ok = throughput.send("127.0.0.1", port, 5_000_000, 65536)
        t.join(5)
        self.assertTrue(ok); self.assertGreater(sec, 0)

    def test_size_not_multiple_of_chunk(self):
        port, t = start_server()
        _, ok = throughput.send("127.0.0.1", port, 1_000_003, 4096)
        t.join(5)
        self.assertTrue(ok)

    def test_cli_client(self):
        port, t = start_server(times=2)
        rc = throughput.main(["client", "--host", "127.0.0.1", "--port", str(port), "--size-mb", "2", "--chunks", "4096,65536"])
        t.join(5)
        self.assertEqual(rc, 0)

if __name__ == "__main__":
    unittest.main()
