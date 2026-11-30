import http.server, os, socket, sys, threading, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import monitor

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == "/" else 500)
        self.end_headers()
    def log_message(self, *a):
        pass

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class MonitorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_http_ok_and_error(self):
        self.assertTrue(monitor.check_http(f"http://127.0.0.1:{self.port}/")[0])
        self.assertFalse(monitor.check_http(f"http://127.0.0.1:{self.port}/bad")[0])

    def test_tcp_open_and_closed(self):
        self.assertTrue(monitor.check_tcp("127.0.0.1", self.port)[0])
        r = monitor.run_check({"name": "x", "type": "tcp", "host": "127.0.0.1", "port": free_port(), "timeout": 1})
        self.assertFalse(r["ok"])

    def test_alert_only_on_state_change(self):
        alerts, state = [], {}
        up = [{"name": "web", "type": "http", "url": f"http://127.0.0.1:{self.port}/"}]
        down = [{"name": "web", "type": "tcp", "host": "127.0.0.1", "port": free_port(), "timeout": 1}]
        monitor.cycle(up, state, alerts.append)     # перший запуск, усе ок -> тиша
        monitor.cycle(up, state, alerts.append)     # без змін -> тиша
        self.assertEqual(alerts, [])
        monitor.cycle(down, state, alerts.append)   # впав -> 1 сповіщення
        monitor.cycle(down, state, alerts.append)   # досі лежить -> нових немає
        monitor.cycle(up, state, alerts.append)     # піднявся -> 2-ге сповіщення
        self.assertEqual(len(alerts), 2)
        self.assertIn("НЕ ПРАЦЮЄ", alerts[0]); self.assertIn("ПІДНЯВСЯ", alerts[1])

if __name__ == "__main__":
    unittest.main()
