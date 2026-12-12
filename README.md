# Catalog Preflight

Catch duplicate SKUs, missing prices and misleading discounts before importing a product CSV. The checker reads the file locally, leaves it untouched and reports the lines to fix.

## Try it

Run from the repository root with Python 3.10 or newer. No packages or account required.

```sh
python catalog_preflight.py examples/needs-fixes.csv
```

```text
Line 3 [sku] Duplicate of line 2.
Line 3 [compare_at_price] Set above price or leave blank.
Line 4 [sku] Enter a SKU.
Line 4 [price] Enter a nonnegative amount such as 12.50.
Rows checked: 3 | Issues: 4
```

Open [the example](examples/needs-fixes.csv) to see how two tote colors ended up with the same SKU. Compare it with [a clean file](examples/clean.csv).

## Input

Use a comma-separated UTF-8 file with a header and one row per sellable variant. Remove image-only rows before checking a full storefront export.

| Column | Also accepts | Rule |
| --- | --- | --- |
| `sku` | `Variant SKU` | Required and unique after trimming whitespace and ignoring case. Leading zeros count. |
| `price` | `Variant Price` | Required. Use a nonnegative amount with up to two decimal places, such as `0` or `19.95`. |
| `compare_at_price` | `Variant Compare At Price` | Optional. When present, the original price must exceed the selling price. |

Headers are case-insensitive. Other columns are ignored. Prices use a decimal point without currency symbols or thousands separators. Line numbers start at 1 and refer to the first physical line of each record, even when a quoted field spans lines.

## Automation

```sh
python catalog_preflight.py examples/clean.csv --json
```

The JSON report contains a row count (`rows`) and an `issues` array. Each issue includes `line`, `field` and `message`.

| Exit code | Meaning |
| --- | --- |
| `0` | All rows passed. |
| `1` | Fix the reported rows and run again. |
| `2` | Check the command, file, encoding, headers or CSV structure. File errors return an `error` field in JSON mode. |

Run the tests with `python -m unittest -v`.
