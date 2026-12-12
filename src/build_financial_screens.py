"""Approved, reproducible percentile screens and separate diagnostics."""
import csv
from decimal import Decimal, getcontext
from pathlib import Path

getcontext().prec = 28
ROOT = Path(__file__).resolve().parents[1]
YEARS = ("FY24", "FY25", "FY26")
A = ("growth_24_26", "margin_26", "margin_range_3y", "net_debt_ebitda_26")
B = ("avg_roic_3y", "ocf_ebitda_3y", "fcf_ebitda_3y", "avg_working_capital_revenue_3y")
LOWER = {"margin_range_3y", "net_debt_ebitda_26", "avg_working_capital_revenue_3y"}
BASE = {"A": (30, 30, 20, 20), "B": (35, 20, 25, 20)}
SCENARIOS = (
    ("A_equal", "A", (25, 25, 25, 25), None, False),
    ("B_equal", "B", (25, 25, 25, 25), None, False),
    ("A_growth_tilt", "A", (40, 25, 15, 20), None, False),
    ("A_quality_tilt", "A", (20, 35, 25, 20), None, False),
    ("B_roic_tilt", "B", (45, 15, 20, 20), None, False),
    ("B_cash_tilt", "B", (25, 25, 30, 20), None, False),
    ("B_no_ocf", "B", (Decimal("43.75"), 0, Decimal("31.25"), 25), None, False),
    ("B_without_GE", "B", BASE["B"], "GE Vernova T&D India Ltd", False),
    ("A_without_Marsons", "A", BASE["A"], "Marsons Ltd", False),
    ("A_net_cash_floor", "A", BASE["A"], None, True),
)
FLAGS = ("exceptional_item_flag", "discontinued_operations_flag",
         "segment_mix_flag", "accounting_transition_flag",
         "restated_history_flag", "roic_adjustment_review_flag")
FIELDS = ["company_name", "acquisition_pool", *A, *B,
          *(f"screen_a_{field}_percentile" for field in A),
          *(f"screen_b_{field}_percentile" for field in B), "comparability_flags",
          "screen_a_score", "screen_a_rank", "screen_a_pool_rank",
          "screen_b_score", "screen_b_rank", "screen_b_pool_rank", "rank_displacement"]
SCENARIO_FIELDS = ["scenario", "screen", "company_name", "score", "rank",
                   "pool_rank", "baseline_rank", "rank_change_from_baseline"]


