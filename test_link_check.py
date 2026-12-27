"""Tests for link-check. Run with: python3 -m unittest"""

import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import link_check


class Handler(BaseHTTPRequestHandler):
    """A tiny site: /ok is fine, /go redirects to it, /missing is a 404."""

    def do_GET(self):
        if self.path == "/ok":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"fine")
        elif self.path == "/go":
            self.send_response(302)
            self.send_header("Location", "/ok")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.base = "http://127.0.0.1:{0}".format(cls.server.server_port)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()


class CheckUrlTest(ServerTest):
    def test_a_page_that_exists_is_ok(self):
        result = link_check.check_url(self.base + "/ok", timeout=5)
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], 200)
        self.assertIsNone(result["error"])

    def test_a_404_is_not_ok_and_keeps_its_code(self):
        result = link_check.check_url(self.base + "/missing", timeout=5)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], 404)

    def test_a_redirect_reports_where_it_landed(self):
        result = link_check.check_url(self.base + "/go", timeout=5)
        self.assertTrue(result["ok"])
        self.assertTrue(result["final_url"].endswith("/ok"))

    def test_an_unreachable_host_is_a_failure_not_a_crash(self):
        result = link_check.check_url("http://127.0.0.1:1/nothing", timeout=2)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["status"])
        self.assertIsNotNone(result["error"])


class CheckAllTest(ServerTest):
    def test_one_bad_url_does_not_stop_the_rest(self):
        results = link_check.check_all(
            [self.base + "/missing", self.base + "/ok"], timeout=5
        )
        self.assertEqual(len(results), 2)
        self.assertFalse(results[0]["ok"])
        self.assertTrue(results[1]["ok"])


class ReadUrlsTest(unittest.TestCase):
    def test_skips_blanks_and_comments(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            handle.write("# my links\n\nhttps://example.com/a\nhttps://example.com/b\n")
            path = handle.name
        try:
            self.assertEqual(
                link_check.read_urls(path),
                ["https://example.com/a", "https://example.com/b"],
            )
        finally:
            os.unlink(path)


class CommandLineTest(ServerTest):
    def test_json_output_lists_every_url(self):
        with tempfile.TemporaryFile("w+") as out:
            stdout, sys.stdout = sys.stdout, out
            try:
                code = link_check.main(
                    [self.base + "/ok", self.base + "/missing", "--json"]
                )
            finally:
                sys.stdout = stdout
            out.seek(0)
            data = json.loads(out.read())
        self.assertEqual(code, 1)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["status"], 200)
        self.assertEqual(data[1]["status"], 404)

    def test_exit_code_is_zero_when_everything_passes(self):
        with tempfile.TemporaryFile("w+") as out:
            stdout, sys.stdout = sys.stdout, out
            try:
                code = link_check.main([self.base + "/ok"])
            finally:
                sys.stdout = stdout
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
