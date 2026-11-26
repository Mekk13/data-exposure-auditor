import csv
import time
from pathlib import Path

from auditor.archive import list_documents
from auditor.synthetic import GDPR_DATE

ROOT = Path(__file__).resolve().parents[2]
SITES = ROOT / "data" / "real" / "sites.csv"
CANDIDATES = ROOT / "data" / "real" / "candidates.csv"

COLUMNS = ["doc_id", "site_id", "institution_type", "city_size", "url", "first_seen", "pre_gdpr"]
PAUSE_SECONDS = 2


def read_sites(path) -> list:
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def discover(sites: list, lister=list_documents, pause: float = PAUSE_SECONDS) -> list:
    rows = []
    for site in sites:
        documents = lister(site["domain"])
        for number, document in enumerate(documents, start=1):
            rows.append({
                "doc_id": f"{site['site_id']}-D{number:03d}",
                "site_id": site["site_id"],
                "institution_type": site["institution_type"],
                "city_size": site["city_size"],
                "url": document["url"],
                "first_seen": document["first_seen"].isoformat(),
                "pre_gdpr": int(document["first_seen"] < GDPR_DATE),
            })
        time.sleep(pause)
    return rows


def write_candidates(rows: list, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(sites_path=SITES, candidates_path=CANDIDATES) -> list:
    rows = discover(read_sites(sites_path))
    write_candidates(rows, candidates_path)
    pre = sum(row["pre_gdpr"] for row in rows)
    print(f"found {len(rows)} pdfs, {pre} first seen before GDPR -> {candidates_path}")
    return rows


if __name__ == "__main__":
    main()
