"""Validate deterministic pilot metrics against the scalable master."""

import csv
import math
from pathlib import Path
import statistics
import sys

from comparability_metadata import COMPARABILITY_FIELDNAMES


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data/processed/company_financials.csv"
METRICS_PATH = PROJECT_ROOT / "data/processed/pilot_financial_metrics.csv"
FLAGS_PATH = PROJECT_ROOT / "data/processed/pilot_comparability_flags.csv"
METADATA_PATH = PROJECT_ROOT / "data/raw/financials/comparability_metadata.csv"
EXPECTED_ROW_COUNT = 25
EXPECTED_COMPANIES = {
    "Bharat Bijlee Ltd",
    "Dynamic Cables Ltd",
    "Genus Power Infrastructures Ltd",
    "Shilchar Technologies Ltd",
    "Yash Highvoltage Ltd",
}

METRIC_FIELDS = [
    "company_name",
    "financial_year",
    "revenue",
    "ebitda",
    "operating_cash_flow",
    "operating_ebit_proxy",
    "reported_effective_tax_rate",
    "screening_tax_rate",
    "screening_tax_rate_method",
    "eligible_tax_year_count",
    "nopat",
    "nopat_margin",
    "invested_capital",
    "average_invested_capital",
    "roic",
    "invested_capital_turnover",
    "ebitda_margin",
    "ebit_margin",
    "pat_margin",
    "net_debt",
    "net_debt_to_ebitda",
    "operating_working_capital",
    "working_capital_to_revenue",
    "operating_cash_flow_margin",
    "operating_cash_flow_to_ebitda",
    "fcf_proxy",
    "fcf_to_ebitda",
    "capex_to_revenue",
    "receivable_days",
    "working_capital_absorption",
    "receivables_growth_minus_revenue_growth",
    "inventory_growth_minus_revenue_growth",
    "cash_conversion_margin_gap",
    "revenue_growth_yoy",
]

FLAG_FIELDS = COMPARABILITY_FIELDNAMES

RAW_NUMERIC_FIELDS = [
    "revenue",
    "ebitda",
    "depreciation",
    "ebit",
    "pbt",
    "pat",
    "income_tax_expense",
    "total_equity",
    "total_debt",
    "cash_and_equivalents",
    "trade_receivables",
    "inventory",
    "trade_payables",
    "operating_cash_flow",
    "capital_expenditure",
]

FALLBACK_TAX_RATE = 0.25168
MINIMUM_MEANINGFUL_PBT = 1.0


def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    """Read a CSV and return its rows and header."""
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        return list(reader), reader.fieldnames or []


def make_key(row: dict[str, str]) -> tuple[str, str]:
    return row["company_name"].strip(), row["financial_year"].strip()


def parse_required_number(
    row: dict[str, str], field: str, label: str, errors: list[str]
) -> float | None:
    """Parse a required finite number and collect a validation error if needed."""
    raw_value = (row.get(field) or "").strip()
    try:
        value = float(raw_value)
    except ValueError:
        errors.append(f"{label}: {field} must be numeric; found {raw_value!r}.")
        return None
    if not math.isfinite(value):
        errors.append(f"{label}: {field} must be finite.")
        return None
    return value


