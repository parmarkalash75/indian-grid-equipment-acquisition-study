"""Build deterministic metrics and explicit pilot comparability flags.

The scalable financial master is read-only input. This script writes separate
processed files so source-backed figures are never overwritten by calculations
or flags.
"""

import csv
from pathlib import Path
import statistics

from comparability_metadata import (
    COMPARABILITY_FIELDNAMES,
    metadata_by_key,
    read_comparability_metadata,
)
from financial_schema import read_financial_csv, reject_duplicate_keys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = PROJECT_ROOT / "data/processed/company_financials.csv"
COMPARABILITY_PATH = (
    PROJECT_ROOT / "data/raw/financials/comparability_metadata.csv"
)
PROCESSED_DIR = PROJECT_ROOT / "data/processed"
METRICS_PATH = PROCESSED_DIR / "pilot_financial_metrics.csv"
FLAGS_PATH = PROCESSED_DIR / "pilot_comparability_flags.csv"
COMPANY_METRICS_PATH = PROCESSED_DIR / "company_financial_metrics.csv"
COMPANY_FLAGS_PATH = PROCESSED_DIR / "company_comparability_flags.csv"

PILOT_COMPANIES = {
    "Bharat Bijlee Ltd",
    "Dynamic Cables Ltd",
    "Genus Power Infrastructures Ltd",
    "Shilchar Technologies Ltd",
    "Yash Highvoltage Ltd",
}

