import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import loganalyzer as la

def line(ip, path, status):
    return f'{ip} - - [30/Nov/2026:10:00:00 +0200] "GET {path} HTTP/1.1" {status} 512 "-" "curl"'

class AccessTests(unittest.TestCase):
    def test_counts_and_top_ip(self):
        r = la.analyze_access([line("1.1.1.1", "/", 200), line("1.1.1.1", "/a?x=1", 200), line("2.2.2.2", "/", 500)])
        self.assertEqual(r["total"], 3)
        self.assertEqual(r["top_ips"][0], ("1.1.1.1", 2))
        self.assertEqual(r["server_errors"], 1)
        self.assertIn(("/a", 1), r["top_paths"])  # query string відрізається

    def test_suspicious_ip(self):
        lines = [line("9.9.9.9", "/.env", 404)] * 3 + [line("1.1.1.1", "/", 200)]
        r = la.analyze_access(lines, threshold=3)
        self.assertEqual(r["suspicious"], {"9.9.9.9": 3})

    def test_garbage_is_skipped(self):
        r = la.analyze_access(["not a log line", line("1.1.1.1", "/", 200)])
        self.assertEqual((r["total"], r["skipped"]), (1, 1))

class SshTests(unittest.TestCase):
    def test_failed_logins(self):
        l = "Nov 30 10:01:02 srv sshd[1]: Failed password for invalid user admin from 198.51.100.7 port 22 ssh2"
        l2 = "Nov 30 10:01:03 srv sshd[1]: Failed password for root from 198.51.100.7 port 22 ssh2"
        ok = "Nov 30 10:01:04 srv sshd[1]: Accepted password for arsen from 10.0.0.5 port 22 ssh2"
        r = la.analyze_ssh([l, l2, ok], threshold=2)
        self.assertEqual(r["failed_total"], 2)
        self.assertEqual(r["attackers"], {"198.51.100.7": 2})

if __name__ == "__main__":
    unittest.main()
