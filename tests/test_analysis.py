import tempfile
import unittest
from pathlib import Path
import pandas as pd
import datalensapt as dl


class Checks(unittest.TestCase):
    def setUp(self):
        self.df = pd.read_csv(Path(__file__).parents[1] / "examples/trials.csv")

    def test_profile(self):
        self.assertEqual(dl.data_summary(self.df).loc["channel", "distinct"], 2)
        self.assertEqual(dl.missing_report(self.df).loc["spend", "percent"], 20)
        self.assertEqual(len(dl.duplicate_report(self.df, ["channel"])), 5)

    def test_numeric(self):
        self.assertEqual(dl.outlier_report(self.df).loc["spend", "flagged"], 1)
        self.assertAlmostEqual(dl.correlation_report(self.df).loc["lost", "lost"], 1)

    def test_rates(self):
        rates = dl.churn_analysis(self.df, "channel", "lost", "id")
        self.assertAlmostEqual(rates.loc["Search", "rate"], 1/3)

    def test_invalid(self):
        for col, value in [("id", 102), ("channel", " "), ("lost", 2), ("lost", None)]:
            data = self.df.copy()
            data.loc[0, col] = value
            with self.subTest(col=col), self.assertRaises(ValueError):
                dl.churn_analysis(data, "channel", "lost", "id")

    def test_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = pd.DataFrame({"<script>": ["abc"]})
            page = dl.generate_report(data, Path(tmp)/"report.html").read_text("utf8")
            self.assertIn("&lt;script&gt;", page)
            self.assertNotIn("abc", page)
