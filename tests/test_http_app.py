import unittest

from src.http_app import handle_request


class TestHttpApp(unittest.TestCase):
    def test_health(self):
        status, body = handle_request("/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_add(self):
        status, body = handle_request("/add?a=2&b=3")
        self.assertEqual(status, 200)
        self.assertEqual(body["result"], 5)

    def test_invalid_number(self):
        status, _ = handle_request("/add?a=abc&b=3")
        self.assertEqual(status, 400)

    def test_missing_parameter(self):
        status, _ = handle_request("/add?a=2")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
