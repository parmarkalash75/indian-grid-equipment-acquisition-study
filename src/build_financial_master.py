"""Combine company-level raw financial CSVs into one scalable master file."""

from pathlib import Path

from financial_schema import (
    company_year_key,
    read_financial_csv,
    reject_duplicate_keys,
    sort_financial_rows,
    write_financial_csv,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
COMPANY_DIR = PROJECT_ROOT / "data/raw/financials/companies"
MASTER_PATH = PROJECT_ROOT / "data/processed/company_financials.csv"


def find_company_files() -> list[Path]:
    """Return every company CSV in a deterministic filename order."""
    if not COMPANY_DIR.exists():
        raise FileNotFoundError(f"Company financial directory not found: {COMPANY_DIR}")

    company_files = sorted(COMPANY_DIR.glob("*.csv"))
    if not company_files:
        raise ValueError(f"No company CSV files found in {COMPANY_DIR}")
    return company_files


def read_company_file(path: Path) -> list[dict[str, str]]:
    """Read one file and ensure it contains exactly one company."""
    rows = read_financial_csv(path)
    if not rows:
        raise ValueError(f"Company CSV contains no rows: {path}")

    companies = {row["company_name"].strip() for row in rows}
    if len(companies) != 1:
        raise ValueError(
            f"{path} must contain exactly one company; found {sorted(companies)}"
        )

    reject_duplicate_keys(rows, label=path.name)
    return rows


def build_master_rows(company_files: list[Path]) -> list[dict[str, str]]:
    """Combine validated company files and reject cross-file duplicates."""
    master_rows: list[dict[str, str]] = []
    source_by_key: dict[tuple[str, str], str] = {}

    for path in company_files:
        for row in read_company_file(path):
            key = company_year_key(row)
            if key in source_by_key:
                raise ValueError(
                    f"Duplicate key {key} appears in {source_by_key[key]} "
                    f"and {path.name}."
                )
            source_by_key[key] = path.name
            master_rows.append(row)

    reject_duplicate_keys(master_rows, label="combined company files")
    return sort_financial_rows(master_rows)


def main() -> None:
    company_files = find_company_files()
    master_rows = build_master_rows(company_files)
    write_financial_csv(MASTER_PATH, master_rows)

    company_count = len({row["company_name"] for row in master_rows})
    print("Financial master built successfully.")
    print(f"  Company files read: {len(company_files)}")
    print(f"  Companies combined: {company_count}")
    print(f"  Rows written: {len(master_rows)}")
    print(f"  Unique company-year keys: {len({company_year_key(row) for row in master_rows})}")
    print(f"  Master output: {MASTER_PATH}")


if __name__ == "__main__":
    main()
