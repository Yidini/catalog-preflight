import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from catalog_preflight import check, main


EXAMPLES = Path(__file__).parent / "examples"


def inspect_csv(text):
    return check(io.StringIO(text, newline=""))


class CatalogTests(unittest.TestCase):
    def test_reordered_and_aliased_headers(self):
        result = inspect_csv('Variant Price,Title,SKU\n0,"Mug, blue",001\n0.5,Cup,1\n')
        self.assertEqual(result, {"rows": 2, "issues": []})

    def test_duplicates_keep_first_line_across_multiline_records(self):
        text = 'sku,price,title\nA,2,"blue\ntote"\n\n a ,3,red\nA,1,green\n'
        issues = inspect_csv(text)["issues"]
        self.assertEqual([i["line"] for i in issues], [5, 6])
        self.assertTrue(all("line 2" in i["message"] for i in issues))

    def test_missing_sku_and_price(self):
        issues = inspect_csv("sku,price\n ,\n")["issues"]
        self.assertEqual([i["field"] for i in issues], ["sku", "price"])

    def test_rejects_ambiguous_or_invalid_amounts(self):
        for amount in ("-1", "1.001", "1e2", "$2", "NaN", "1,000", "+1", "Infinity"):
            with self.subTest(amount=amount):
                issues = inspect_csv(f'sku,price\nA,"{amount}"\n')["issues"]
                self.assertEqual([i["field"] for i in issues], ["price"])

    def test_compare_at_price_is_optional_and_strictly_higher(self):
        result = inspect_csv(
            "sku,price,compare_at_price\nA,2,\nB,2,2.01\nC,2.00,2\nD,3,2\nE,1,n/a\n"
        )
        self.assertEqual([i["line"] for i in result["issues"]], [4, 5, 6])

    def test_wrong_column_count_does_not_stop_later_checks(self):
        issues = inspect_csv("sku,price\nA\nB,1,2\nC,free\n")["issues"]
        self.assertEqual([i["field"] for i in issues], ["row", "row", "price"])

    def test_invalid_headers_or_no_records(self):
        for csv in ("", "sku,price\n", "title,price\nA,1", "sku,variant sku,price\nA,B,2"):
            with self.subTest(csv=csv), self.assertRaises(ValueError):
                inspect_csv(csv)

    def test_unclosed_quote_reports_line(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            inspect_csv('sku,price\n"unfinished,4')

    def test_clean_example(self):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main([str(EXAMPLES / "clean.csv")]), 0)
        self.assertIn("Rows checked: 3 | Issues: 0", output.getvalue())

    def test_json_report(self):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--json", str(EXAMPLES / "needs-fixes.csv")]), 1)
        self.assertEqual(len(json.loads(output.getvalue())["issues"]), 4)

    def test_file_errors(self):
        with patch("builtins.open", side_effect=OSError("Cannot read file")):
            with redirect_stderr(io.StringIO()) as error:
                self.assertEqual(main(["missing.csv"]), 2)
            self.assertIn("Cannot read file", error.getvalue())
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(["--json", "missing.csv"]), 2)
            self.assertEqual(json.loads(output.getvalue()), {"error": "Cannot read file"})


if __name__ == "__main__":
    unittest.main()
