"""Unit tests for sales_report.py. Run with: python3 -m unittest -v"""

import csv
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import sales_report


SAMPLE_CSV = """# SAMPLE DATA for tests
date,product,quantity,unit_price
2026-01-05,Notebook,12,85
2026-01-05,Ballpoint Pen,40,20
2026-01-06,Notebook,8,85
2026-01-06,Calculator,3,650
"""


class SalesReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.csv_path = Path(self.tmp.name) / "sales.csv"
        self.csv_path.write_text(SAMPLE_CSV, encoding="utf-8")

    def test_read_sales_skips_comments_and_parses_rows(self):
        rows = sales_report.read_sales(self.csv_path)
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["product"], "Notebook")
        self.assertEqual(rows[0]["revenue"], Decimal("1020"))

    def test_summarise_totals(self):
        summary = sales_report.summarise(sales_report.read_sales(self.csv_path))
        # 12*85 + 40*20 + 8*85 + 3*650 = 1020 + 800 + 680 + 1950
        self.assertEqual(summary["total_revenue"], Decimal("4450"))
        self.assertEqual(summary["row_count"], 4)
        self.assertEqual(summary["total_quantity"], Decimal("63"))
        self.assertEqual(
            summary["revenue_by_product"]["Notebook"], Decimal("1700"))
        self.assertEqual(
            summary["revenue_by_date"]["2026-01-05"], Decimal("1820"))
        # Ballpoint Pen sold the most units (40).
        self.assertEqual(summary["best_selling_product"], "Ballpoint Pen")
        self.assertEqual(summary["best_selling_quantity"], Decimal("40"))

    def test_markdown_report_contents(self):
        summary = sales_report.summarise(sales_report.read_sales(self.csv_path))
        report = sales_report.build_markdown_report(summary, "sales.csv")
        self.assertIn("# Sales Summary Report", report)
        self.assertIn("৳4,450.00", report)
        self.assertIn("Best-selling product:** Ballpoint Pen", report)
        self.assertIn("| Notebook | 20 | ৳1,700.00 |", report)
        self.assertIn("| 2026-01-06 | ৳2,630.00 |", report)

    def test_summary_csv_output(self):
        summary = sales_report.summarise(sales_report.read_sales(self.csv_path))
        out = Path(self.tmp.name) / "summary.csv"
        sales_report.write_summary_csv(summary, out)
        with out.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]["product"], "Calculator")  # highest revenue
        self.assertEqual(rows[0]["revenue_bdt"], "1950.00")

    def test_missing_column_is_rejected(self):
        bad = Path(self.tmp.name) / "bad.csv"
        bad.write_text("date,product,quantity\n2026-01-05,Notebook,2\n",
                       encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing required column"):
            sales_report.read_sales(bad)

    def test_invalid_row_is_rejected(self):
        bad = Path(self.tmp.name) / "bad2.csv"
        bad.write_text(
            "date,product,quantity,unit_price\n05/01/2026,Notebook,two,85\n",
            encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Invalid data"):
            sales_report.read_sales(bad)

    def test_cli_main_writes_report(self):
        out = Path(self.tmp.name) / "report.md"
        summary_csv = Path(self.tmp.name) / "summary.csv"
        exit_code = sales_report.main(
            [str(self.csv_path), "-o", str(out),
             "--summary-csv", str(summary_csv)])
        self.assertEqual(exit_code, 0)
        self.assertTrue(out.is_file())
        self.assertIn("Sales Summary Report", out.read_text(encoding="utf-8"))
        self.assertTrue(summary_csv.is_file())

    def test_cli_main_missing_file_returns_error(self):
        exit_code = sales_report.main([str(Path(self.tmp.name) / "nope.csv")])
        self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()
