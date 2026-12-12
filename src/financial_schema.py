"""Shared schema and CSV helpers for company financial histories."""

import csv
from pathlib import Path


FINANCIAL_FIELDNAMES = [
    "company_name",
    "financial_year",
    "revenue",
    "other_income",
    "ebitda",
    "depreciation",
    "ebit",
    "finance_cost",
    "pbt",
    "pat",
    "income_tax_expense",
    "total_assets",
    "total_equity",
    "total_debt",
    "cash_and_equivalents",
    "trade_receivables",
    "inventory",
    "trade_payables",
    "operating_cash_flow",
    "capital_expenditure",
    "currency",
    "unit",
    "source_document",
    "source_page",
    "verification_status",
]

FINANCIAL_NUMERIC_FIELDS = [
    "revenue",
    "other_income",
    "ebitda",
    "depreciation",
    "ebit",
    "finance_cost",
    "pbt",
    "pat",
    "income_tax_expense",
    "total_assets",
    "total_equity",
    "total_debt",
    "cash_and_equivalents",
    "trade_receivables",
    "inventory",
    "trade_payables",
    "operating_cash_flow",
    "capital_expenditure",
]


def company_year_key(row: dict[str, str]) -> tuple[str, str]:
    """Return the business key used throughout the financial pipeline."""
    return row["company_name"].strip(), row["financial_year"].strip()


def financial_year_number(financial_year: str) -> int:
    """Convert an FY label such as FY26 to a sortable integer."""
    if len(financial_year) != 4 or not financial_year.startswith("FY"):
        raise ValueError(f"Unexpected financial year: {financial_year!r}")
    return int(financial_year[2:])


def read_financial_csv(path: Path) -> list[dict[str, str]]:
    """Read a financial CSV and require the exact shared schema."""
    if not path.exists():
        raise FileNotFoundError(f"Financial CSV not found: {path}")

    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    if fieldnames != FINANCIAL_FIELDNAMES:
        raise ValueError(
            f"{path} does not match the required financial schema."
        )

    for row_number, row in enumerate(rows, start=2):
        if not row["company_name"].strip() or not row["financial_year"].strip():
            raise ValueError(
                f"{path}:{row_number} has a blank company-year key."
            )
        financial_year_number(row["financial_year"].strip())

    return rows


def reject_duplicate_keys(
    rows: list[dict[str, str]], label: str = "financial rows"
) -> None:
    """Raise an error when a company-year key appears more than once."""
    duplicates = duplicate_keys(rows)
    if duplicates:
        raise ValueError(f"Duplicate company-year keys in {label}: {duplicates}")


def duplicate_keys(rows: list[dict[str, str]]) -> list[tuple[str, str]]:
    """Return sorted duplicate company-year keys."""
    seen: set[tuple[str, str]] = set()
    duplicates: set[tuple[str, str]] = set()
    for row in rows:
        key = company_year_key(row)
        if key in seen:
            duplicates.add(key)
        seen.add(key)

    return sorted(duplicates)


def rows_by_key(
    rows: list[dict[str, str]],
) -> dict[tuple[str, str], dict[str, str]]:
    """Index financial rows by their company-year business key."""
    return {company_year_key(row): row for row in rows}


def compare_rows_field_for_field(
    reference_rows: list[dict[str, str]],
    candidate_rows: list[dict[str, str]],
    candidate_label: str,
) -> list[str]:
    """Return every key or string-field difference between two datasets."""
    errors: list[str] = []
    reference_by_key = rows_by_key(reference_rows)
    candidate_by_key = rows_by_key(candidate_rows)

    if set(candidate_by_key) != set(reference_by_key):
        missing = sorted(set(reference_by_key) - set(candidate_by_key))
        unexpected = sorted(set(candidate_by_key) - set(reference_by_key))
        errors.append(
            f"{candidate_label} key mismatch. Missing: {missing}; "
            f"unexpected: {unexpected}."
        )

    for key in sorted(set(reference_by_key) & set(candidate_by_key)):
        for field in FINANCIAL_FIELDNAMES:
            expected = reference_by_key[key][field]
            actual = candidate_by_key[key][field]
            if actual != expected:
                errors.append(
                    f"{candidate_label} {key}: {field} changed from "
                    f"{expected!r} to {actual!r}."
                )

    return errors


def sort_financial_rows(
    rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Return rows ordered by company and then financial year."""
    return sorted(
        rows,
        key=lambda row: (
            row["company_name"].casefold(),
            financial_year_number(row["financial_year"]),
        ),
    )


def write_financial_csv(path: Path, rows: list[dict[str, str]]) -> None:
    """Write rows using the exact shared schema and stable LF endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=FINANCIAL_FIELDNAMES,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
