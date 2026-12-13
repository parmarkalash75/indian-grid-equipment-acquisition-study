"""Validate the scalable company summary, including permitted history gaps."""

import csv
import math
from pathlib import Path

from build_pilot_company_summary import AVERAGE_YEARS, REQUIRED_YEARS, SUMMARY_FIELDNAMES


PROJECT_ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = PROJECT_ROOT / "data/processed/company_financial_metrics.csv"
SUMMARY_PATH = PROJECT_ROOT / "data/processed/company_summary.csv"


def read_rows(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        return list(reader), reader.fieldnames or []


def number(row: dict[str, str], field: str) -> float:
    value = float(row[field])
    if not math.isfinite(value):
        raise ValueError(f"{field} is not finite")
    return value


def close(actual: str, expected: float | None) -> bool:
    if expected is None:
        return actual.strip() == ""
    try:
        return math.isclose(float(actual), expected, rel_tol=1e-8, abs_tol=1e-8)
    except ValueError:
        return False


def main() -> int:
    metrics, _ = read_rows(METRICS_PATH)
    summaries, header = read_rows(SUMMARY_PATH)
    errors: list[str] = []
    if header != SUMMARY_FIELDNAMES:
        errors.append("Summary schema does not match the required schema.")

    by_company: dict[str, dict[str, dict[str, str]]] = {}
    for row in metrics:
        by_company.setdefault(row["company_name"], {})[row["financial_year"]] = row
    summary_by_company = {row["company_name"]: row for row in summaries}
    if len(summaries) != len(summary_by_company):
        errors.append("Summary contains duplicate company rows.")
    if set(summary_by_company) != set(by_company):
        errors.append("Summary company coverage does not match annual metrics.")

    for company, years in by_company.items():
        row = summary_by_company.get(company)
        if row is None or "FY26" not in years:
            errors.append(f"{company}: missing summary or FY26 metrics.")
            continue
        fy26 = years["FY26"]
        three = [years[y] for y in AVERAGE_YEARS if y in years]
        five = [years[y] for y in REQUIRED_YEARS if y in years]
        fy22 = years.get("FY22")
        expected = {
            "latest_revenue": number(fy26, "revenue"),
            "revenue_cagr_fy22_fy26": (
                (number(fy26, "revenue") / number(fy22, "revenue")) ** 0.25 - 1
                if fy22 else None
            ),
            "latest_ebitda_margin": number(fy26, "ebitda_margin"),
            "avg_ebitda_margin_3y": (
                sum(number(r, "ebitda_margin") for r in three) / 3
                if len(three) == 3 else None
            ),
            "ebitda_margin_change_fy22_fy26": (
                number(fy26, "ebitda_margin") - number(fy22, "ebitda_margin")
                if fy22 else None
            ),
            "latest_pat_margin": number(fy26, "pat_margin"),
            "latest_net_debt_to_ebitda": number(fy26, "net_debt_to_ebitda"),
            "latest_working_capital_to_revenue": number(fy26, "working_capital_to_revenue"),
            "avg_working_capital_to_revenue_3y": (
                sum(number(r, "working_capital_to_revenue") for r in three) / 3
                if len(three) == 3 else None
            ),
            "avg_fcf_to_ebitda_3y": (
                sum(number(r, "fcf_to_ebitda") for r in three) / 3
                if len(three) == 3 else None
            ),
            "latest_fcf_proxy": number(fy26, "fcf_proxy"),
            "cumulative_fcf_proxy_5y": (
                sum(number(r, "fcf_proxy") for r in five)
                if len(five) == 5 else None
            ),
            "available_history_year_count": float(len(years)),
            "aggregate_operating_cash_flow_to_ebitda": (
                sum(number(r, "operating_cash_flow") for r in years.values())
                / sum(number(r, "ebitda") for r in years.values())
            ),
            "aggregate_fcf_to_ebitda": (
                sum(number(r, "fcf_proxy") for r in years.values())
                / sum(number(r, "ebitda") for r in years.values())
            ),
            "latest_roic": number(fy26, "roic"),
            "avg_roic_3y": (
                sum(number(r, "roic") for r in three) / 3
                if len(three) == 3 and all(r["roic"].strip() for r in three)
                else None
            ),
            "latest_nopat_margin": number(fy26, "nopat_margin"),
            "latest_invested_capital_turnover": number(
                fy26, "invested_capital_turnover"
            ),
            "latest_capex_to_revenue": number(fy26, "capex_to_revenue"),
            "avg_operating_cash_flow_to_ebitda_3y": (
                sum(number(r, "operating_cash_flow_to_ebitda") for r in three)
                / 3
                if len(three) == 3 else None
            ),
        }
        for field, expected_value in expected.items():
            if not close(row[field], expected_value):
                errors.append(f"{company}: {field} does not reconcile.")

    print("Scalable company summary validation")
    print(f"Annual metric rows: {len(metrics)}")
    print(f"Company summary rows: {len(summaries)}")
    print(f"ERRORS ({len(errors)})" + ("" if errors else " - none found"))
    for error in errors:
        print(f"  - {error}")
    if errors:
        print("RESULT: FAILED - fix the summary mismatches above.")
    else:
        print("RESULT: PASSED - summary formulas and blanks reconcile.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
