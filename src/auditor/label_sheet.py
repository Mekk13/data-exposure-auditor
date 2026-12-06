import csv
import random
from pathlib import Path

from auditor.classify import CATEGORIES
from auditor.collect import read_rows

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = ROOT / "data" / "real" / "candidates.csv"
RESULTS = ROOT / "data" / "real" / "results.csv"
SHEET = ROOT / "data" / "real" / "labels.csv"
TARGETED = ROOT / "data" / "real" / "labels_targeted.csv"
CNP_SHEET = ROOT / "data" / "real" / "labels_cnp.csv"
CNP_COLUMNS = ["doc_id", "url", "cnp"]

SHEET_SIZE = 50
TARGETED_EACH = 15
LIST_WORDS = ["rezultat", "admit", "admis", "olimpiad", "concurs", "clasament", "repartiz", "lista", "liste"]
COLUMNS = ["doc_id", "url"] + CATEGORIES


def make_sheet(results: list, candidates: list, size: int = SHEET_SIZE, seed: int = 42) -> list:
    urls = {row["doc_id"]: row["url"] for row in candidates}
    readable = [row for row in results if str(row["has_text"]) == "1"]
    chosen = readable if len(readable) <= size else random.Random(seed).sample(readable, size)
    rows = []
    for row in sorted(chosen, key=lambda row: row["doc_id"]):
        rows.append({"doc_id": row["doc_id"], "url": urls[row["doc_id"]]} | {category: "" for category in CATEGORIES})
    return rows


def empty_row(doc_id: str, urls: dict) -> dict:
    return {"doc_id": doc_id, "url": urls[doc_id]} | {category: "" for category in CATEGORIES}


def looks_like_list(url: str) -> bool:
    return any(word in url.lower() for word in LIST_WORDS)


def pick(rows: list, size: int, rng: random.Random) -> list:
    return rows if len(rows) <= size else rng.sample(rows, size)


def make_targeted_sheet(results: list, candidates: list, skip: set, each: int = TARGETED_EACH, seed: int = 42) -> list:
    urls = {row["doc_id"]: row["url"] for row in candidates}
    readable = [row for row in results if str(row["has_text"]) == "1" and row["doc_id"] not in skip]
    rng = random.Random(seed)
    flagged = pick([row for row in readable if row["label"] == "sensitive"], each, rng)
    taken = {row["doc_id"] for row in flagged}
    lists = [row for row in readable if row["doc_id"] not in taken and looks_like_list(urls[row["doc_id"]])]
    chosen = flagged + pick(lists, each, rng)
    return [empty_row(doc_id, urls) for doc_id in sorted(row["doc_id"] for row in chosen)]


def make_cnp_sheet(results: list, candidates: list) -> list:
    urls = {row["doc_id"]: row["url"] for row in candidates}
    flagged = sorted(row["doc_id"] for row in results if str(row["cnp"]) == "1")
    return [{"doc_id": doc_id, "url": urls[doc_id], "cnp": ""} for doc_id in flagged]


def write_sheet(rows: list, path, columns: list = COLUMNS) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(results_path=RESULTS, candidates_path=CANDIDATES, sheet_path=SHEET) -> list:
    if Path(sheet_path).exists():
        print(f"{sheet_path} already exists, not overwriting your labels")
        return []
    rows = make_sheet(read_rows(results_path), read_rows(candidates_path))
    write_sheet(rows, sheet_path)
    print(f"wrote {len(rows)} documents to label -> {sheet_path}")
    return rows


def targeted_main(results_path=RESULTS, candidates_path=CANDIDATES, sheet_path=SHEET, targeted_path=TARGETED) -> list:
    if Path(targeted_path).exists():
        print(f"{targeted_path} already exists, not overwriting your labels")
        return []
    skip = {row["doc_id"] for row in read_rows(sheet_path)} if Path(sheet_path).exists() else set()
    rows = make_targeted_sheet(read_rows(results_path), read_rows(candidates_path), skip)
    write_sheet(rows, targeted_path)
    print(f"wrote {len(rows)} targeted documents to label -> {targeted_path}")
    return rows


def cnp_main(results_path=RESULTS, candidates_path=CANDIDATES, sheet_path=CNP_SHEET) -> list:
    if Path(sheet_path).exists():
        print(f"{sheet_path} already exists, not overwriting your labels")
        return []
    rows = make_cnp_sheet(read_rows(results_path), read_rows(candidates_path))
    write_sheet(rows, sheet_path, CNP_COLUMNS)
    print(f"wrote {len(rows)} documents flagged with a CNP to check -> {sheet_path}")
    return rows


if __name__ == "__main__":
    main()
