import tempfile
import unittest
import zipfile
from pathlib import Path

import pandas as pd
import datalensapt as dl


class Reports(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({"name": ["A", "B", "A", "C"],
                                "value": [1, None, 1, 2]})

    def test_score(self):
        self.assertEqual(dl.quality_score(self.df), 81.25)
        self.assertEqual(dl.quality_score(self.df.iloc[:1]), 100)
        with self.assertRaises(ValueError):
            dl.quality_score(pd.DataFrame())

    def test_suggestions(self):
        before = self.df.copy()
        notes = " ".join(dl.cleaning_suggestions(self.df))
        self.assertIn("missing", notes)
        self.assertIn("repeated", notes)
        pd.testing.assert_frame_equal(self.df, before)

    def test_charts(self):
        self.assertIn("Distribution of value", dl.generate_charts(self.df))
        self.assertNotIn("Distribution", dl.generate_charts(self.df[["name"]]))
        self.assertIn("whitespace", str(dl.cleaning_suggestions(pd.DataFrame({"a":[" "]}))))

    def test_exports(self):
        data = self.df.rename(columns={"name": "=1+1", "value": "<script>"})
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            html = dl.generate_report(data, base/"a.html").read_text("utf8")
            self.assertIn("&lt;script&gt;", html)
            self.assertEqual(html.count("<script>"), 1)
            self.assertIn("81.25 / 100", html)
            with zipfile.ZipFile(dl.export_excel(data, base/"a.xlsx")) as book:
                self.assertNotIn(b"<f>", book.read("xl/worksheets/sheet2.xml"))
                self.assertIn("xl/worksheets/sheet5.xml", book.namelist())
            self.assertTrue(dl.export_pdf(data, base/"a.pdf").read_bytes().startswith(b"%PDF"))
