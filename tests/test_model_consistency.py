"""Check that the returns model's copied FY31 inputs match the operating model.

The returns workbook stores FY31 revenue and EBITDA for each case as values on
its References sheet, so it opens on its own and cannot shift if the operating
workbook is edited. This test confirms the copies still equal the operating
model's cached results. It needs openpyxl and is skipped without it.
"""

import unittest
from pathlib import Path

try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None

MODELS = Path(__file__).resolve().parents[1] / "models"
# Operating model Summary sheet, column M (FY31E): revenue row, EBITDA row
OPERATING_ROWS = {"Bear": (23, 24), "Analyst Base": (30, 31), "Bull": (37, 38)}


@unittest.skipIf(openpyxl is None, "openpyxl not installed")
class ModelConsistencyTest(unittest.TestCase):
    def test_returns_inputs_match_operating_model(self):
        operating = openpyxl.load_workbook(
            MODELS / "shilchar_operating_and_valuation_model.xlsx", data_only=True)["Summary"]
        references = openpyxl.load_workbook(
            MODELS / "shilchar_minority_returns_model.xlsx", data_only=True)["References"]
        copied = {}
        for row in references.iter_rows(values_only=True):
            cells = [value for value in row if value is not None]
            if cells and cells[0] in OPERATING_ROWS:
                copied[cells[0]] = (cells[1], cells[2])
        self.assertEqual(set(copied), set(OPERATING_ROWS))
        for case, (revenue_row, ebitda_row) in OPERATING_ROWS.items():
            self.assertEqual(operating.cell(revenue_row - 1, 2).value, case)
            self.assertAlmostEqual(copied[case][0], operating.cell(revenue_row, 13).value, places=6)
            self.assertAlmostEqual(copied[case][1], operating.cell(ebitda_row, 13).value, places=6)


if __name__ == "__main__":
    unittest.main()
