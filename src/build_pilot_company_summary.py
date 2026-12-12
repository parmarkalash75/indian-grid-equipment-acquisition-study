"""Build a one-row-per-company screening summary from annual pilot metrics."""

import csv
from pathlib import Path

from financial_schema import financial_year_number


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ANNUAL_METRICS_PATH = PROJECT_ROOT / "data/processed/pilot_financial_metrics.csv"
SUMMARY_PATH = PROJECT_ROOT / "data/processed/pilot_company_summary.csv"

REQUIRED_YEARS = ["FY22", "FY23", "FY24", "FY25", "FY26"]
AVERAGE_YEARS = ["FY24", "FY25", "FY26"]

SUMMARY_FIELDNAMES = [
    "company_name",
    "latest_revenue",
    "revenue_cagr_fy22_fy26",
    "latest_ebitda_margin",
    "avg_ebitda_margin_3y",
    "ebitda_margin_change_fy22_fy26",
    "latest_pat_margin",
    "latest_net_debt_to_ebitda",
    "latest_working_capital_to_revenue",
    "avg_working_capital_to_revenue_3y",
    "avg_fcf_to_ebitda_3y",
    "latest_fcf_proxy",
    "cumulative_fcf_proxy_5y",
    "available_history_year_count",
    "aggregate_operating_cash_flow_to_ebitda",
    "aggregate_fcf_to_ebitda",
    "latest_roic",
    "avg_roic_3y",
    "latest_nopat_margin",
    "latest_invested_capital_turnover",
    "latest_capex_to_revenue",
    "avg_operating_cash_flow_to_ebitda_3y",
]

REQUIRED_METRIC_FIELDS = {
    "company_name",
    "financial_year",
    "revenue",
    "ebitda",
    "operating_cash_flow",
    "ebitda_margin",
    "pat_margin",
    "net_debt_to_ebitda",
    "working_capital_to_revenue",
    "fcf_proxy",
    "fcf_to_ebitda",
    "roic",
    "nopat_margin",
    "invested_capital_turnover",
    "capex_to_revenue",
    "operating_cash_flow_to_ebitda",
}