METRIC_FIELDNAMES = [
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

FLAG_FIELDNAMES = COMPARABILITY_FIELDNAMES

NUMERIC_INPUT_FIELDS = [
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
MINIMUM_ELIGIBLE_TAX_YEARS = 3
MAXIMUM_ETR_RANGE = 0.10


def read_raw_rows() -> list[dict[str, str]]:
    """Read the validated scalable master without changing it."""
    rows = read_financial_csv(MASTER_PATH)
    reject_duplicate_keys(rows, label="financial master")
    return rows


def parse_number(row: dict[str, str], field: str) -> float:
    """Convert one required raw value to a float with a useful error message."""
    raw_value = row[field].strip()
    if not raw_value:
        raise ValueError(
            f"Missing {field} for {row['company_name']} {row['financial_year']}."
        )
    try:
        return float(raw_value)
    except ValueError as exc:
        raise ValueError(
            f"Invalid {field} for {row['company_name']} "
            f"{row['financial_year']}: {raw_value!r}"
        ) from exc


def safe_divide(numerator: float, denominator: float) -> float | None:
    """Return a ratio, or None when the denominator is zero."""
    if denominator == 0:
        return None
    return numerator / denominator


def format_number(value: float | None) -> str:
    """Write reproducible numeric text while keeping undefined values blank."""
    if value is None:
        return ""
    formatted = f"{value:.10f}".rstrip("0").rstrip(".")
    return "0" if formatted == "-0" else formatted


def previous_financial_year(financial_year: str) -> str:
    """Return the preceding FY label, for example FY25 for FY26."""
    if len(financial_year) != 4 or not financial_year.startswith("FY"):
        raise ValueError(f"Unexpected financial year format: {financial_year!r}")
    return f"FY{int(financial_year[2:]) - 1:02d}"


def select_screening_tax_rates(
    raw_rows: list[dict[str, str]],
    metadata_rows: list[dict[str, str]],
) -> dict[str, tuple[float, str, int]]:
    """Select one approved broad-screening tax rate for each company."""
    metadata_index = metadata_by_key(metadata_rows)
    eligible_rates: dict[str, list[float]] = {}

    for row in raw_rows:
        company_name = row["company_name"]
        pbt = parse_number(row, "pbt")
        tax_expense = parse_number(row, "income_tax_expense")
        metadata = metadata_index[(company_name, row["financial_year"])]
        if (
            pbt >= MINIMUM_MEANINGFUL_PBT
            and tax_expense > 0
            and metadata["tax_etr_comparability_flag"] == "TRUE"
        ):
            eligible_rates.setdefault(company_name, []).append(tax_expense / pbt)

    selected: dict[str, tuple[float, str, int]] = {}
    companies = {row["company_name"] for row in raw_rows}
    for company_name in companies:
        rates = eligible_rates.get(company_name, [])
        has_enough_years = len(rates) >= MINIMUM_ELIGIBLE_TAX_YEARS
        range_is_stable = bool(rates) and max(rates) - min(rates) <= MAXIMUM_ETR_RANGE
        if has_enough_years and range_is_stable:
            selected[company_name] = (
                statistics.median(rates),
                "company_normalised_etr",
                len(rates),
            )
        else:
            selected[company_name] = (
                FALLBACK_TAX_RATE,
                "fallback_proxy",
                len(rates),
            )
    return selected


def build_metric_rows(
    raw_rows: list[dict[str, str]],
    metadata_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Calculate the deterministic annual metrics."""
    revenue_by_key = {
        (row["company_name"], row["financial_year"]): parse_number(row, "revenue")
        for row in raw_rows
    }
    raw_values_by_key = {
        (row["company_name"], row["financial_year"]): {
            field: parse_number(row, field) for field in NUMERIC_INPUT_FIELDS
        }
        for row in raw_rows
    }
    tax_rate_by_company = select_screening_tax_rates(raw_rows, metadata_rows)
    metric_rows: list[dict[str, str]] = []

    for row in raw_rows:
        key = (row["company_name"], row["financial_year"])
        values = raw_values_by_key[key]

        net_debt = values["total_debt"] - values["cash_and_equivalents"]
        operating_ebit_proxy = values["ebitda"] - values["depreciation"]
        screening_tax_rate, tax_method, eligible_tax_year_count = (
            tax_rate_by_company[row["company_name"]]
        )
        reported_effective_tax_rate = None
        if values["pbt"] >= MINIMUM_MEANINGFUL_PBT:
            reported_effective_tax_rate = (
                values["income_tax_expense"] / values["pbt"]
            )
        nopat = operating_ebit_proxy * (1 - screening_tax_rate)
        invested_capital = (
            values["total_equity"]
            + values["total_debt"]
            - values["cash_and_equivalents"]
        )
        operating_working_capital = (
            values["trade_receivables"]
            + values["inventory"]
            - values["trade_payables"]
        )
        fcf_proxy = values["operating_cash_flow"] - values["capital_expenditure"]

        prior_key = (
            row["company_name"],
            previous_financial_year(row["financial_year"]),
        )
        prior_revenue = revenue_by_key.get(prior_key)
        prior_values = raw_values_by_key.get(prior_key)
        average_invested_capital = None
        receivable_days = None
        working_capital_absorption = None
        receivables_growth_minus_revenue_growth = None
        inventory_growth_minus_revenue_growth = None
        if prior_values is not None:
            prior_invested_capital = (
                prior_values["total_equity"]
                + prior_values["total_debt"]
                - prior_values["cash_and_equivalents"]
            )
            average_invested_capital = (
                prior_invested_capital + invested_capital
            ) / 2
            receivable_days = safe_divide(
                (prior_values["trade_receivables"] + values["trade_receivables"])
                / 2
                * 365,
                values["revenue"],
            )
            prior_operating_working_capital = (
                prior_values["trade_receivables"]
                + prior_values["inventory"]
                - prior_values["trade_payables"]
            )
            working_capital_absorption = (
                operating_working_capital - prior_operating_working_capital
            )
        revenue_growth_yoy = None
        if prior_revenue is not None:
            revenue_growth_yoy = safe_divide(values["revenue"], prior_revenue)
            if revenue_growth_yoy is not None:
                revenue_growth_yoy -= 1
            receivables_growth = safe_divide(
                values["trade_receivables"], prior_values["trade_receivables"]
            )
            inventory_growth = safe_divide(
                values["inventory"], prior_values["inventory"]
            )
            if receivables_growth is not None and revenue_growth_yoy is not None:
                receivables_growth_minus_revenue_growth = (
                    receivables_growth - 1 - revenue_growth_yoy
                )
            if inventory_growth is not None and revenue_growth_yoy is not None:
                inventory_growth_minus_revenue_growth = (
                    inventory_growth - 1 - revenue_growth_yoy
                )

        nopat_margin = safe_divide(nopat, values["revenue"])
        operating_cash_flow_margin = safe_divide(
            values["operating_cash_flow"], values["revenue"]
        )
        roic = None
        invested_capital_turnover = None
        if average_invested_capital is not None:
            roic = safe_divide(nopat, average_invested_capital)
            invested_capital_turnover = safe_divide(
                values["revenue"], average_invested_capital
            )
        cash_conversion_margin_gap = None
        if operating_cash_flow_margin is not None and nopat_margin is not None:
            cash_conversion_margin_gap = operating_cash_flow_margin - nopat_margin

        metric_rows.append(
            {
                "company_name": row["company_name"],
                "financial_year": row["financial_year"],
                "revenue": format_number(values["revenue"]),
                "ebitda": format_number(values["ebitda"]),
                "operating_cash_flow": format_number(
                    values["operating_cash_flow"]
                ),
                "operating_ebit_proxy": format_number(operating_ebit_proxy),
                "reported_effective_tax_rate": format_number(
                    reported_effective_tax_rate
                ),
                "screening_tax_rate": format_number(screening_tax_rate),
                "screening_tax_rate_method": tax_method,
                "eligible_tax_year_count": str(eligible_tax_year_count),
                "nopat": format_number(nopat),
                "nopat_margin": format_number(nopat_margin),
                "invested_capital": format_number(invested_capital),
                "average_invested_capital": format_number(
                    average_invested_capital
                ),
                "roic": format_number(roic),
                "invested_capital_turnover": format_number(
                    invested_capital_turnover
                ),
                "ebitda_margin": format_number(
                    safe_divide(values["ebitda"], values["revenue"])
                ),
                "ebit_margin": format_number(
                    safe_divide(values["ebit"], values["revenue"])
                ),
                "pat_margin": format_number(
                    safe_divide(values["pat"], values["revenue"])
                ),
                "net_debt": format_number(net_debt),
                "net_debt_to_ebitda": format_number(
                    safe_divide(net_debt, values["ebitda"])
                ),
                "operating_working_capital": format_number(
                    operating_working_capital
                ),
                "working_capital_to_revenue": format_number(
                    safe_divide(operating_working_capital, values["revenue"])
                ),
                "operating_cash_flow_margin": format_number(
                    operating_cash_flow_margin
                ),
                "operating_cash_flow_to_ebitda": format_number(
                    safe_divide(values["operating_cash_flow"], values["ebitda"])
                ),
                "fcf_proxy": format_number(fcf_proxy),
                "fcf_to_ebitda": format_number(
                    safe_divide(fcf_proxy, values["ebitda"])
                ),
                "capex_to_revenue": format_number(
                    safe_divide(values["capital_expenditure"], values["revenue"])
                ),
                "receivable_days": format_number(receivable_days),
                "working_capital_absorption": format_number(
                    working_capital_absorption
                ),
                "receivables_growth_minus_revenue_growth": format_number(
                    receivables_growth_minus_revenue_growth
                ),
                "inventory_growth_minus_revenue_growth": format_number(
                    inventory_growth_minus_revenue_growth
                ),
                "cash_conversion_margin_gap": format_number(
                    cash_conversion_margin_gap
                ),
                "revenue_growth_yoy": format_number(revenue_growth_yoy),
            }
        )

    return metric_rows


def build_comparability_rows(
    raw_rows: list[dict[str, str]],
    metadata_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Align explicit metadata to the financial master company-year keys."""
    raw_keys = {
        (row["company_name"], row["financial_year"]) for row in raw_rows
    }
    metadata_index = metadata_by_key(metadata_rows)
    metadata_keys = set(metadata_index)

    if metadata_keys != raw_keys:
        missing = sorted(raw_keys - metadata_keys)
        unexpected = sorted(metadata_keys - raw_keys)
        raise ValueError(
            f"Comparability metadata key mismatch. Missing: {missing}; "
            f"unexpected: {unexpected}."
        )

    return [
        metadata_index[(row["company_name"], row["financial_year"])]
        for row in raw_rows
    ]


def write_csv(
    path: Path, fieldnames: list[str], rows: list[dict[str, str]]
) -> None:
    """Write one processed CSV with stable LF line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=fieldnames,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    raw_rows = read_raw_rows()
    metadata_rows = read_comparability_metadata(COMPARABILITY_PATH)
    metric_rows = build_metric_rows(raw_rows, metadata_rows)
    flag_rows = build_comparability_rows(raw_rows, metadata_rows)

    pilot_metric_rows = [
        row for row in metric_rows if row["company_name"] in PILOT_COMPANIES
    ]
    pilot_flag_rows = [
        row for row in flag_rows if row["company_name"] in PILOT_COMPANIES
    ]

    write_csv(COMPANY_METRICS_PATH, METRIC_FIELDNAMES, metric_rows)
    write_csv(COMPANY_FLAGS_PATH, FLAG_FIELDNAMES, flag_rows)
    write_csv(METRICS_PATH, METRIC_FIELDNAMES, pilot_metric_rows)
    write_csv(FLAGS_PATH, FLAG_FIELDNAMES, pilot_flag_rows)

    print("Scalable and pilot-control processed datasets built successfully.")
    print(f"  Master rows read: {len(raw_rows)}")
    print(f"  Scalable metric rows written: {len(metric_rows)}")
    print(f"  Scalable flag rows written: {len(flag_rows)}")
    print(f"  Pilot metric rows written: {len(pilot_metric_rows)}")
    print(f"  Pilot flag rows written: {len(pilot_flag_rows)}")


if __name__ == "__main__":
    main()
