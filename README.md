# DataLensAPT

[![Tests](https://github.com/aadithyapt/datalensapt/actions/workflows/tests.yml/badge.svg)](https://github.com/aadithyapt/datalensapt/actions/workflows/tests.yml)
[![PyPI release](https://img.shields.io/pypi/v/datalensapt)](https://pypi.org/project/datalensapt/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-176B64)
[![MIT](https://img.shields.io/badge/License-MIT-18383D)](LICENSE)

Review a pandas table before you analyse it. Find missing values, investigate repeated rows and share a quality report without including individual records.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aadithyapt/datalensapt/blob/main/examples/DataLensAPT_Quickstart.ipynb) · [View the commented notebook](examples/DataLensAPT_Quickstart.ipynb)

## Install

Run `python -m pip install datalensapt` for the latest release. The notebook uses `datalensapt==0.2.0` to reproduce the example results. In a fresh Colab runtime, choose **Runtime → Run all** to generate HTML, Excel and PDF reports in one ZIP file.

## Your first report

Try this small example. One salary is missing and the first row appears twice.

```python
import pandas as pd
import datalensapt as dl

df = pd.DataFrame({
    "Name": ["Anu", "Manu", "Akhil", "Anu"],
    "Salary": [25000, 35000, None, 25000],
    "Age": [23, 25, 24, 23],
})

print(dl.quality_score(df))  # 83.33
for note in dl.cleaning_suggestions(df):
    print(note)

dl.generate_report(df, "review.html")
dl.export_excel(df, "review.xlsx")
dl.export_pdf(df, "review.pdf")
```

Open **review.html** in a browser. Type Salary in the search box to filter the column summary. Expand a distribution to see bin counts. The dashboard works offline. In Colab, download the files from the Files pane before opening them.

| Output | What you get |
| --- | --- |
| HTML | Searchable columns, missing counts, numeric histograms, suggestions, outliers and correlations |
| Excel | Overview, columns with percentage bars, suggestions, outliers and correlations |
| PDF | Printable overview, column statistics, suggestions and outlier counts |

The output paths are overwritten on each run. Review column names and aggregate statistics before sharing. The PDF uses standard Latin fonts. Use HTML or Excel for multilingual column labels.

## What does 83.33 mean?

11 of 12 cells are populated (91.67%). Three of four rows are distinct (75%). The score averages those percentages before rounding. A score of 100 cannot establish accuracy. Empty strings count as populated, so the suggestions flag whitespace separately. Repeated events may be valid. Check the business key before deleting anything.

## Explore your own CSV

```python
df = pd.read_csv("customers.csv", dtype={"customer_id": "string"})
print(dl.data_summary(df))
print(dl.missing_report(df))
print(dl.duplicate_report(df, subset=["customer_id"]))
```

Use nonempty tables with unique string column names and scalar values. Drop numeric identifiers before interpreting correlations or histograms. Numeric reports ignore infinities. The functions leave your source data unchanged.

| Function | Result |
| --- | --- |
| data_summary(df) | Type, populated count and distinct non-null values |
| missing_report(df) | Null counts and percentages from 0 to 100 |
| duplicate_report(df, subset=None) | All matching rows, including the first |
| outlier_report(df) | Counts outside 1.5 × IQR fences |
| correlation_report(df) | Pairwise Pearson correlations |
| generate_charts(df) | Expandable HTML fragment with counts and distributions |
| cleaning_suggestions(df) | Checks for whitespace, nulls, repeats, infinities and outliers |
| quality_score(df) | Equal weight for completeness and uniqueness |

## Count customers once

From the repository root, use the [synthetic trial data](examples/trials.csv).

```python
trials = pd.read_csv("examples/trials.csv")
print(dl.churn_analysis(trials, group="channel", event="lost", customer="id"))
```

Referral lost one of two customers (50%). Search lost one of three (33.3%). The function returns fractions and rejects repeated IDs, missing fields and nonbinary events. These small groups do not establish which channel performs better.

## Contribute

Install from a local checkout with `python -m pip install -e .`. Run `python -m unittest discover -s tests`. Include a small synthetic example, expected result and regression test with fixes. Keep customer records private.

Created by Adithya P T · [Report an issue](https://github.com/aadithyapt/datalensapt/issues)
