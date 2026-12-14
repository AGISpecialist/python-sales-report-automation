# Python Sales Report Automation

A small Python command-line tool that turns a sales CSV file into a clean
Markdown summary report — the kind of repetitive spreadsheet summary work
that is easy to automate. Python 3 standard library only, no packages to
install.

## What it does

Given a CSV with the columns `date, product, quantity, unit_price`, it
produces a Markdown report containing:

- Total revenue (BDT), number of sales rows, total units sold
- Best-selling product (by units sold)
- Revenue by product (with units sold), highest first
- Revenue by date, in chronological order

It can also write an optional per-product summary CSV
(`product, quantity, revenue_bdt`) for use in a spreadsheet.

Input is validated: missing columns, bad dates, non-numeric or negative
values produce a clear error message instead of a wrong report. Lines
starting with `#` are treated as comments, so sample files can be
clearly labelled. Money is handled with `Decimal` to avoid
floating-point rounding errors.

## Usage

```bash
# Generate a report from the included sample data
python3 sales_report.py data/sample_sales.csv -o examples/sample_report.md

# Also write a per-product summary CSV
python3 sales_report.py data/sample_sales.csv \
    -o examples/sample_report.md \
    --summary-csv examples/sample_summary.csv

# Your own file
python3 sales_report.py my_sales.csv -o report.md
```

### Input format

```csv
date,product,quantity,unit_price
2026-01-05,Notebook,12,85
2026-01-05,Ballpoint Pen,40,20
```

- `date` — `YYYY-MM-DD`
- `product` — product name
- `quantity` — units sold
- `unit_price` — price per unit in BDT

> The CSV in `data/sample_sales.csv` is **sample data** — invented
> example rows for demonstration, not real sales from any business.
> The generated example output is in `examples/sample_report.md`.

## Tech stack

- Python 3 (standard library only: `argparse`, `csv`, `decimal`,
  `collections`, `pathlib`)
- `unittest` for tests

## How to run the tests

```bash
python3 -m unittest -v
```

## Project structure

```
python-sales-report-automation/
├── sales_report.py          # CLI tool (read CSV → Markdown report)
├── test_sales_report.py     # unit tests
├── data/
│   └── sample_sales.csv     # clearly labelled SAMPLE data
└── examples/
    ├── sample_report.md     # report generated from the sample data
    └── sample_summary.csv   # summary CSV generated from the sample data
```

## Status

Working tool with unit tests covering parsing, totals, report content,
CSV output, error handling and the CLI entry point.

## Author

Mohammad Abu Jafar — [github.com/AGISpecialist](https://github.com/AGISpecialist)
