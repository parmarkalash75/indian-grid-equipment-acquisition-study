"""Independent checks for financial screening outputs and approved population."""
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def close(actual, expected, label, tolerance=1e-8):
    if not math.isfinite(actual) or not math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance):
        raise AssertionError(f"{label}: {actual} != {expected}")


def main():
    baseline = rows("data/processed/financial_screening_baseline.csv")
    scenarios = rows("data/processed/financial_screening_scenarios.csv")
    analytical = {r["company_name"] for r in rows("data/analytical_universe.csv")}
    pool = {r["company_name"] for r in rows("data/acquisition_pool.csv")}
    exclusions = {r["company_name"] for r in rows("data/raw/financials/screening_exclusions.csv")}
    names = {r["company_name"] for r in baseline}
    assert len(baseline) == len(names) == 26
    assert names == analytical - exclusions and len(exclusions) == 3
    assert len(pool) == 16 and pool <= names
    source = {(r["company_name"], r["financial_year"]): r
              for r in rows("data/processed/company_financials.csv")}
    annual = {(r["company_name"], r["financial_year"]): r
              for r in rows("data/processed/company_financial_metrics.csv")}
    metadata = {(r["company_name"], r["financial_year"]): r
                for r in rows("data/raw/financials/comparability_metadata.csv")}
    assert set(source) == set(annual) == set(metadata)
    from build_financial_screens import A, B, BASE, LOWER, SCENARIOS
    for screen, fields in (("a", A), ("b", B)):
        assert sum(BASE[screen.upper()]) == 100
        rank_key = f"screen_{screen}_rank"
        score_key = f"screen_{screen}_score"
        pool_key = f"screen_{screen}_pool_rank"
        assert {int(r[rank_key]) for r in baseline} == set(range(1, 27))
        assert {int(r[pool_key]) for r in baseline if r["company_name"] in pool} == set(range(1, 17))
        ordered = sorted(baseline, key=lambda r: (-float(r[score_key]), r["company_name"].casefold()))
        assert [r["company_name"] for r in ordered] == [r["company_name"] for r in sorted(baseline, key=lambda r: int(r[rank_key]))]
        for r in baseline:
            assert (r[pool_key] != "") == (r["company_name"] in pool)
            close(float(r[score_key]),
                  sum(float(r[f"screen_{screen}_{field}_percentile"]) * weight / 100
                      for field, weight in zip(fields, BASE[screen.upper()])),
                  r["company_name"] + " composite")
            assert 0 <= float(r[score_key]) <= 100
            for field in fields:
                p = float(r[f"screen_{screen}_{field}_percentile"])
                assert math.isfinite(p) and 0 <= p <= 100
                assert math.isfinite(float(r[field]))
            for left in baseline:
                for field in fields:
                    a, b = float(r[field]), float(left[field])
                    pa = float(r[f"screen_{screen}_{field}_percentile"])
                    pb = float(left[f"screen_{screen}_{field}_percentile"])
                    if a == b:
                        close(pa, pb, field + " tie")
                    elif (a < b and field not in LOWER) or (a > b and field in LOWER):
                        assert pa < pb, f"{field} directionality"
    for r in baseline:
        name = r["company_name"]
        raw = [source[name, y] for y in ("FY24", "FY25", "FY26")]
        met = [annual[name, y] for y in ("FY24", "FY25", "FY26")]
        revenue = [float(x["revenue"]) for x in raw]
        ebitda = [float(x["ebitda"]) for x in raw]
        margins = [e / v for e, v in zip(ebitda, revenue)]
        total_ebitda = sum(ebitda)
        expected = {
            "growth_24_26": (revenue[2] / revenue[0]) ** 0.5 - 1,
            "margin_26": margins[2],
            "margin_range_3y": max(margins) - min(margins),
            "net_debt_ebitda_26": (float(raw[2]["total_debt"]) - float(raw[2]["cash_and_equivalents"])) / ebitda[2],
            "avg_roic_3y": sum(float(x["roic"]) for x in met) / 3,
            "ocf_ebitda_3y": sum(float(x["operating_cash_flow"]) for x in raw) / total_ebitda,
            "fcf_ebitda_3y": sum(float(x["operating_cash_flow"]) - float(x["capital_expenditure"]) for x in raw) / total_ebitda,
            "avg_working_capital_revenue_3y": sum(
                (float(x["trade_receivables"]) + float(x["inventory"]) - float(x["trade_payables"])) / float(x["revenue"])
                for x in raw) / 3,
        }
        for field, answer in expected.items():
            close(float(r[field]), answer, name + " " + field)
        assert int(r["rank_displacement"]) == int(r["screen_a_rank"]) - int(r["screen_b_rank"])
    groups = defaultdict(list)
    for r in scenarios:
        groups[r["scenario"]].append(r)
    assert set(groups) == {x[0] for x in SCENARIOS}
    assert len(scenarios) == 258
    for label, screen, weights, omitted, floor in SCENARIOS:
        assert sum(weights) == 100 and all(w >= 0 for w in weights)
        subset = groups[label]
        expected_names = names - ({omitted} if omitted else set())
        assert {r["company_name"] for r in subset} == expected_names
        assert len(subset) == len(expected_names) == len({r["company_name"] for r in subset})
        assert {int(r["rank"]) for r in subset} == set(range(1, len(subset)+1))
        assert {int(r["pool_rank"]) for r in subset if r["pool_rank"]} == set(range(1, len(pool - ({omitted} if omitted else set()))+1))
        assert all(r["screen"] == screen for r in subset)
        for row in subset:
            assert math.isfinite(float(row["score"])) and 0 <= float(row["score"]) <= 100
            base = next(x for x in baseline if x["company_name"] == row["company_name"])
            assert int(row["baseline_rank"]) == int(base[f"screen_{screen.lower()}_rank"])
            assert int(row["rank_change_from_baseline"]) == int(row["baseline_rank"]) - int(row["rank"])
    print(f"Screen validation PASSED: {len(baseline)} eligible companies; {len(pool)} pool members; {len(scenarios)} scenario rows.")
    print("Source formulas, population, ties, directions, ranks, scores, scenarios and finite values reconciled.")


if __name__ == "__main__":
    main()