def safe_divide(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def close_enough(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-8, abs_tol=1e-8)


def validate_ratio(
    row: dict[str, str],
    field: str,
    expected: float | None,
    label: str,
    errors: list[str],
) -> None:
    """Require a finite value when defined and a blank when undefined."""
    raw_value = (row.get(field) or "").strip()
    if expected is None:
        if raw_value:
            errors.append(
                f"{label}: {field} must be blank when its denominator is zero."
            )
        return

    actual = parse_required_number(row, field, label, errors)
    if actual is not None and not close_enough(actual, expected):
        errors.append(
            f"{label}: {field} is {actual:.10f}; expected {expected:.10f}."
        )


def duplicate_keys(rows: list[dict[str, str]]) -> set[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    duplicates: set[tuple[str, str]] = set()
    for row in rows:
        key = make_key(row)
        if key in seen:
            duplicates.add(key)
        seen.add(key)
    return duplicates


def validate_files() -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    try:
        raw_rows, _ = read_csv(RAW_PATH)
        metric_rows, metric_header = read_csv(METRICS_PATH)
        flag_rows, flag_header = read_csv(FLAGS_PATH)
        metadata_rows, metadata_header = read_csv(METADATA_PATH)
    except (FileNotFoundError, csv.Error) as exc:
        return [str(exc)], warnings

    raw_rows = [row for row in raw_rows if row["company_name"] in EXPECTED_COMPANIES]
    metadata_rows = [
        row for row in metadata_rows if row["company_name"] in EXPECTED_COMPANIES
    ]

    if metric_header != METRIC_FIELDS:
        errors.append("Metrics CSV columns do not match the required schema.")
    if flag_header != FLAG_FIELDS:
        errors.append("Comparability flags CSV columns do not match the required schema.")
    if metadata_header != FLAG_FIELDS:
        errors.append("Comparability metadata columns do not match the required schema.")

    for name, rows in [
        ("raw", raw_rows),
        ("metrics", metric_rows),
        ("comparability flags", flag_rows),
    ]:
        if len(rows) != EXPECTED_ROW_COUNT:
            errors.append(
                f"{name} dataset has {len(rows)} rows; expected {EXPECTED_ROW_COUNT}."
            )
        duplicates = duplicate_keys(rows)
        if duplicates:
            errors.append(f"{name} dataset has duplicate keys: {sorted(duplicates)}")

    raw_by_key = {make_key(row): row for row in raw_rows}
    metrics_by_key = {make_key(row): row for row in metric_rows}
    flags_by_key = {make_key(row): row for row in flag_rows}
    metadata_by_key = {make_key(row): row for row in metadata_rows}

    raw_keys = set(raw_by_key)
    if set(metrics_by_key) != raw_keys:
        errors.append("Metrics keys do not exactly match the raw company-year keys.")
    if set(flags_by_key) != raw_keys:
        errors.append("Comparability flag keys do not exactly match the raw keys.")
    if set(metadata_by_key) != raw_keys:
        errors.append("Comparability metadata keys do not exactly match the raw keys.")

    for key in sorted(set(flags_by_key) & set(metadata_by_key)):
        for field in FLAG_FIELDS:
            if flags_by_key[key][field] != metadata_by_key[key][field]:
                errors.append(
                    f"{key[0]} {key[1]}: processed {field} does not match metadata."
                )

    raw_numbers_by_key: dict[tuple[str, str], dict[str, float]] = {}
    for key, row in raw_by_key.items():
        numbers: dict[str, float] = {}
        for field in RAW_NUMERIC_FIELDS:
            value = parse_required_number(
                row, field, f"raw {key[0]} {key[1]}", errors
            )
            if value is not None:
                numbers[field] = value
        if len(numbers) == len(RAW_NUMERIC_FIELDS):
            raw_numbers_by_key[key] = numbers

    eligible_rates_by_company: dict[str, list[float]] = {}
    for key, numbers in raw_numbers_by_key.items():
        metadata = metadata_by_key.get(key)
        if metadata is None:
            continue
        if (
            numbers["pbt"] >= MINIMUM_MEANINGFUL_PBT
            and numbers["income_tax_expense"] > 0
            and metadata["tax_etr_comparability_flag"] == "TRUE"
        ):
            eligible_rates_by_company.setdefault(key[0], []).append(
                numbers["income_tax_expense"] / numbers["pbt"]
            )

    selected_tax_by_company: dict[str, tuple[float, str, int]] = {}
    for company_name in EXPECTED_COMPANIES:
        rates = eligible_rates_by_company.get(company_name, [])
        if len(rates) >= 3 and max(rates) - min(rates) <= 0.10:
            selected_tax_by_company[company_name] = (
                statistics.median(rates),
                "company_normalised_etr",
                len(rates),
            )
        else:
            selected_tax_by_company[company_name] = (
                FALLBACK_TAX_RATE,
                "fallback_proxy",
                len(rates),
            )

    revenue_by_key: dict[tuple[str, str], float] = {}
    for key, row in raw_by_key.items():
        revenue = parse_required_number(
            row, "revenue", f"raw {key[0]} {key[1]}", errors
        )
        if revenue is not None:
            revenue_by_key[key] = revenue

    for key, raw_row in raw_by_key.items():
        if key not in metrics_by_key:
            continue
        metric_row = metrics_by_key[key]
        label = f"{key[0]} {key[1]}"

        numbers = raw_numbers_by_key.get(key)
        if numbers is None:
            continue

        net_debt = numbers["total_debt"] - numbers["cash_and_equivalents"]
        operating_ebit_proxy = numbers["ebitda"] - numbers["depreciation"]
        reported_etr = None
        if numbers["pbt"] >= MINIMUM_MEANINGFUL_PBT:
            reported_etr = numbers["income_tax_expense"] / numbers["pbt"]
        screening_tax_rate, tax_method, eligible_count = (
            selected_tax_by_company[key[0]]
        )
        nopat = operating_ebit_proxy * (1 - screening_tax_rate)
        invested_capital = (
            numbers["total_equity"]
            + numbers["total_debt"]
            - numbers["cash_and_equivalents"]
        )
        operating_working_capital = (
            numbers["trade_receivables"]
            + numbers["inventory"]
            - numbers["trade_payables"]
        )
        fcf_proxy = numbers["operating_cash_flow"] - numbers["capital_expenditure"]

        prior_year = f"FY{int(key[1][2:]) - 1:02d}"
        prior_key = (key[0], prior_year)
        prior_numbers = raw_numbers_by_key.get(prior_key)
        average_invested_capital = None
        receivable_days = None
        working_capital_absorption = None
        receivables_growth_minus_revenue_growth = None
        inventory_growth_minus_revenue_growth = None
        if prior_numbers is not None:
            prior_invested_capital = (
                prior_numbers["total_equity"]
                + prior_numbers["total_debt"]
                - prior_numbers["cash_and_equivalents"]
            )
            average_invested_capital = (
                prior_invested_capital + invested_capital
            ) / 2
            receivable_days = safe_divide(
                (
                    prior_numbers["trade_receivables"]
                    + numbers["trade_receivables"]
                )
                / 2
                * 365,
                numbers["revenue"],
            )
            prior_working_capital = (
                prior_numbers["trade_receivables"]
                + prior_numbers["inventory"]
                - prior_numbers["trade_payables"]
            )
            working_capital_absorption = (
                operating_working_capital - prior_working_capital
            )

        nopat_margin = safe_divide(nopat, numbers["revenue"])
        operating_cash_flow_margin = safe_divide(
            numbers["operating_cash_flow"], numbers["revenue"]
        )
        roic = None
        invested_capital_turnover = None
        if average_invested_capital is not None:
            roic = safe_divide(nopat, average_invested_capital)
            invested_capital_turnover = safe_divide(
                numbers["revenue"], average_invested_capital
            )

        validate_ratio(metric_row, "revenue", numbers["revenue"], label, errors)
        validate_ratio(metric_row, "ebitda", numbers["ebitda"], label, errors)
        validate_ratio(
            metric_row,
            "operating_cash_flow",
            numbers["operating_cash_flow"],
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "operating_ebit_proxy",
            operating_ebit_proxy,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "reported_effective_tax_rate",
            reported_etr,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "screening_tax_rate",
            screening_tax_rate,
            label,
            errors,
        )
        if metric_row["screening_tax_rate_method"] != tax_method:
            errors.append(f"{label}: screening tax-rate method is incorrect.")
        if metric_row["eligible_tax_year_count"] != str(eligible_count):
            errors.append(f"{label}: eligible tax-year count is incorrect.")
        validate_ratio(metric_row, "nopat", nopat, label, errors)
        validate_ratio(metric_row, "nopat_margin", nopat_margin, label, errors)
        validate_ratio(
            metric_row, "invested_capital", invested_capital, label, errors
        )
        validate_ratio(
            metric_row,
            "average_invested_capital",
            average_invested_capital,
            label,
            errors,
        )
        validate_ratio(metric_row, "roic", roic, label, errors)
        validate_ratio(
            metric_row,
            "invested_capital_turnover",
            invested_capital_turnover,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "ebitda_margin",
            safe_divide(numbers["ebitda"], numbers["revenue"]),
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "ebit_margin",
            safe_divide(numbers["ebit"], numbers["revenue"]),
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "pat_margin",
            safe_divide(numbers["pat"], numbers["revenue"]),
            label,
            errors,
        )
        validate_ratio(metric_row, "net_debt", net_debt, label, errors)
        validate_ratio(
            metric_row,
            "net_debt_to_ebitda",
            safe_divide(net_debt, numbers["ebitda"]),
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "operating_working_capital",
            operating_working_capital,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "working_capital_to_revenue",
            safe_divide(operating_working_capital, numbers["revenue"]),
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "operating_cash_flow_margin",
            operating_cash_flow_margin,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "operating_cash_flow_to_ebitda",
            safe_divide(numbers["operating_cash_flow"], numbers["ebitda"]),
            label,
            errors,
        )
        validate_ratio(metric_row, "fcf_proxy", fcf_proxy, label, errors)
        validate_ratio(
            metric_row,
            "fcf_to_ebitda",
            safe_divide(fcf_proxy, numbers["ebitda"]),
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "capex_to_revenue",
            safe_divide(numbers["capital_expenditure"], numbers["revenue"]),
            label,
            errors,
        )
        validate_ratio(
            metric_row, "receivable_days", receivable_days, label, errors
        )
        validate_ratio(
            metric_row,
            "working_capital_absorption",
            working_capital_absorption,
            label,
            errors,
        )

        prior_revenue = revenue_by_key.get((key[0], prior_year))
        expected_growth = None
        if prior_revenue is not None:
            expected_growth = safe_divide(numbers["revenue"], prior_revenue)
            if expected_growth is not None:
                expected_growth -= 1
            if prior_numbers is not None and expected_growth is not None:
                receivables_growth = safe_divide(
                    numbers["trade_receivables"],
                    prior_numbers["trade_receivables"],
                )
                inventory_growth = safe_divide(
                    numbers["inventory"], prior_numbers["inventory"]
                )
                if receivables_growth is not None:
                    receivables_growth_minus_revenue_growth = (
                        receivables_growth - 1 - expected_growth
                    )
                if inventory_growth is not None:
                    inventory_growth_minus_revenue_growth = (
                        inventory_growth - 1 - expected_growth
                    )
        validate_ratio(
            metric_row,
            "receivables_growth_minus_revenue_growth",
            receivables_growth_minus_revenue_growth,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "inventory_growth_minus_revenue_growth",
            inventory_growth_minus_revenue_growth,
            label,
            errors,
        )
        cash_conversion_margin_gap = None
        if operating_cash_flow_margin is not None and nopat_margin is not None:
            cash_conversion_margin_gap = operating_cash_flow_margin - nopat_margin
        validate_ratio(
            metric_row,
            "cash_conversion_margin_gap",
            cash_conversion_margin_gap,
            label,
            errors,
        )
        validate_ratio(
            metric_row,
            "revenue_growth_yoy",
            expected_growth,
            label,
            errors,
        )

        if roic is not None and nopat_margin is not None:
            decomposition = nopat_margin * invested_capital_turnover
            if not close_enough(decomposition, roic):
                errors.append(f"{label}: ROIC decomposition does not reconcile.")

    allowed_flags = {"TRUE", "FALSE", "UNCERTAIN"}
    flag_columns = [
        "exceptional_item_flag",
        "discontinued_operations_flag",
        "segment_mix_flag",
        "accounting_transition_flag",
        "restated_history_flag",
        "tax_etr_comparability_flag",
        "roic_adjustment_review_flag",
    ]
    for key, row in flags_by_key.items():
        label = f"{key[0]} {key[1]}"
        for field in flag_columns:
            if row[field] not in allowed_flags:
                errors.append(
                    f"{label}: {field} must be TRUE, FALSE or UNCERTAIN."
                )
        adjustment = row["ebitda_adjustment_cr"].strip()
        if adjustment:
            errors.append(
                f"{label}: EBITDA adjustment must remain blank until approved."
            )

    return errors, warnings


def print_results(errors: list[str], warnings: list[str]) -> None:
    print(f"Processed metrics validation: {EXPECTED_ROW_COUNT} row(s) expected\n")
    print(f"ERRORS ({len(errors)})" + ("" if errors else " - none found"))
    for message in errors:
        print(f"  - {message}")
    print(f"\nWARNINGS ({len(warnings)})" + ("" if warnings else " - none found"))
    for message in warnings:
        print(f"  - {message}")
    print()
    if errors:
        print("RESULT: FAILED - fix the processed data problems above.")
    else:
        print("RESULT: PASSED - processed metrics reconcile to the raw dataset.")


def main() -> int:
    errors, warnings = validate_files()
    print_results(errors, warnings)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
