import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path

from auditor.discover import COLUMNS, discover, read_sites, write_candidates

SITES = [
    {"site_id": "SC-01", "domain": "scoala.ro", "institution_type": "school", "city_size": "small"},
    {"site_id": "HO-01", "domain": "spital.ro", "institution_type": "hospital", "city_size": "large"},
]

FOUND = {
    "scoala.ro": [
        {"url": "http://scoala.ro/a.pdf", "first_seen": date(2015, 1, 1)},
        {"url": "http://scoala.ro/b.pdf", "first_seen": date(2018, 5, 25)},
    ],
    "spital.ro": [],
}


def fake_lister(domain):
    return FOUND[domain]


class TestDiscover(unittest.TestCase):
    def setUp(self):
        self.rows = discover(SITES, lister=fake_lister, pause=0)

    def test_one_row_per_pdf(self):
        self.assertEqual(len(self.rows), 2)
        self.assertEqual([row["doc_id"] for row in self.rows], ["SC-01-D001", "SC-01-D002"])

    def test_site_attributes_copied(self):
        self.assertEqual(self.rows[0]["institution_type"], "school")
        self.assertEqual(self.rows[0]["city_size"], "small")

    def test_pre_gdpr_flag(self):
        self.assertEqual(self.rows[0]["pre_gdpr"], 1)
        self.assertEqual(self.rows[1]["pre_gdpr"], 0)
        self.assertEqual(self.rows[0]["first_seen"], "2015-01-01")


class TestFiles(unittest.TestCase):
    def test_round_trip(self):
        rows = discover(SITES, lister=fake_lister, pause=0)
        with tempfile.TemporaryDirectory() as folder:
            sites_path = Path(folder) / "sites.csv"
            with open(sites_path, "w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=list(SITES[0].keys()))
                writer.writeheader()
                writer.writerows(SITES)
            self.assertEqual(read_sites(sites_path), SITES)
            candidates_path = Path(folder) / "candidates.csv"
            write_candidates(rows, candidates_path)
            with open(candidates_path, newline="", encoding="utf-8") as file:
                saved = list(csv.DictReader(file))
        self.assertEqual(list(saved[0].keys()), COLUMNS)
        self.assertEqual(saved[0]["url"], "http://scoala.ro/a.pdf")
