from pathlib import Path

from auditor.analyze import (breakdown, metrics_table, per_category_metrics, percent, read_rows, sensitive_share,
                             share_table, wilson)
from auditor.classify import CATEGORIES

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "data" / "real" / "results.csv"
LABELS = ROOT / "data" / "real" / "labels.csv"
SUMMARY = ROOT / "results" / "real_summary.md"


def count(rows: list, column: str) -> int:
    return sum(1 for row in rows if str(row[column]) == "1")


def rate_line(name: str, part: int, whole: int) -> str:
    low, high = wilson(part, whole)
    share = part / whole if whole else 0.0
    return f"| {name} | {part} | {whole} | {percent(share)} | {percent(low)} - {percent(high)} |"


def coverage_table(results: list) -> list:
    live = [row for row in results if str(row["live"]) == "1"]
    readable = [row for row in live if str(row["has_text"]) == "1"]
    with_data = [row for row in readable if row["label"] != "none"]
    return ["| step | count | out of | share | 95% CI |", "|---|---|---|---|---|",
            rate_line("still online", len(live), len(results)),
            rate_line("text could be read", len(readable), len(live)),
            rate_line("contains personal data", len(with_data), len(readable))]


def category_table(results: list) -> list:
    readable = [row for row in results if str(row["has_text"]) == "1"]
    lines = ["| category | documents | share of readable |", "|---|---|---|"]
    for category in CATEGORIES:
        found = count(readable, category)
        share = found / len(readable) if readable else 0.0
        lines.append(f"| {category} | {found} | {percent(share)} |")
    return lines


def finished_labels(labels: list) -> list:
    return [row for row in labels if all(row[category] in ("0", "1") for category in CATEGORIES)]


def build_summary(results: list, labels: list) -> str:
    lines = ["# Real data summary", "",
             "Aggregate numbers only. No documents, links or personal data are stored here.", "",
             f"Pre-GDPR PDFs checked: {len(results)}", ""]
    lines += ["## Coverage", ""] + coverage_table(results) + [""]
    lines += ["## Hypothesis", "",
              "Among exposed pre-GDPR documents that contain personal data, the share labelled sensitive:", ""]
    lines += share_table("group", {"all": sensitive_share(results)}) + [""]
    lines += ["## By institution type", ""] + share_table("institution_type", breakdown(results, "institution_type"))
    lines += ["", "## By city size", ""] + share_table("city_size", breakdown(results, "city_size")) + [""]
    lines += ["## Categories found", ""] + category_table(results) + [""]
    done = finished_labels(labels)
    if done:
        lines += [f"## Detector check on {len(done)} manually labelled documents", ""]
        lines += metrics_table(per_category_metrics(done, results)) + [""]
    return "\n".join(lines)


def main(results_path=RESULTS, labels_path=LABELS, summary_path=SUMMARY) -> str:
    labels = read_rows(labels_path) if Path(labels_path).exists() else []
    summary = build_summary(read_rows(results_path), labels)
    summary_path = Path(summary_path)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "w", newline="", encoding="utf-8") as file:
        file.write(summary)
    print(summary)
    print(f"wrote {summary_path}")
    return summary


if __name__ == "__main__":
    main()
