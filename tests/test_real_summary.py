import tempfile
import unittest
from pathlib import Path

from auditor.classify import CATEGORIES
from auditor.label_sheet import COLUMNS, looks_like_list, main as sheet_main, make_cnp_sheet, make_sheet, make_targeted_sheet, write_sheet
from auditor.real_summary import build_summary, coverage_table, finished_labels


def result(doc_id, live=1, has_text=1, label="none", institution_type="school", **found):
    row = {"doc_id": doc_id, "site_id": doc_id[:5], "institution_type": institution_type, "city_size": "small",
           "first_seen": "2015-01-01", "pre_gdpr": "1", "live": str(live), "has_text": str(has_text), "label": label}
    return row | {category: str(found.get(category, 0)) for category in CATEGORIES}


RESULTS = [
    result("SC-01-D001", label="sensitive", cnp=1, names=1),
    result("SC-01-D002", label="ordinary", names=1),
    result("SC-01-D003", label="none"),
    result("SC-01-D004", has_text=0),
    result("HO-01-D001", live=0, has_text=0, institution_type="hospital"),
]
CANDIDATES = [{"doc_id": row["doc_id"], "url": f"http://site.ro/{row['doc_id']}.pdf"} for row in RESULTS]


class TestSheet(unittest.TestCase):
    def test_only_readable_documents_without_answers(self):
        rows = make_sheet(RESULTS, CANDIDATES)
        self.assertEqual([row["doc_id"] for row in rows], ["SC-01-D001", "SC-01-D002", "SC-01-D003"])
        self.assertEqual(rows[0]["url"], "http://site.ro/SC-01-D001.pdf")
        self.assertTrue(all(row[category] == "" for row in rows for category in CATEGORIES))

    def test_sample_size(self):
        self.assertEqual(len(make_sheet(RESULTS, CANDIDATES, size=2)), 2)

    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder) / "labels.csv"
            write_sheet([], sheet)
            sheet.write_text("my labels", encoding="utf-8")
            self.assertEqual(sheet_main(sheet_path=sheet), [])
            self.assertEqual(sheet.read_text(encoding="utf-8"), "my labels")


class TestTargetedSheet(unittest.TestCase):
    def test_list_words_in_link(self):
        self.assertTrue(looks_like_list("http://site.ro/Rezultate_Olimpiada.pdf"))
        self.assertFalse(looks_like_list("http://site.ro/declaratie.pdf"))

    def test_takes_flagged_and_lists_but_skips_already_labelled(self):
        results = RESULTS + [result("SC-01-D005"), result("SC-01-D006")]
        candidates = CANDIDATES + [{"doc_id": "SC-01-D005", "url": "http://site.ro/rezultate.pdf"},
                                   {"doc_id": "SC-01-D006", "url": "http://site.ro/buget.pdf"}]
        rows = make_targeted_sheet(results, candidates, skip={"SC-01-D002"})
        self.assertEqual([row["doc_id"] for row in rows], ["SC-01-D001", "SC-01-D005"])
        self.assertTrue(all(row[category] == "" for row in rows for category in CATEGORIES))

    def test_skipped_flagged_document_is_left_out(self):
        rows = make_targeted_sheet(RESULTS, CANDIDATES, skip={"SC-01-D001"})
        self.assertEqual(rows, [])


class TestCnpSheet(unittest.TestCase):
    def test_only_cnp_flagged_documents(self):
        rows = make_cnp_sheet(RESULTS, CANDIDATES)
        self.assertEqual(rows, [{"doc_id": "SC-01-D001", "url": "http://site.ro/SC-01-D001.pdf", "cnp": ""}])


class TestSummary(unittest.TestCase):
    def test_cnp_check_counts(self):
        checked = [{"doc_id": "A", "cnp": "1"}, {"doc_id": "B", "cnp": "0"}]
        summary = build_summary(RESULTS, [], [], checked)
        self.assertIn("| 2 | 1 |", summary)

    def test_unfinished_cnp_check_is_skipped(self):
        summary = build_summary(RESULTS, [], [], [{"doc_id": "A", "cnp": ""}])
        self.assertNotIn("CNP check", summary)

    def test_coverage_counts(self):
        lines = coverage_table(RESULTS)
        self.assertIn("| still online | 4 | 5 |", lines[2])
        self.assertIn("| text could be read | 3 | 4 |", lines[3])
        self.assertIn("| contains personal data | 2 | 3 |", lines[4])

    def test_hypothesis_share(self):
        summary = build_summary(RESULTS, [])
        self.assertIn("| all | 1 | 2 | 50.0% |", summary)
        self.assertNotIn("manually labelled", summary)
        self.assertNotIn("http", summary)

    def test_unfinished_labels_are_skipped(self):
        done = {"doc_id": "SC-01-D001"} | {category: "0" for category in CATEGORIES}
        todo = {"doc_id": "SC-01-D002"} | {category: "" for category in CATEGORIES}
        self.assertEqual(finished_labels([done, todo]), [done])

    def test_detector_check_with_labels(self):
        labels = [{"doc_id": "SC-01-D001"} | {category: "0" for category in CATEGORIES} | {"cnp": "1", "names": "1"},
                  {"doc_id": "SC-01-D002"} | {category: "0" for category in CATEGORIES}]
        summary = build_summary(RESULTS, labels)
        self.assertIn("## Detector check on 2 manually labelled documents", summary)
        self.assertIn("| cnp | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 |", summary)
        self.assertIn("| names | 1 | 1 | 0 | 0.500 | 1.000 | 0.667 |", summary)

    def test_targeted_check_is_separate(self):
        targeted = [{"doc_id": "SC-01-D001"} | {category: "0" for category in CATEGORIES}]
        summary = build_summary(RESULTS, [], targeted)
        self.assertNotIn("manually labelled", summary)
        self.assertIn("## Detector check on 1 targeted documents", summary)
        self.assertIn("| cnp | 0 | 1 | 0 |", summary)

    def test_sheet_columns(self):
        self.assertEqual(COLUMNS, ["doc_id", "url"] + CATEGORIES)
