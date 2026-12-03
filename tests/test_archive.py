import json
import unittest
import urllib.parse
from datetime import date

from auditor.archive import cdx_query, first_seen, list_documents, parse_cdx

SAMPLE = json.dumps([
    ["original", "timestamp"],
    ["http://scoala.ro/liste/elevi.pdf", "20150312093000"],
    ["https://scoala.ro/anunt.pdf", "20200101000000"],
])


class TestQuery(unittest.TestCase):
    def test_query_asks_for_pdfs_of_the_domain(self):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(cdx_query("scoala.ro", 10)).query)
        self.assertEqual(params["url"], ["scoala.ro/*"])
        self.assertEqual(params["filter"], ["mimetype:application/pdf", "statuscode:200"])
        self.assertEqual(params["collapse"], ["urlkey"])
        self.assertEqual(params["limit"], ["10"])

    def test_query_only_asks_for_captures_before_gdpr(self):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(cdx_query("scoala.ro")).query)
        self.assertEqual(params["to"], ["20180524"])


class TestParse(unittest.TestCase):
    def test_first_seen(self):
        self.assertEqual(first_seen("20150312093000"), date(2015, 3, 12))

    def test_skips_header(self):
        rows = parse_cdx(SAMPLE)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], {"url": "http://scoala.ro/liste/elevi.pdf", "first_seen": date(2015, 3, 12)})

    def test_empty_answer(self):
        self.assertEqual(parse_cdx(""), [])
        self.assertEqual(parse_cdx("[]"), [])


class TestListDocuments(unittest.TestCase):
    def test_uses_fetcher(self):
        asked = []

        def fake_fetch(url):
            asked.append(url)
            return SAMPLE

        rows = list_documents("scoala.ro", fetcher=fake_fetch)
        self.assertEqual(len(asked), 1)
        self.assertIn("scoala.ro", asked[0])
        self.assertEqual(rows[1]["first_seen"], date(2020, 1, 1))
