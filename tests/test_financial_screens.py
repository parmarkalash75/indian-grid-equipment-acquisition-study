import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_financial_screens import percentile, score, A, B


class ScreenRulesTest(unittest.TestCase):
    def test_percentile_ties_and_directions(self):
        values = {"a": Decimal(1), "b": Decimal(2), "c": Decimal(2), "d": Decimal(4)}
        self.assertEqual(percentile(values, True), {
            "a": Decimal(0), "b": Decimal(50), "c": Decimal(50), "d": Decimal(100)})
        self.assertEqual(percentile(values, False), {
            "a": Decimal(100), "b": Decimal(50), "c": Decimal(50), "d": Decimal(0)})

    def test_weight_and_deterministic_tie_break(self):
        fields = {name: {field: Decimal(1) for field in (*A, *B)}
                  for name in ("Z Ltd", "A Ltd")}
        with self.assertRaises(ValueError):
            score(fields, "A", (25, 25, 25, 20))
        _, composite, ranks = score(fields, "A", (25, 25, 25, 25))
        self.assertEqual(composite["A Ltd"], composite["Z Ltd"])
        self.assertEqual(ranks, {"A Ltd": 1, "Z Ltd": 2})

    def test_zero_floor_only_changes_net_cash_component(self):
        fields = {name: {field: Decimal(1) for field in A}
                  for name in ("a", "b", "c")}
        for name, debt in (("a", -3), ("b", -1), ("c", 2)):
            fields[name]["net_debt_ebitda_26"] = Decimal(debt)
        raw, _, _ = score(fields, "A", (30, 30, 20, 20))
        floor, _, _ = score(fields, "A", (30, 30, 20, 20), True)
        self.assertGreater(raw["net_debt_ebitda_26"]["a"], raw["net_debt_ebitda_26"]["b"])
        self.assertEqual(floor["net_debt_ebitda_26"]["a"], floor["net_debt_ebitda_26"]["b"])
        self.assertEqual(floor["growth_24_26"], raw["growth_24_26"])


if __name__ == "__main__":
    unittest.main()
