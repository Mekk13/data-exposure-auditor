import csv
import random
from pathlib import Path

from auditor.classify import CATEGORIES
from auditor.collect import read_rows

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = ROOT / "data" / "real" / "candidates.csv"
RESULTS = ROOT / "data" / "real" / "results.csv"
SHEET = ROOT / "data" / "real" / "labels.csv"

SHEET_SIZE = 50
COLUMNS = ["doc_id", "url"] + CATEGORIES


def make_sheet(results: list, candidates: list, size: int = SHEET_SIZE, seed: int = 42) -> list:
    urls = {row["doc_id"]: row["url"] for row in candidates}
    readable = [row for row in results if str(row["has_text"]) == "1"]
    chosen = readable if len(readable) <= size else random.Random(seed).sample(readable, size)
    rows = []
    for row in sorted(chosen, key=lambda row: row["doc_id"]):
        rows.append({"doc_id": row["doc_id"], "url": urls[row["doc_id"]]} | {category: "" for category in CATEGORIES})
    return rows


def write_sheet(rows: list, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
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


if __name__ == "__main__":
    main()
