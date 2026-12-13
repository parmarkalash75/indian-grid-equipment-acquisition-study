"""Run the complete metric reconciliation against the scalable outputs."""

from pathlib import Path

import validate_pilot_metrics as validator


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    raw_rows, _ = validator.read_csv(
        PROJECT_ROOT / "data/processed/company_financials.csv"
    )
    validator.METRICS_PATH = (
        PROJECT_ROOT / "data/processed/company_financial_metrics.csv"
    )
    validator.FLAGS_PATH = (
        PROJECT_ROOT / "data/processed/company_comparability_flags.csv"
    )
    validator.EXPECTED_COMPANIES = {row["company_name"] for row in raw_rows}
    validator.EXPECTED_ROW_COUNT = len(raw_rows)

    errors, warnings = validator.validate_files()
    validator.print_results(errors, warnings)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
