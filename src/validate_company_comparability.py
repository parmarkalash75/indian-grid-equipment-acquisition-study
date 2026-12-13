"""Validate scalable comparability flags as an exact metadata projection."""

import csv
from pathlib import Path

from comparability_metadata import COMPARABILITY_FIELDNAMES


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = PROJECT_ROOT / "data/processed/company_financials.csv"
METADATA_PATH = PROJECT_ROOT / "data/raw/financials/comparability_metadata.csv"
FLAGS_PATH = PROJECT_ROOT / "data/processed/company_comparability_flags.csv"


def read_rows(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        return list(reader), reader.fieldnames or []


def keyed(rows: list[dict[str, str]]) -> dict[tuple[str, str], dict[str, str]]:
    return {(row["company_name"], row["financial_year"]): row for row in rows}


def main() -> int:
    financial_rows, _ = read_rows(MASTER_PATH)
    metadata_rows, metadata_header = read_rows(METADATA_PATH)
    flag_rows, flag_header = read_rows(FLAGS_PATH)
    errors: list[str] = []

    if metadata_header != COMPARABILITY_FIELDNAMES:
        errors.append("Metadata schema does not match the required flag schema.")
    if flag_header != COMPARABILITY_FIELDNAMES:
        errors.append("Processed flag schema does not match the required schema.")

    financial_keys = {
        (row["company_name"], row["financial_year"]) for row in financial_rows
    }
    metadata_by_key = keyed(metadata_rows)
    flags_by_key = keyed(flag_rows)
    if len(metadata_rows) != len(metadata_by_key):
        errors.append("Comparability metadata contains duplicate keys.")
    if len(flag_rows) != len(flags_by_key):
        errors.append("Processed comparability flags contain duplicate keys.")
    if set(metadata_by_key) != financial_keys:
        errors.append("Metadata keys do not exactly match financial keys.")
    if flags_by_key != metadata_by_key:
        errors.append("Processed flags are not an exact projection of metadata.")

    print("Scalable comparability validation")
    print(f"Financial keys: {len(financial_keys)}")
    print(f"Metadata rows: {len(metadata_rows)}")
    print(f"Processed flag rows: {len(flag_rows)}")
    print(f"ERRORS ({len(errors)})" + ("" if errors else " - none found"))
    for error in errors:
        print(f"  - {error}")
    if errors:
        print("RESULT: FAILED - fix the comparability mismatches above.")
    else:
        print("RESULT: PASSED - metadata and processed flags match exactly.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
