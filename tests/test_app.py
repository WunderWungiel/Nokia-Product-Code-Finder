import unittest
from pathlib import Path

from pcfinder.app import create_app

FIXTURES = Path(__file__).parent / "fixtures" / "devices"


class TestApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(FIXTURES)
        cls.client = cls.app.test_client()

    def test_home(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'name="q"', r.data)
        self.assertIn(b"https://t.me/symbian_world", r.data)

    def test_single_hit_redirects(self):
        for q in ["rm696", "Nokia N9"]:
            r = self.client.get("/", query_string={"q": q})
            self.assertEqual((r.status_code, r.location), (302, "/device/RM-696"), q)

    def test_multiple_hits_listed(self):
        r = self.client.get("/", query_string={"q": "X7"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"/device/RM-707", r.data)
        self.assertIn(b"/device/RM-659", r.data)

    def test_code_lookup_links_anchor(self):
        r = self.client.get("/", query_string={"q": "059K394"})
        self.assertIn(b"/device/RM-807#059K394", r.data)
        self.assertIn(b"/device/RM-707#059K394", r.data)

    def test_code_lookup_lists_each_device_once(self):
        r = self.client.get("/", query_string={"q": "059K394"})
        self.assertEqual(r.data.count(b"/device/RM-707#059K394"), 1)
        self.assertIn(b"shared code; shared code, second listing", r.data)

    def test_repeated_code_has_one_anchor(self):
        r = self.client.get("/device/RM-707")
        self.assertEqual(r.data.count(b'id="059K394"'), 1)
        self.assertEqual(r.data.count(b'>059K394<'), 3)                          # every line still shown
        r = self.client.get("/device/RM-707", query_string={"filter": "second"})
        self.assertEqual(r.data.count(b'id="059K394"'), 1)                     # first visible copy gets it

    def test_type_with_underscore_or_en_dash_redirects(self):
        for q in ["RM_696", "RM–696"]:
            r = self.client.get("/", query_string={"q": q})
            self.assertEqual((r.status_code, r.location), (302, "/device/RM-696"), q)

    def test_no_results_and_escaping(self):
        r = self.client.get("/", query_string={"q": "<script>x</script>"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn(b"<script>x", r.data)
        self.assertIn(b"&lt;script&gt;", r.data)

    def test_blank_query_shows_plain_form(self):
        r = self.client.get("/", query_string={"q": "   "})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'name="q"', r.data)
        self.assertNotIn(b"No devices match", r.data)

    def test_layout_uses_divs_for_old_browsers(self):
        r = self.client.get("/")
        for tag in (b"<header", b"<main", b"<footer"):
            self.assertNotIn(tag, r.data)
        self.assertIn(b'id="header"', r.data)
        self.assertIn(b'id="footer"', r.data)

    def test_device_page(self):
        r = self.client.get("/device/RM-696")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Nokia N9-00", r.data)
        self.assertIn(b'id="0590002"', r.data)
        self.assertIn(b"AMERICAS", r.data)
        self.assertIn(b"/device/RM-696.txt", r.data)

    def test_device_canonical_redirect_and_404(self):
        self.assertEqual(self.client.get("/device/rm696").location, "/device/RM-696")
        self.assertEqual(self.client.get("/device/RM-1").status_code, 404)
        self.assertEqual(self.client.get("/device/nonsense").status_code, 404)

    def test_device_filter(self):
        r = self.client.get("/device/RM-696", query_string={"filter": "white"})
        self.assertIn(b"0590002", r.data)
        self.assertNotIn(b"0590001", r.data)
        self.assertNotIn(b"AMERICAS", r.data)
        self.assertIn(b"1 of 3", r.data)

    def test_txt(self):
        r = self.client.get("/device/RM-807.txt")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content_type.startswith("text/plain"))
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertIn(b"059K394: black", r.data)

    def test_devices_and_healthz(self):
        r = self.client.get("/devices")
        self.assertEqual(r.data.count(b'href="/device/'), 24)  # 12 devices x (page + .txt)
        h = self.client.get("/healthz")
        self.assertEqual((h.status_code, h.data), (200, b"ok"))


if __name__ == "__main__":
    unittest.main()
