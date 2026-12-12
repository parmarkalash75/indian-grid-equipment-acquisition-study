"""Schema and validation helpers for comparability metadata."""

import csv
import math
from pathlib import Path

from financial_schema import company_year_key, financial_year_number


COMPARABILITY_FIELDNAMES = [
    "company_name",
    "financial_year",
    "scope_basis",
    "exceptional_item_flag",
    "exceptional_item_amount_cr",
    "discontinued_operations_flag",
    "segment_mix_flag",
    "accounting_transition_flag",
    "restated_history_flag",
    "ebitda_adjustment_cr",
    "adjustment_reason",
    "tax_etr_comparability_flag",
    "tax_etr_exclusion_reason",
    "roic_adjustment_review_flag",
    "roic_adjustment_review_note",
    "comparability_note",
]

FLAG_FIELDS = [
    "exceptional_item_flag",
    "discontinued_operations_flag",
    "segment_mix_flag",
    "accounting_transition_flag",
    "restated_history_flag",
    "tax_etr_comparability_flag",
    "roic_adjustment_review_flag",
]

AMOUNT_FIELDS = ["exceptional_item_amount_cr", "ebitda_adjustment_cr"]
ALLOWED_FLAG_VALUES = {"TRUE", "FALSE", "UNCERTAIN"}


def read_comparability_metadata(path: Path) -> list[dict[str, str]]:
    """Read metadata and enforce its schema, keys and value types."""
    if not path.exists():
        raise FileNotFoundError(f"Comparability metadata not found: {path}")

    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    if fieldnames != COMPARABILITY_FIELDNAMES:
        raise ValueError(f"{path} does not match the comparability schema.")

    seen: set[tuple[str, str]] = set()
    for row_number, row in enumerate(rows, start=2):
        key = company_year_key(row)
        if not key[0] or not key[1]:
            raise ValueError(f"{path}:{row_number} has a blank company-year key.")
        financial_year_number(key[1])
        if key in seen:
            raise ValueError(f"Duplicate comparability key in {path}: {key}")
        seen.add(key)

        if not row["scope_basis"].strip():
            raise ValueError(f"{path}:{row_number} has a blank scope_basis.")
        for field in FLAG_FIELDS:
            if row[field] not in ALLOWED_FLAG_VALUES:
                raise ValueError(
                    f"{path}:{row_number} has invalid {field}: {row[field]!r}"
                )
        for field in AMOUNT_FIELDS:
            raw_value = row[field].strip()
            if raw_value:
                try:
                    value = float(raw_value)
                except ValueError as exc:
                    raise ValueError(
                        f"{path}:{row_number} has non-numeric {field}: "
                        f"{raw_value!r}"
                    ) from exc
                if not math.isfinite(value):
                    raise ValueError(
                        f"{path}:{row_number} has non-finite {field}: "
                        f"{raw_value!r}"
                    )

    return rows


def metadata_by_key(
    rows: list[dict[str, str]],
) -> dict[tuple[str, str], dict[str, str]]:
    """Index validated metadata by company-year."""
    return {company_year_key(row): row for row in rows}
