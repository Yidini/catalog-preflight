"""Check a product CSV for SKU and pricing mistakes before importing it."""

import argparse
import csv
import json
import re
import sys
from decimal import Decimal
from typing import TextIO


FIELDS = ("sku", "price", "compare_at_price")
MONEY = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")


def columns(header: list[str]) -> dict[str, int]:
    """Map common variant headings to the same field as the short form."""
    result = {}
    for index, label in enumerate(header):
        name = "_".join(label.casefold().split()).removeprefix("variant_")
        if name in FIELDS:
            if name in result:
                raise ValueError(f"More than one column maps to {name}.")
            result[name] = index
    missing = [name for name in ("sku", "price") if name not in result]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}.")
    return result


def check(stream: TextIO) -> dict:
    reader = csv.reader(stream, strict=True)
    issues = []
    seen = {}
    rows = 0

    def report(field: str, message: str) -> None:
        issues.append({"line": line, "field": field, "message": message})

    try:
        header = next(reader, [])
        fields = columns(header)
        while True:
            line = reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            if not row:
                continue
            rows += 1
            if len(row) != len(header):
                report("row", f"Expected {len(header)} columns, found {len(row)}.")
                continue

            values = {key: row[index].strip() for key, index in fields.items()}
            sku = values["sku"].casefold()
            if not sku:
                report("sku", "Enter a SKU.")
            elif sku in seen:
                report("sku", f"Duplicate of line {seen[sku]}.")
            else:
                seen[sku] = line

            price = values["price"]
            compare = values.get("compare_at_price", "")
            if not MONEY.fullmatch(price):
                report("price", "Enter a nonnegative amount such as 12.50.")
            if compare:
                if not MONEY.fullmatch(compare):
                    report("compare_at_price", "Enter a valid amount or leave blank.")
                elif MONEY.fullmatch(price) and Decimal(compare) <= Decimal(price):
                    report("compare_at_price", "Set above price or leave blank.")
    except csv.Error as error:
        raise ValueError(f"CSV error near line {reader.line_num}: {error}") from error

    if not rows:
        raise ValueError("No product rows found.")
    return {"rows": rows, "issues": issues}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 CSV with one row per sellable variant")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args(argv)
    try:
        with open(args.file, encoding="utf-8-sig", newline="") as stream:
            result = check(stream)
    except (OSError, ValueError) as error:
        if args.json:
            print(json.dumps({"error": str(error)}))
        else:
            print(f"Error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for issue in result["issues"]:
            print(f"Line {issue['line']} [{issue['field']}] {issue['message']}")
        print(f"Rows checked: {result['rows']} | Issues: {len(result['issues'])}")
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