def read(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def value(row, field):
    raw = row[field].strip()
    if not raw:
        raise ValueError(f"Missing {field} for {row['company_name']}")
    result = Decimal(raw)
    if not result.is_finite():
        raise ValueError(f"Non-finite {field} for {row['company_name']}")
    return result


def ratio(numerator, denominator, label):
    if denominator <= 0:
        raise ValueError(f"Non-positive denominator: {label}: {denominator}")
    return numerator / denominator


def percentile(values, higher):
    """0 for worst, 100 for best; ties receive their average ordinal percentile."""
    names = sorted(values, key=lambda name: (values[name], name), reverse=higher)
    count = len(names)
    if count < 2:
        raise ValueError("Scoring requires at least two companies")
    scores = {}
    start = 0
    while start < count:
        end = start + 1
        while end < count and values[names[end]] == values[names[start]]:
            end += 1
        average_zero_based_rank = Decimal(start + end - 1) / 2
        score = Decimal(100) * (Decimal(count - 1) - average_zero_based_rank) / Decimal(count - 1)
        for name in names[start:end]:
            scores[name] = score
        start = end
    return scores


def score(metrics, screen, weights, net_cash_floor=False):
    if any(Decimal(w) < 0 for w in weights) or sum(Decimal(w) for w in weights) != 100:
        raise ValueError(f"Invalid {screen} weights: {weights}")
    fields = A if screen == "A" else B
    components = {}
    for field in fields:
        numbers = {name: row[field] for name, row in metrics.items()}
        if net_cash_floor and field == "net_debt_ebitda_26":
            numbers = {name: max(Decimal(0), n) for name, n in numbers.items()}
        components[field] = percentile(numbers, field not in LOWER)
    composites = {name: sum(components[field][name] * Decimal(weight) / 100
                            for field, weight in zip(fields, weights))
                  for name in metrics}
    order = sorted(metrics, key=lambda name: (-composites[name], name.casefold()))
    return components, composites, {name: i + 1 for i, name in enumerate(order)}


def write(path, fields, rows):
    with (ROOT / path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    analytical = {r["company_name"] for r in read("data/analytical_universe.csv")}
    pool = {r["company_name"] for r in read("data/acquisition_pool.csv")}
    exclusions = read("data/raw/financials/screening_exclusions.csv")
    if len(analytical) != 29 or len(pool) != 16 or len(exclusions) != 3:
        raise ValueError("Approved universe or exclusion count changed")
    excluded = {r["company_name"] for r in exclusions
                if r["screen_a_excluded"] == "TRUE" and r["screen_b_excluded"] == "TRUE"}
    if len(excluded) != 3 or not excluded <= analytical:
        raise ValueError("Unexpected exclusion controls")
    eligible = sorted(analytical - excluded)
    if len(eligible) != 26 or not pool <= set(eligible):
        raise ValueError("Expected 26 eligible companies including all 16 pool members")
    raw_rows = read("data/processed/company_financials.csv")
    metric_rows = read("data/processed/company_financial_metrics.csv")
    meta_rows = read("data/raw/financials/comparability_metadata.csv")
    def index(rows):
        result = {(r["company_name"], r["financial_year"]): r for r in rows}
        if len(result) != len(rows):
            raise ValueError("Duplicate company-year key")
        return result
    raw, annual, meta = map(index, (raw_rows, metric_rows, meta_rows))
    if set(raw) != set(annual) or set(raw) != set(meta):
        raise ValueError("Financial and metadata keys differ")
    metrics, flags = {}, {}
    for name in eligible:
        rr, mm, ff = [], [], []
        for year in YEARS:
            key = name, year
            if key not in raw or key not in annual or key not in meta:
                raise ValueError(f"Incomplete common period: {key}")
            rr.append(raw[key]); mm.append(annual[key]); ff.append(meta[key])
        if (name, "FY23") not in raw or not annual[(name, "FY24")]["roic"].strip():
            raise ValueError(f"Missing FY23 opening capital or FY24 ROIC: {name}")
        revenue = [value(r, "revenue") for r in rr]
        ebitda = [value(r, "ebitda") for r in rr]
        margin = [ratio(e, r, f"{name} annual margin") for e, r in zip(ebitda, revenue)]
        roic = [value(m, "roic") for m in mm]
        wc_ratio = [value(m, "working_capital_to_revenue") for m in mm]
        ocf = [value(r, "operating_cash_flow") for r in rr]
        fcf = [value(m, "fcf_proxy") for m in mm]
        net_debt = value(mm[-1], "net_debt")
        total_ebitda = sum(ebitda)
        metrics[name] = {
            "growth_24_26": ratio(revenue[-1], revenue[0], name + " growth").sqrt() - 1,
            "margin_26": margin[-1],
            "margin_range_3y": max(margin) - min(margin),
            "net_debt_ebitda_26": ratio(net_debt, ebitda[-1], name + " leverage"),
            "avg_roic_3y": sum(roic) / 3,
            "ocf_ebitda_3y": ratio(sum(ocf), total_ebitda, name + " OCF conversion"),
            "fcf_ebitda_3y": ratio(sum(fcf), total_ebitda, name + " FCF conversion"),
            "avg_working_capital_revenue_3y": sum(wc_ratio) / 3,
        }
        flags[name] = "|".join(flag for flag in FLAGS
                               if any(row[flag] in {"TRUE", "UNCERTAIN"} for row in ff))
        if name == "Marsons Ltd":
            flags[name] += "|LOW_BASE_GROWTH"
        if name == "Polycab India Ltd":
            flags[name] += "|ACCEPTANCES_OUTSIDE_BORROWINGS_DEBT"
        if name == "Advait Energy Transitions Ltd":
            flags[name] += "|CAPEX_CLASSIFICATION_LIMIT"
        if name == "Genus Power Infrastructures Ltd":
            flags[name] += "|DISCONTINUED_OPERATIONS_REVIEW"
        if name == "GE Vernova T&D India Ltd":
            flags[name] += "|HIGH_ROIC_CAPITAL_QUALITY"
        if name == "Vidya Wires Ltd":
            flags[name] += "|CONSOLIDATED_BASIS"
        if any(not v.is_finite() for v in metrics[name].values()):
            raise ValueError(f"Non-finite metric: {name}")
    results = {s: score(metrics, s, BASE[s]) for s in ("A", "B")}
    pool_ranks = {}
    for s in ("A", "B"):
        ranked = sorted(pool, key=lambda n: results[s][2][n])
        pool_ranks[s] = {name: i + 1 for i, name in enumerate(ranked)}
    baseline = []
    for name in eligible:
        row = {"company_name": name, "acquisition_pool": "TRUE" if name in pool else "FALSE",
               **metrics[name],
               **{f"screen_a_{field}_percentile": results["A"][0][field][name] for field in A},
               **{f"screen_b_{field}_percentile": results["B"][0][field][name] for field in B},
               "comparability_flags": flags[name],
               "screen_a_score": results["A"][1][name],
               "screen_a_rank": results["A"][2][name],
               "screen_a_pool_rank": pool_ranks["A"].get(name, ""),
               "screen_b_score": results["B"][1][name],
               "screen_b_rank": results["B"][2][name],
               "screen_b_pool_rank": pool_ranks["B"].get(name, ""),
               "rank_displacement": results["A"][2][name] - results["B"][2][name]}
        baseline.append(row)
    scenarios = []
    for label, screen, weights, omitted, floor in SCENARIOS:
        subset = {name: row for name, row in metrics.items() if name != omitted}
        _, composite, ranks = score(subset, screen, weights, floor)
        ranked_pool = sorted(pool & set(subset), key=lambda n: ranks[n])
        scenario_pool_rank = {name: i + 1 for i, name in enumerate(ranked_pool)}
        for name in sorted(subset):
            baseline_rank = results[screen][2][name]
            scenarios.append({"scenario": label, "screen": screen, "company_name": name,
                              "score": composite[name], "rank": ranks[name],
                              "pool_rank": scenario_pool_rank.get(name, ""),
                              "baseline_rank": baseline_rank,
                              "rank_change_from_baseline": baseline_rank - ranks[name]})
    write("data/processed/financial_screening_baseline.csv", FIELDS, baseline)
    write("data/processed/financial_screening_scenarios.csv", SCENARIO_FIELDS, scenarios)
    print(f"Baseline: {len(baseline)} eligible companies; scenarios: {len(scenarios)} rows")
    print("All 16 acquisition-pool members represented; three exclusions applied.")


if __name__ == "__main__":
    main()
