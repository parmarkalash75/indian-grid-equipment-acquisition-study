"""Generic validation for any number of company financial CSV files."""

import csv
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

from financial_schema import (
    FINANCIAL_NUMERIC_FIELDS,
    compare_rows_field_for_field,
    company_year_key,
    duplicate_keys,
    read_financial_csv,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
COMPANY_DIR = PROJECT_ROOT / "data/raw/financials/companies"
MASTER_PATH = PROJECT_ROOT / "data/processed/company_financials.csv"
TAX_ROUNDING_TOLERANCE_CR = Decimal("0.0001")  # Approved default: INR 0.01 lakh
# FY26 Quality Power prints PBT, PAT and tax to INR 0.01 million. Its
# independently rounded figures differ by exactly INR 0.001 crore.
SOURCE_PRECISION_TAX_TOLERANCES = {
    (
        "Quality Power Electrical Equipments Ltd",
        "FY26",
        "Quality Power Annual Report 2025-26",
    ): Decimal("0.0010"),
}


def tax_rounding_tolerance(row: dict[str, str]) -> Decimal:
    """Use a wider source-precision limit only for the documented report row."""
    key = (row["company_name"], row["financial_year"], row["source_document"])
    return SOURCE_PRECISION_TAX_TOLERANCES.get(key, TAX_ROUNDING_TOLERANCE_CR)


def validate_numeric_fields(
    rows: list[dict[str, str]], label: str, errors: list[str]
) -> None:
    """Require every financial amount to be numeric and finite."""
    for row in rows:
        key = company_year_key(row)
        for field in FINANCIAL_NUMERIC_FIELDS:
            raw_value = row[field].strip()
            try:
                value = float(raw_value)
            except ValueError:
                errors.append(
                    f"{label} {key}: {field} must be numeric; "
                    f"found {raw_value!r}."
                )
                continue
            if not math.isfinite(value):
                errors.append(f"{label} {key}: {field} must be finite.")
        try:
            tax_bridge = Decimal(row["pbt"]) - Decimal(row["pat"])
            reported_tax = Decimal(row["income_tax_expense"])
            tolerance = tax_rounding_tolerance(row)
            if abs(reported_tax - tax_bridge) > tolerance:
                errors.append(
                    f"{label} {key}: reported income tax differs from PBT less "
                    f"PAT by more than INR {tolerance} crore."
                )
        except (InvalidOperation, ValueError):
            pass


def validate_master() -> tuple[list[str], list[str], int, int, int, int]:
    """Validate source files and prove that the master is their exact union."""
    errors: list[str] = []
    warnings: list[str] = []
    company_files = sorted(COMPANY_DIR.glob("*.csv"))
    company_rows: list[dict[str, str]] = []

    if not company_files:
        return [f"No company CSV files found in {COMPANY_DIR}."], warnings, 0, 0, 0, 0

    try:
        for path in company_files:
            rows = read_financial_csv(path)
            if not rows:
                errors.append(f"{path.name} contains no rows.")
                continue
            companies = {row["company_name"].strip() for row in rows}
            if len(companies) != 1:
                errors.append(
                    f"{path.name} must contain one company; "
                    f"found {sorted(companies)}."
                )
            duplicates = duplicate_keys(rows)
            if duplicates:
                errors.append(f"{path.name} has duplicate keys: {duplicates}")
            validate_numeric_fields(rows, path.name, errors)
            company_rows.extend(rows)

        master_rows = read_financial_csv(MASTER_PATH)
    except (FileNotFoundError, ValueError, csv.Error) as exc:
        return [str(exc)], warnings, len(company_files), len(company_rows), 0, 0

    source_duplicates = duplicate_keys(company_rows)
    if source_duplicates:
        errors.append(f"Company files have cross-file duplicates: {source_duplicates}")

    master_duplicates = duplicate_keys(master_rows)
    if master_duplicates:
        errors.append(f"Financial master has duplicate keys: {master_duplicates}")

    validate_numeric_fields(master_rows, "financial master", errors)
    integrity_errors = compare_rows_field_for_field(
        company_rows, master_rows, "financial master"
    )
    errors.extend(integrity_errors)
    unique_key_count = len({company_year_key(row) for row in company_rows})

    return (
        errors,
        warnings,
        len(company_files),
        len(company_rows),
        unique_key_count,
        len(master_rows),
    )


def print_results(
    errors: list[str],
    warnings: list[str],
    company_file_count: int,
    source_row_count: int,
    unique_key_count: int,
    master_row_count: int,
) -> None:
    print("Generic financial master validation\n")
    print(f"Company files: {company_file_count}")
    print(f"Source rows: {source_row_count}")
    print(f"Unique company-year keys: {unique_key_count}")
    print(f"Master rows: {master_row_count}\n")
    print(f"ERRORS ({len(errors)})" + ("" if errors else " - none found"))
    for message in errors:
        print(f"  - {message}")
    print(f"\nWARNINGS ({len(warnings)})" + ("" if warnings else " - none found"))
    for message in warnings:
        print(f"  - {message}")
    print()
    if errors:
        print("RESULT: FAILED - fix the scalable master problems above.")
    else:
        print("RESULT: PASSED - master exactly matches all company source files.")


def main() -> int:
    result = validate_master()
    print_results(*result)
    return 1 if result[0] else 0


if __name__ == "__main__":
    sys.exit(main())