def read_annual_metrics() -> list[dict[str, str]]:
    """Read the annual processed metrics and check the required columns."""
    if not ANNUAL_METRICS_PATH.exists():
        raise FileNotFoundError(
            f"Annual metrics dataset not found: {ANNUAL_METRICS_PATH}"
        )

    with ANNUAL_METRICS_PATH.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)
        fieldnames = set(reader.fieldnames or [])

    missing_fields = sorted(REQUIRED_METRIC_FIELDS - fieldnames)
    if missing_fields:
        raise ValueError(f"Annual metrics are missing columns: {missing_fields}")

    keys = [(row["company_name"], row["financial_year"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Annual metrics contain duplicate company-year keys.")

    return rows


def group_rows_by_company(
    rows: list[dict[str, str]],
) -> dict[str, list[dict[str, str]]]:
    """Group annual rows by company and sort each group chronologically."""
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row["company_name"], []).append(row)

    for company_rows in grouped.values():
        company_rows.sort(key=lambda row: financial_year_number(row["financial_year"]))

    return grouped


def parse_number(row: dict[str, str], field: str) -> float:
    """Parse one required metric value and reject blanks."""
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


def arithmetic_mean(values: list[float]) -> float:
    """Calculate the ordinary arithmetic mean of a non-empty list."""
    if not values:
        raise ValueError("Cannot calculate an average without observations.")
    return sum(values) / len(values)


def calculate_cagr(start_value: float, end_value: float, periods: int) -> float:
    """Calculate CAGR using the specified number of compounding periods."""
    if start_value <= 0:
        raise ValueError("CAGR requires a positive starting revenue.")
    return (end_value / start_value) ** (1 / periods) - 1


def format_number(value: float | None) -> str:
    """Write stable numeric text with enough precision for reconciliation."""
    if value is None:
        return ""
    formatted = f"{value:.10f}".rstrip("0").rstrip(".")
    return "0" if formatted == "-0" else formatted


def build_company_summary_rows(
    annual_rows: list[dict[str, str]],
    allow_incomplete: bool = False,
) -> list[dict[str, str]]:
    """Calculate the requested screening summary for each company."""
    grouped_rows = group_rows_by_company(annual_rows)
    summary_rows: list[dict[str, str]] = []

    for company_name in sorted(grouped_rows):
        company_rows = grouped_rows[company_name]
        rows_by_year = {row["financial_year"]: row for row in company_rows}
        missing_years = [year for year in REQUIRED_YEARS if year not in rows_by_year]
        if missing_years and not allow_incomplete:
            raise ValueError(f"{company_name} is missing years: {missing_years}")

        first_row = rows_by_year.get("FY22")
        latest_row = rows_by_year.get("FY26")
        three_year_rows = [
            rows_by_year[year] for year in AVERAGE_YEARS if year in rows_by_year
        ]
        five_year_rows = [
            rows_by_year[year] for year in REQUIRED_YEARS if year in rows_by_year
        ]
        if latest_row is None:
            raise ValueError(f"{company_name} is missing FY26 latest-year metrics.")

        latest_revenue = parse_number(latest_row, "revenue")
        revenue_cagr = (
            calculate_cagr(
                parse_number(first_row, "revenue"), latest_revenue, periods=4
            )
            if first_row is not None
            else None
        )
        latest_ebitda_margin = parse_number(latest_row, "ebitda_margin")
        complete_three_years = len(three_year_rows) == len(AVERAGE_YEARS)
        complete_five_years = len(five_year_rows) == len(REQUIRED_YEARS)
        avg_ebitda_margin_3y = (
            arithmetic_mean(
                [parse_number(row, "ebitda_margin") for row in three_year_rows]
            )
            if complete_three_years
            else None
        )
        ebitda_margin_change = (
            latest_ebitda_margin - parse_number(first_row, "ebitda_margin")
            if first_row is not None
            else None
        )
        avg_working_capital_3y = (
            arithmetic_mean(
                [
                    parse_number(row, "working_capital_to_revenue")
                    for row in three_year_rows
                ]
            )
            if complete_three_years
            else None
        )
        avg_fcf_to_ebitda_3y = (
            arithmetic_mean(
                [parse_number(row, "fcf_to_ebitda") for row in three_year_rows]
            )
            if complete_three_years
            else None
        )
        cumulative_fcf_proxy_5y = (
            sum(parse_number(row, "fcf_proxy") for row in five_year_rows)
            if complete_five_years
            else None
        )
        aggregate_ebitda = sum(
            parse_number(row, "ebitda") for row in company_rows
        )
        aggregate_operating_cash_flow = sum(
            parse_number(row, "operating_cash_flow") for row in company_rows
        )
        aggregate_fcf_proxy = sum(
            parse_number(row, "fcf_proxy") for row in company_rows
        )
        aggregate_ocf_to_ebitda = (
            aggregate_operating_cash_flow / aggregate_ebitda
            if aggregate_ebitda != 0
            else None
        )
        aggregate_fcf_to_ebitda = (
            aggregate_fcf_proxy / aggregate_ebitda
            if aggregate_ebitda != 0
            else None
        )
        avg_roic_3y = (
            arithmetic_mean([parse_number(row, "roic") for row in three_year_rows])
            if complete_three_years
            and all(row["roic"].strip() for row in three_year_rows)
            else None
        )
        avg_cash_conversion_3y = (
            arithmetic_mean(
                [
                    parse_number(row, "operating_cash_flow_to_ebitda")
                    for row in three_year_rows
                ]
            )
            if complete_three_years
            else None
        )

        summary_rows.append(
            {
                "company_name": company_name,
                "latest_revenue": format_number(latest_revenue),
                "revenue_cagr_fy22_fy26": format_number(revenue_cagr),
                "latest_ebitda_margin": format_number(latest_ebitda_margin),
                "avg_ebitda_margin_3y": format_number(avg_ebitda_margin_3y),
                "ebitda_margin_change_fy22_fy26": format_number(
                    ebitda_margin_change
                ),
                "latest_pat_margin": format_number(
                    parse_number(latest_row, "pat_margin")
                ),
                "latest_net_debt_to_ebitda": format_number(
                    parse_number(latest_row, "net_debt_to_ebitda")
                ),
                "latest_working_capital_to_revenue": format_number(
                    parse_number(latest_row, "working_capital_to_revenue")
                ),
                "avg_working_capital_to_revenue_3y": format_number(
                    avg_working_capital_3y
                ),
                "avg_fcf_to_ebitda_3y": format_number(avg_fcf_to_ebitda_3y),
                "latest_fcf_proxy": format_number(
                    parse_number(latest_row, "fcf_proxy")
                ),
                "cumulative_fcf_proxy_5y": format_number(
                    cumulative_fcf_proxy_5y
                ),
                "available_history_year_count": str(len(company_rows)),
                "aggregate_operating_cash_flow_to_ebitda": format_number(
                    aggregate_ocf_to_ebitda
                ),
                "aggregate_fcf_to_ebitda": format_number(
                    aggregate_fcf_to_ebitda
                ),
                "latest_roic": format_number(parse_number(latest_row, "roic")),
                "avg_roic_3y": format_number(avg_roic_3y),
                "latest_nopat_margin": format_number(
                    parse_number(latest_row, "nopat_margin")
                ),
                "latest_invested_capital_turnover": format_number(
                    parse_number(latest_row, "invested_capital_turnover")
                ),
                "latest_capex_to_revenue": format_number(
                    parse_number(latest_row, "capex_to_revenue")
                ),
                "avg_operating_cash_flow_to_ebitda_3y": format_number(
                    avg_cash_conversion_3y
                ),
            }
        )

    return summary_rows


def write_summary(rows: list[dict[str, str]]) -> None:
    """Write the company summary with stable column order and line endings."""
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SUMMARY_PATH.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=SUMMARY_FIELDNAMES,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    annual_rows = read_annual_metrics()
    summary_rows = build_company_summary_rows(annual_rows)
    write_summary(summary_rows)

    print("Pilot company summary built successfully.")
    print(f"  Annual metric rows read: {len(annual_rows)}")
    print(f"  Company summary rows written: {len(summary_rows)}")
    print(f"  Summary output: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
