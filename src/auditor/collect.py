import csv
import io
import logging
import random
import time
import urllib.request
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

from auditor.archive import USER_AGENT
from auditor.classify import CATEGORIES, detect_all, label

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = ROOT / "data" / "real" / "candidates.csv"
RESULTS = ROOT / "data" / "real" / "results.csv"

KEEP = ["doc_id", "site_id", "institution_type", "city_size", "first_seen", "pre_gdpr"]
COLUMNS = KEEP + ["live", "has_text"] + CATEGORIES + ["label"]

SAMPLE_PER_SITE = 50
MORE_PER_SITE = 200
MORE_SEED = 7
SAVE_EVERY = 100
MAX_BYTES = 20_000_000
MIN_TEXT = 50
PAUSE_SECONDS = 2

logging.getLogger("pypdf").setLevel(logging.ERROR)


def download(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read(MAX_BYTES + 1)
    except Exception:
        return None
    if len(data) > MAX_BYTES or not data.startswith(b"%PDF"):
        return None
    return data


def pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return ""


def sample(candidates: list, per_site: int = SAMPLE_PER_SITE, seed: int = 42) -> list:
    rng = random.Random(seed)
    by_site = {}
    for row in candidates:
        if str(row["pre_gdpr"]) == "1":
            by_site.setdefault(row["site_id"], []).append(row)
    chosen = []
    for site_id in sorted(by_site):
        rows = by_site[site_id]
        chosen.extend(rows if len(rows) <= per_site else rng.sample(rows, per_site))
    return chosen


def audit_document(candidate: dict, downloader=download) -> dict:
    data = downloader(candidate["url"])
    text = pdf_text(data) if data else ""
    has_text = len(text.strip()) >= MIN_TEXT
    found = detect_all(text) if has_text else {category: False for category in CATEGORIES}
    row = {key: candidate[key] for key in KEEP}
    row["live"] = int(data is not None)
    row["has_text"] = int(has_text)
    for category in CATEGORIES:
        row[category] = int(found[category])
    row["label"] = label(found)
    return row


def more(candidates: list, done: list, per_site: int = MORE_PER_SITE, seed: int = MORE_SEED) -> list:
    checked = {row["doc_id"] for row in done}
    return [row for row in sample(candidates, per_site, seed) if row["doc_id"] not in checked]


def check_all(chosen: list, downloader=download, pause: float = PAUSE_SECONDS, save=None) -> list:
    results = []
    for number, candidate in enumerate(chosen, start=1):
        results.append(audit_document(candidate, downloader))
        print(f"{number}/{len(chosen)} {candidate['doc_id']}")
        if save and number % SAVE_EVERY == 0:
            save(results)
        time.sleep(pause)
    return results


def collect(candidates: list, downloader=download, pause: float = PAUSE_SECONDS) -> list:
    return check_all(sample(candidates), downloader, pause)


def read_rows(path) -> list:
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_rows(rows: list, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(results: list, results_path) -> None:
    labels = Counter(row["label"] for row in results)
    live = sum(int(row["live"]) for row in results)
    with_text = sum(int(row["has_text"]) for row in results)
    print(f"checked {len(results)} pre-GDPR pdfs: {live} still live, {with_text} with text -> {results_path}")
    for name in ["sensitive", "ordinary", "none"]:
        print(f"  {name}: {labels[name]}")


def main(candidates_path=CANDIDATES, results_path=RESULTS) -> list:
    results = collect(read_rows(candidates_path))
    write_rows(results, results_path)
    report(results, results_path)
    return results


def more_main(candidates_path=CANDIDATES, results_path=RESULTS, downloader=download, pause=PAUSE_SECONDS) -> list:
    done = read_rows(results_path)
    chosen = more(read_rows(candidates_path), done)
    print(f"{len(done)} already checked, checking {len(chosen)} more")
    new = check_all(chosen, downloader, pause, save=lambda rows: write_rows(done + rows, results_path))
    results = done + new
    write_rows(results, results_path)
    report(results, results_path)
    return results


if __name__ == "__main__":
    main()
