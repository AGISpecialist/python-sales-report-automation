#!/usr/bin/env python3
"""Sales report automation.

Reads a sales CSV file and writes a Markdown summary report:
total revenue, number of rows, revenue by product, revenue by date,
and the best-selling product. Optionally also writes a summary CSV.

Input CSV columns: date, product, quantity, unit_price
  - date:       YYYY-MM-DD
  - product:    product name (text)
  - quantity:   number of units sold
  - unit_price: price per unit in BDT

Lines starting with '#' are treated as comments and skipped, so sample
files can be clearly labelled.

Usage:
    python3 sales_report.py data/sample_sales.csv -o examples/sample_report.md
    python3 sales_report.py sales.csv -o report.md --summary-csv summary.csv

Python 3 standard library only.
"""

import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_COLUMNS = {"date", "product", "quantity", "unit_price"}


def format_money(amount: Decimal) -> str:
    """Format a Decimal amount as Bangladeshi taka, e.g. ৳12,500.00."""
    return f"৳{amount:,.2f}"


def format_quantity(quantity: Decimal) -> str:
    """Format a quantity without trailing zeros (3 instead of 3.00)."""
    if quantity == quantity.to_integral_value():
        return str(int(quantity))
    return format(quantity.normalize(), "f")


def read_sales(csv_path: Path) -> list[dict]:
    """Read and validate sales rows from a CSV file.

    Returns a list of dicts with keys: date (str), product (str),
    quantity (Decimal), unit_price (Decimal), revenue (Decimal).
    Raises ValueError with a clear message on bad input.
    """
    rows = []
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        # Skip comment lines (starting with '#') and blank lines.
        lines = [
            line for line in handle
            if line.strip() and not line.lstrip().startswith("#")
        ]
    if not lines:
        raise ValueError(f"{csv_path} is empty.")

    reader = csv.DictReader(lines)
    if reader.fieldnames is None:
        raise ValueError(f"{csv_path} has no header row.")
    columns = {name.strip().lower() for name in reader.fieldnames if name}
    missing = REQUIRED_COLUMNS - columns
    if missing:
        raise ValueError(
            f"{csv_path} is missing required column(s): "
            + ", ".join(sorted(missing))
            + ". Expected columns: date, product, quantity, unit_price."
        )

    for line_number, raw in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip()
               for k, v in raw.items()}
        try:
            # Validate the date format but keep the ISO string for grouping.
            datetime.strptime(row["date"], "%Y-%m-%d")
            quantity = Decimal(row["quantity"])
            unit_price = Decimal(row["unit_price"])
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(
                f"Invalid data on line {line_number} of {csv_path}: {raw!r}. "
                "Date must be YYYY-MM-DD and quantity/unit_price must be numbers."
            ) from exc
        if not row["product"]:
            raise ValueError(f"Missing product name on line {line_number}.")
        if quantity < 0 or unit_price < 0:
            raise ValueError(
                f"Quantity and unit price cannot be negative (line {line_number})."
            )
        rows.append({
            "date": row["date"],
            "product": row["product"],
            "quantity": quantity,
            "unit_price": unit_price,
            "revenue": quantity * unit_price,
        })

    if not rows:
        raise ValueError(f"{csv_path} contains no sales rows.")
    return rows


def summarise(rows: list[dict]) -> dict:
    """Aggregate sales rows into report-ready totals."""
    total_revenue = sum((r["revenue"] for r in rows), Decimal("0"))
    total_quantity = sum((r["quantity"] for r in rows), Decimal("0"))

    revenue_by_product: dict[str, Decimal] = defaultdict(Decimal)
    quantity_by_product: dict[str, Decimal] = defaultdict(Decimal)
    revenue_by_date: dict[str, Decimal] = defaultdict(Decimal)
    for r in rows:
        revenue_by_product[r["product"]] += r["revenue"]
        quantity_by_product[r["product"]] += r["quantity"]
        revenue_by_date[r["date"]] += r["revenue"]

    # Best seller = highest quantity; ties broken alphabetically for stability.
    best_product = sorted(
        quantity_by_product.items(), key=lambda kv: (-kv[1], kv[0])
    )[0]

    return {
        "row_count": len(rows),
        "total_revenue": total_revenue,
        "total_quantity": total_quantity,
        "revenue_by_product": dict(
            sorted(revenue_by_product.items(), key=lambda kv: (-kv[1], kv[0]))
        ),
        "quantity_by_product": dict(quantity_by_product),
        "revenue_by_date": dict(sorted(revenue_by_date.items())),
        "best_selling_product": best_product[0],
        "best_selling_quantity": best_product[1],
    }


def build_markdown_report(summary: dict, source_name: str) -> str:
    """Render the summary as a Markdown report."""
    lines = [
        "# Sales Summary Report",
        "",
        f"Source file: `{source_name}`",
        "",
        "## Overview",
        "",
        f"- **Total revenue:** {format_money(summary['total_revenue'])}",
        f"- **Sales rows:** {summary['row_count']}",
        f"- **Total units sold:** {format_quantity(summary['total_quantity'])}",
        f"- **Best-selling product:** {summary['best_selling_product']} "
        f"({format_quantity(summary['best_selling_quantity'])} units)",
        "",
        "## Revenue by product",
        "",
        "| Product | Units sold | Revenue |",
        "| --- | ---: | ---: |",
    ]
    for product, revenue in summary["revenue_by_product"].items():
        units = format_quantity(summary["quantity_by_product"][product])
        lines.append(f"| {product} | {units} | {format_money(revenue)} |")

    lines += [
        "",
        "## Revenue by date",
        "",
        "| Date | Revenue |",
        "| --- | ---: |",
    ]
    for date, revenue in summary["revenue_by_date"].items():
        lines.append(f"| {date} | {format_money(revenue)} |")

    lines.append("")
    return "\n".join(lines)


def write_summary_csv(summary: dict, csv_path: Path) -> None:
    """Write a per-product summary CSV (product, quantity, revenue)."""
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["product", "quantity", "revenue_bdt"])
        for product, revenue in summary["revenue_by_product"].items():
            writer.writerow([
                product,
                format_quantity(summary["quantity_by_product"][product]),
                f"{revenue:.2f}",
            ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a Markdown sales summary report from a CSV file."
    )
    parser.add_argument("input_csv", help="Path to the sales CSV file")
    parser.add_argument(
        "-o", "--output", default="sales_report.md",
        help="Markdown report to write (default: sales_report.md)",
    )
    parser.add_argument(
        "--summary-csv",
        help="Optional path for a per-product summary CSV",
    )
    args = parser.parse_args(argv)

    input_path = Path(args.input_csv)
    if not input_path.is_file():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        rows = read_sales(input_path)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    summary = summarise(rows)
    report = build_markdown_report(summary, input_path.name)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"Report written to {output_path} "
          f"({summary['row_count']} rows, "
          f"total revenue {format_money(summary['total_revenue'])}).")

    if args.summary_csv:
        summary_path = Path(args.summary_csv)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        write_summary_csv(summary, summary_path)
        print(f"Summary CSV written to {summary_path}.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
