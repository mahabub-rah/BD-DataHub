"""Smoke tests for the public pages. No network: the app is built from seed/ into a temporary database.

Run:  python -m unittest discover -s tests
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

_TMP = tempfile.TemporaryDirectory(prefix="bdh-test-")
os.environ["BDH_DATABASE"] = str(Path(_TMP.name) / "test.db")  # must be set before the app is imported
os.environ.pop("BDH_ALLOWED_HOSTS", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ESCAPED_PAPER = "W2136092540"  # its OpenAlex landing URL came with a literal "&amp;"


def setUpModule():
    global client
    client = TestClient(app)
    client.__enter__()  # runs the lifespan: schema + seed load


def tearDownModule():
    client.__exit__(None, None, None)
    _TMP.cleanup()


def sitemap_locs() -> list[str]:
    root = ET.fromstring(client.get("/sitemap.xml").content)
    return [el.text for el in root.iter(f"{SITEMAP_NS}loc")]


def dataset_slugs() -> list[str]:
    return [loc.rsplit("/", 1)[1] for loc in sitemap_locs() if "/datasets/" in loc]


def research_slug() -> str:
    return next(loc.rsplit("/", 1)[1] for loc in sitemap_locs() if "/research/" in loc)


class PagesTest(unittest.TestCase):
    def ok(self, url: str, **kw):
        r = client.get(url, **kw)
        self.assertEqual(r.status_code, 200, f"{url} -> {r.status_code}")
        return r

    def test_home(self):
        self.assertIn("<html", self.ok("/").text.lower())

    def test_healthz(self):
        self.assertEqual(self.ok("/healthz").text, "ok")

    def test_datasets_search(self):
        for q in [None, "gdp", "রেমিট্যান্স", "monthly rainfall csv 2015-2020", '"unclosed', "a AND"]:
            with self.subTest(q=q):
                self.ok("/datasets", params={"q": q} if q else None)

    def test_dataset_page_and_citation_files(self):
        slug = dataset_slugs()[0]
        self.ok(f"/datasets/{slug}")
        bib = self.ok(f"/datasets/{slug}/cite.bib").text
        self.assertTrue(bib.startswith("@misc{"))
        ris = self.ok(f"/datasets/{slug}/cite.ris").text
        self.assertTrue(ris.startswith("TY  - DATA"))
        self.assertIn("ER  - ", ris)

    def test_papers(self):
        self.ok("/papers")
        self.ok(f"/papers/{ESCAPED_PAPER}")

    def test_research(self):
        self.ok("/research")
        self.ok(f"/research/{research_slug()}")

    def test_search_all(self):
        self.ok("/search", params={"q": "climate"})

    def test_organizations_and_about(self):
        self.ok("/organizations")
        self.ok("/about")

    def test_robots(self):
        self.assertIn("Sitemap:", self.ok("/robots.txt").text)

    def test_sitemap(self):
        locs = sitemap_locs()  # parsing would fail on invalid XML
        self.assertGreater(len(locs), 4900)
        self.assertLess(len(locs), 50_000)
        self.assertTrue(any("/papers/W" in u for u in locs))
        self.assertTrue(any(u.endswith("/research") for u in locs))
        self.assertTrue(any("/research/" in u for u in locs))
        self.assertFalse(any(u.endswith("/organizations/sid") for u in locs))
        self.assertEqual(len(locs), len(set(locs)))

    def test_not_found(self):
        for url in ["/datasets/no-such-dataset", "/datasets/no-such-dataset/cite.bib", "/datasets/x/cite.txt",
                    "/organizations/no-such-org", "/papers/W0", "/research/no-such-category", "/no-such-page"]:
            with self.subTest(url=url):
                self.assertEqual(client.get(url).status_code, 404)


class RegressionTest(unittest.TestCase):
    def test_paper_urls_not_double_escaped(self):  # item 1
        html = client.get(f"/papers/{ESCAPED_PAPER}").text
        self.assertIn("func=service&amp;doc_library", html)
        self.assertNotIn("&amp;amp;", html)

    def test_gzip(self):  # item 3
        r = client.get("/", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(r.headers.get("content-encoding"), "gzip")
        self.assertEqual(client.get("/healthz", headers={"Accept-Encoding": "gzip"}).text, "ok")

    def test_bibtex_keys_unique(self):  # item 4
        slugs = dataset_slugs()
        keys = [re.match(r"@misc\{([^,]+),", client.get(f"/datasets/{s}/cite.bib").text).group(1) for s in slugs]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(re.fullmatch(r"[a-z0-9-]+", k) for k in keys))

    def test_category_redirect_is_encoded(self):  # item 5
        r = client.get("/categories/a%26b", follow_redirects=False)
        self.assertEqual(r.status_code, 307)
        self.assertEqual(r.headers["location"], "/datasets?category=a%26b")


if __name__ == "__main__":
    unittest.main()
