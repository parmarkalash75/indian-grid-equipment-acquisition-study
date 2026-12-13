"""Build the scalable one-row-per-company screening summary."""

from pathlib import Path

import build_pilot_company_summary as summary


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    summary.ANNUAL_METRICS_PATH = (
        PROJECT_ROOT / "data/processed/company_financial_metrics.csv"
    )
    summary.SUMMARY_PATH = PROJECT_ROOT / "data/processed/company_summary.csv"
    annual_rows = summary.read_annual_metrics()
    summary_rows = summary.build_company_summary_rows(
        annual_rows, allow_incomplete=True
    )
    summary.write_summary(summary_rows)

    print("Scalable company summary built successfully.")
    print(f"  Annual metric rows read: {len(annual_rows)}")
    print(f"  Company summary rows written: {len(summary_rows)}")
    print(f"  Summary output: {summary.SUMMARY_PATH}")


if __name__ == "__main__":
    main()
