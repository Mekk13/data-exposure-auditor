import random
import tempfile
import unittest
from pathlib import Path

from auditor.collect import COLUMNS, audit_document, collect, more, more_main, pdf_text, read_rows, sample, write_rows
from auditor.synthetic import fake_cnp


def make_pdf(lines: list) -> bytes:
    content = "BT /F1 10 Tf 12 TL 50 750 Td " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("latin-1")


CNP = fake_cnp(random.Random(1))
LIST_PDF = make_pdf(["Lista elevilor clasei a V-a, anul scolar 2015-2016",
                     f"1. POPESCU Ion, CNP {CNP}, media 9"])
EMPTY_PDF = make_pdf([])


def candidate(doc_id="SC-01-D001", url="http://scoala.ro/a.pdf", pre_gdpr="1", site_id="SC-01"):
    return {"doc_id": doc_id, "site_id": site_id, "institution_type": "school", "city_size": "small",
            "url": url, "first_seen": "2015-01-01", "pre_gdpr": pre_gdpr}


class TestPdfText(unittest.TestCase):
    def test_reads_text(self):
        self.assertIn(CNP, pdf_text(LIST_PDF))

    def test_broken_pdf_gives_empty_text(self):
        self.assertEqual(pdf_text(b"%PDF-1.4 broken"), "")


class TestAuditDocument(unittest.TestCase):
    def test_live_pdf_with_cnp(self):
        row = audit_document(candidate(), downloader=lambda url: LIST_PDF)
        self.assertEqual((row["live"], row["has_text"], row["cnp"]), (1, 1, 1))
        self.assertEqual(row["label"], "sensitive")
        self.assertNotIn("url", row)

    def test_dead_link(self):
        row = audit_document(candidate(), downloader=lambda url: None)
        self.assertEqual((row["live"], row["has_text"], row["label"]), (0, 0, "none"))

    def test_pdf_without_text(self):
        row = audit_document(candidate(), downloader=lambda url: EMPTY_PDF)
        self.assertEqual((row["live"], row["has_text"], row["label"]), (1, 0, "none"))


class TestSample(unittest.TestCase):
    def test_only_pre_gdpr(self):
        rows = [candidate("A", pre_gdpr="1"), candidate("B", pre_gdpr="0")]
        self.assertEqual([row["doc_id"] for row in sample(rows)], ["A"])

    def test_caps_each_site_and_is_repeatable(self):
        rows = [candidate(f"SC-01-D{n:03d}") for n in range(80)] + [candidate("HO-01-D001", site_id="HO-01")]
        chosen = sample(rows, per_site=10)
        self.assertEqual(len(chosen), 11)
        self.assertEqual(chosen, sample(rows, per_site=10))


class TestCollect(unittest.TestCase):
    def test_collect_and_save(self):
        rows = [candidate("SC-01-D001"), candidate("SC-01-D002", url="http://scoala.ro/gone.pdf")]
        pages = {"http://scoala.ro/a.pdf": LIST_PDF}
        results = collect(rows, downloader=pages.get, pause=0)
        self.assertEqual([row["live"] for row in results], [1, 0])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "results.csv"
            write_rows(results, path)
            saved = read_rows(path)
        self.assertEqual(list(saved[0].keys()), COLUMNS)
        self.assertEqual(saved[0]["label"], "sensitive")


class TestMore(unittest.TestCase):
    def test_more_skips_already_checked(self):
        rows = [candidate(f"SC-01-D{n:03d}") for n in range(5)]
        chosen = more(rows, [{"doc_id": "SC-01-D001"}], per_site=10)
        self.assertEqual([row["doc_id"] for row in chosen], ["SC-01-D000", "SC-01-D002", "SC-01-D003", "SC-01-D004"])

    def test_more_main_keeps_old_rows(self):
        rows = [candidate("SC-01-D001"), candidate("SC-01-D002", url="http://scoala.ro/gone.pdf")]
        pages = {"http://scoala.ro/a.pdf": LIST_PDF}
        with tempfile.TemporaryDirectory() as folder:
            candidates_path = Path(folder) / "candidates.csv"
            results_path = Path(folder) / "results.csv"
            with open(candidates_path, "w", newline="", encoding="utf-8") as file:
                file.write("doc_id,site_id,institution_type,city_size,url,first_seen,pre_gdpr\n")
                for row in rows:
                    file.write(",".join(row[key] for key in ["doc_id", "site_id", "institution_type", "city_size",
                                                              "url", "first_seen", "pre_gdpr"]) + "\n")
            write_rows(collect(rows[:1], downloader=pages.get, pause=0), results_path)
            more_main(candidates_path, results_path, downloader=pages.get, pause=0)
            saved = read_rows(results_path)
        self.assertEqual([row["doc_id"] for row in saved], ["SC-01-D001", "SC-01-D002"])
        self.assertEqual([row["live"] for row in saved], ["1", "0"])
