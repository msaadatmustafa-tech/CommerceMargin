import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path

from commerce_margin import FIELDS, calc, convert, main


class RegressionTests(unittest.TestCase):
    def row(self, **overrides):
        return dict.fromkeys(FIELDS, 0) | {"sku": "Sample", "price": "100"} | overrides

    def write_catalog(self, path, *rows):
        with path.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def test_formula_prefix_and_numeric_profit(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            output = Path(directory) / "output.csv"
            self.write_catalog(source, self.row(sku="＝SUM(1)", price="1", unit_cost="2"))
            self.assertEqual(convert(source, output, "0"), 1)
            with output.open(newline="", encoding="utf-8-sig") as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual(row["sku"], "'＝SUM(1)")
            self.assertEqual(row["expected_profit"], "-1.00")

    def test_late_error_preserves_previous_report(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            output = Path(directory) / "output.csv"
            self.write_catalog(source, self.row(), self.row(sku="SAMPLE"))
            output.write_bytes(b"previous result")
            with self.assertRaisesRegex(ValueError, "CSV line 3: duplicate SKU"):
                convert(source, output, "5")
            self.assertEqual(output.read_bytes(), b"previous result")
            self.assertEqual(set(Path(directory).iterdir()), {source, output})

    def test_invalid_cli_stress_is_a_clean_error(self):
        with contextlib.redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as error:
            main(["in.csv", "out.csv", "--stress-pp", "invalid"])
        self.assertEqual(error.exception.code, 2)
        self.assertIn("must be numeric", stderr.getvalue())

    def test_exact_cent_and_zero_cost_thresholds(self):
        self.assertEqual(calc(self.row(unit_cost="1.00000001"))["break_even_price"], "1.01")
        self.assertEqual(calc(self.row(fee_pct=100))["break_even_price"], "0.01")
        self.assertEqual(calc(self.row(return_pct=100))["target_price"], "")
        with self.assertRaises(ValueError):
            calc(self.row(price="1e-1000000"))
